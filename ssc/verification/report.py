"""Portable results shared by Python, the command line, HTML and JUnit."""

import json
from collections import Counter
from dataclasses import dataclass, field
from html import escape
from itertools import groupby
from pathlib import Path
from string import Template
from xml.etree import ElementTree as ET

from .acquisition import CHECKS

STATES = ("passed", "failed", "blocked", "skipped", "incomplete")


@dataclass
class Report:
    directory: Path
    suites: dict
    environment: dict
    results: list = field(default_factory=list)
    errors: list = field(default_factory=list)
    duration: float = 0

    @property
    def html_path(self):
        return self.directory / "report.html"

    def __repr__(self):
        return f"Report({self.status!r}, {self.line()}, {self.html_path})"

    def summary(self, suite=None):
        if suite is not None and suite not in self.suites:
            raise ValueError("Suite was not requested")
        counts = Counter(r["status"] for r in self.results if suite is None or r["suite"] == suite)
        return {s: counts[s] for s in STATES}

    def line(self, suite=None):
        return ", ".join(
            f"{n} {s}" for s, n in self.summary(suite).items() if n or s in ("passed", "failed")
        )

    @property
    def passed(self):
        return self.summary()["passed"]

    @property
    def failed(self):
        return self.summary()["failed"]

    @property
    def skipped(self):
        return self.summary()["skipped"]

    @property
    def blocked(self):
        return self.summary()["blocked"]

    @property
    def incomplete(self):
        return self.summary()["incomplete"]

    @property
    def status(self):
        if self.errors or self.summary()["incomplete"] or not self.results:
            return "incomplete"
        if self.failed or self.blocked:
            return "failed"
        if not self.passed:
            return "incomplete"
        return "passed with limitations" if self.skipped else "passed"

    @property
    def exit_code(self):
        return {"failed": 1, "incomplete": 2}.get(self.status, 0)

    def account(self, name):
        """Keep all requested cases visible even before pytest can collect them."""
        missing = self.suites[name]["count"] - sum(r["suite"] == name for r in self.results)
        for i in range(missing):
            self.results.append(
                dict(
                    suite=name,
                    status="incomplete",
                    seconds=0,
                    nodeid=f"tests/{name}/unreported::case_{i + 1}",
                    title=f"Unreported case {i + 1}",
                    note="No result received. Inspect the execution error and retry this suite.",
                    measurements={},
                )
            )

    def recover(self, name, path):
        rows = []
        if path.exists():
            for line in path.read_text(encoding="utf-8").splitlines():
                try:
                    row = json.loads(line)
                except json.JSONDecodeError:
                    break
                if row["suite"] == name:
                    rows.append(row)
        if rows:
            self._append(name, rows)

    @property
    def capabilities(self):
        def status(case):
            record = next((r for r in self.results if r["nodeid"].endswith("::" + case)), None)
            return record["status"] if record else "untested"

        checkpoint = next(
            (r for r in self.results if r["nodeid"].endswith("::test_checkpoint_digest")), {}
        )
        measured = checkpoint.get("measurements", {})
        verified = "Verified checkpoint SHA-256" in measured
        inference = measured.get(
            "Checkpoint inference",
            "failed" if verified and checkpoint.get("status") == "failed" else "untested",
        )
        comparison = self.environment.get("reference_comparison", {})
        reference = status("test_acquisition[science]")
        if reference == "untested" and comparison:
            reference = (
                "passed"
                if len(comparison) == 19 and all(all(v.values()) for v in comparison.values())
                else "failed"
            )
        caps = {
            "CPU arithmetic": status("test_cpu"),
            "Configured device": status("test_requested_device"),
            "CUDA parity": status("test_cuda_parity"),
            "Local U-Net digest": "passed" if verified else status("test_checkpoint_digest"),
            "Checkpoint inference": inference,
            "JSOC export": status("test_acquisition[download]"),
            "HMI input": status("test_acquisition[integrity]"),
            "Reference pixels and headers": reference,
            "Exact file identity": "untested"
            if self.environment.get("archive_matches") is None
            else ("identical" if self.environment["archive_matches"] == 19 else "different"),
            "Full-disc registration": status("test_real_hmi"),
            "Magnetic flux arithmetic": status("test_flux_and_weighted_centre"),
        }
        return caps

    def add(self, name, result):
        rows = result["rows"]
        if (
            result["errors"]
            or result["code"] not in (0, 1)
            or len(rows) != self.suites[name]["count"]
            or (result["code"] == 1 and not any(r["status"] == "failed" for r in rows))
        ):
            self.errors.append(
                f"{name} did not run as expected. Check collection and dependencies."
            )
        if result["inputs"]:
            self.environment["observed_utc"] = result["observed"]
            self.environment["archive_matches"] = result["archive_matches"]
            self.environment["reference_comparison"] = result.get("comparison", {})
            self.environment["hmi_sha256"] = {
                f"file-{i}": v for i, v in enumerate(sorted(result["inputs"].values()), 1)
            }
        self.environment.update(result.get("hardware", {}))
        self._append(name, rows)

    def _append(self, name, rows):
        for row in rows:
            case = row["nodeid"].split("::")[-1]
            title, _, params = case.partition("[")
            if name == "acquisition":
                row["title"] = CHECKS[params[:-1]][0]
            else:
                description = self.suites[name]["cases"].get(
                    title, title.removeprefix("test_").replace("_", " ").capitalize()
                )
                row["title"] = description + (
                    " · " + params[:-1].replace("_", " ") if params else ""
                )
            key = params[:-1] if name == "acquisition" else title
            row["criterion"] = self.suites[name]["criteria"].get(
                key, self.suites[name]["criterion"]
            )
            self.results.append(row)

    def write(self):
        def save(name, text):
            (self.directory / name).write_text(text, encoding="utf-8")

        payload = dict(
            status=self.status,
            capabilities=self.capabilities,
            duration=self.duration,
            summary=self.summary(),
            environment=self.environment,
            errors=self.errors,
            results=self.results,
            suites={k: self.summary(k) for k in self.suites},
        )
        save("report.json", json.dumps(payload, indent=2))
        save("environment.json", json.dumps(self.environment, indent=2))
        log = [self.status, self.line(), *self.errors]
        xml = ET.Element("testsuites")
        for key in self.suites:
            rows = [r for r in self.results if r["suite"] == key]
            stats = self.summary(key)
            group = ET.SubElement(
                xml,
                "testsuite",
                name=key,
                tests=str(len(rows)),
                failures=str(stats["failed"]),
                skipped=str(stats["skipped"] + stats["blocked"]),
                errors=str(stats["incomplete"]),
            )
            for row in rows:
                node, status, note = row["nodeid"], row["status"], row["note"]
                log.append(f"{status:10} {row['seconds']:.3f}s {node} {note}")
                path, case = node.split("::", 1)
                entry = ET.SubElement(
                    group,
                    "testcase",
                    classname=path[:-3].replace("/", "."),
                    name=case,
                    time=str(row["seconds"]),
                )
                if row["measurements"]:
                    properties = ET.SubElement(entry, "properties")
                    for label, value in row["measurements"].items():
                        ET.SubElement(properties, "property", name=label, value=str(value))
                if status != "passed":
                    ET.SubElement(
                        entry,
                        {"failed": "failure", "incomplete": "error"}.get(status, "skipped"),
                        type=status,
                        message=note,
                    )
        if self.errors:
            ET.SubElement(xml, "system-err").text = "\n".join(self.errors)
        save("results.xml", ET.tostring(xml, encoding="unicode"))
        save("verification.log", "\n".join(log) + "\n")
        save("report.html", self.html())

    def html(self):
        table = details = ""
        for key, info in self.suites.items():
            title = escape(info["title"])
            table += (
                f'<tr><th><a href="#{key}">{title}</a></th>'
                + "".join(f"<td>{n}</td>" for n in self.summary(key).values())
                + "</tr>"
            )
            details += f'<section id="{key}"><h2>{title}</h2><p>{escape(info["method"])}</p>'
            rows = [r for r in self.results if r["suite"] == key]
            for module, items in groupby(rows, lambda r: r["nodeid"].split("::")[0]):
                entries = list(items)
                label = Path(module).stem.removeprefix("test_").replace("_", " ").capitalize()
                bad = sum(r["status"] in ("failed", "blocked", "incomplete") for r in entries)
                passed = sum(r["status"] == "passed" for r in entries)
                details += f'<details class="module"{" open" if bad else ""}><summary>{escape(label)} <small>{passed}/{len(entries)} passed · {bad} need attention</small></summary>'
                for row in entries:
                    status = row["status"]
                    opened = " open" if status in ("blocked", "failed", "incomplete") else ""
                    details += f'<details class="case" data-state="{status}"{opened}><summary><b class="{status}">{status.upper()}</b> {escape(row["title"])} <small>{row["seconds"]:.3f} s</small></summary>'
                    if row["note"]:
                        details += f"<p>{escape(row['note'])}</p>"
                    if row.get("criterion"):
                        details += (
                            f"<p><strong>Acceptance</strong> · {escape(row['criterion'])}</p>"
                        )
                    for k, v in row["measurements"].items():
                        details += f"<div>{escape(k)} <strong>{escape(str(v))}</strong></div>"
                    details += f"<code>{escape(row['nodeid'])}</code></details>"
                details += "</details>"
            details += "</section>"
        template = Template(
            (Path(__file__).parent / "templates/report.html").read_text(encoding="utf-8")
        )
        return template.substitute(
            capabilities="".join(
                f'<div>{escape(k)} <b class="{v}">{v.upper()}</b></div>'
                for k, v in self.capabilities.items()
            ),
            mode=escape(self.environment.get("mode", "unknown")),
            chart=self._chart(),
            status=self.status.capitalize(),
            version=escape(self.environment["ssc"]),
            stamp=escape(self.environment["started"]),
            duration=f"{self.duration:.1f}",
            summary=self.line(),
            table=table,
            details=details,
            errors=escape(" ".join(self.errors)),
            environment=escape(json.dumps(self.environment, indent=2)),
        )

    def _chart(self):
        rows = [
            r["measurements"]
            for r in self.results
            if r["status"] == "passed" and "Latitude (deg)" in r["measurements"]
        ]
        if not rows:
            return ""
        chart = "<section><h2>Surface area at five disc positions</h2><p>Absolute relative difference between the Jacobian and spherical corner calculations, as a percentage of the allowed error (0.0001). Each bar uses the same full scale.</p>"
        for m in sorted(rows, key=lambda x: x["Latitude (deg)"]):
            error = abs(m["Relative area difference (absolute limit 0.0001)"])
            pct = error * 1e6
            chart += f'<div class="measure"><span>Latitude {m["Latitude (deg)"]:.2f}° · CMD {m["CMD (deg)"]:.2f}°</span><meter min="0" max="100" value="{pct}"></meter><span>{pct:.3g}%</span></div>'
        return chart + "</section>"
