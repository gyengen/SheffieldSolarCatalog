"""Portable results shared by Python, the command line, HTML and JUnit."""

import json
from collections import Counter
from dataclasses import dataclass, field
from html import escape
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
            self.environment["hmi_sha256"] = {
                f"file-{i}": v for i, v in enumerate(sorted(result["inputs"].values()), 1)
            }
        self.environment.update(result.get("hardware", {}))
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
            self.results.append(row)

    def write(self):
        def save(name, text):
            (self.directory / name).write_text(text, encoding="utf-8")

        payload = dict(
            status=self.status,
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
                if status != "passed":
                    ET.SubElement(
                        entry,
                        {"failed": "failure", "incomplete": "error"}.get(status, "skipped"),
                        type=status,
                        message=note,
                    )
        if self.errors:
            group = ET.SubElement(
                xml,
                "testsuite",
                name="execution",
                tests=str(len(self.errors)),
                errors=str(len(self.errors)),
            )
            for error in self.errors:
                ET.SubElement(
                    ET.SubElement(group, "testcase", name="worker"), "error", message=error
                )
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
            for row in self.results:
                if row["suite"] != key:
                    continue
                status = row["status"]
                opened = " open" if status in ("blocked", "failed", "incomplete") else ""
                details += f'<details{opened}><summary><b class="{status}">{status.upper()}</b> {escape(row["title"])} <small>{row["seconds"]:.3f} s</small></summary>'
                details += f"<p>{escape(row['note'] or info['criterion'])}</p>"
                for k, v in row["measurements"].items():
                    details += f"<div>{escape(k)} <strong>{escape(str(v))}</strong></div>"
                details += f"<code>{escape(row['nodeid'])}</code></details>"
            details += "</section>"
        template = Template(
            (Path(__file__).parent / "templates/report.html").read_text(encoding="utf-8")
        )
        return template.substitute(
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
