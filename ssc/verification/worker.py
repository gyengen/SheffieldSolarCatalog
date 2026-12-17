"""Run pytest outside the user's process and capture structured, safe outcomes."""

import json
import os
import sys
import time
from pathlib import Path

import pytest

from .acquisition import Acquisition


class Capture:
    def __init__(self, mode):
        self.session = Acquisition(
            mode, os.environ.get("SSC_TEST_DATA", "raw"), os.environ.pop("JSOC_EMAIL", None)
        )
        self.rows = {}
        self.collection_errors = 0

    def pytest_configure(self, config):
        config.ssc_acquisition = self.session

    def pytest_runtest_logstart(self, nodeid, location):
        Path("active.txt").write_text(nodeid, encoding="utf-8")

    def pytest_runtest_logfinish(self, nodeid, location):
        with Path("completed.jsonl").open("a", encoding="utf-8") as f:
            print(json.dumps(self.rows[nodeid]), file=f)

    def pytest_runtest_setup(self, item):
        if (
            os.getenv("SSC_HMI_BLOCKED") == "archive"
            and item.name == "test_raw_slot_matches_offline_fixture_and_magnetic_reference"
        ):
            pytest.skip("Exact archive unavailable")

    def pytest_collectreport(self, report):
        if report.failed:
            self.collection_errors += 1

    def pytest_collection_finish(self, session):
        for item in session.items:
            self.rows[item.nodeid] = dict(
                nodeid=item.nodeid,
                suite=item.nodeid.split("/")[1],
                status="incomplete",
                seconds=0,
                note="Execution did not complete.",
                measurements={},
            )

    def pytest_runtest_logreport(self, report):
        row = self.rows[report.nodeid]
        row["seconds"] += report.duration
        row["measurements"].update(dict(report.user_properties))
        if row["suite"] == "acquisition" and report.when == "call":
            key = report.nodeid.rsplit("[", 1)[1][:-1]
            if key in self.session.results:
                row["status"], row["note"] = self.session.results[key]
                return
        if report.failed:
            path, line, _ = report.location
            crash = getattr(report.longrepr, "reprcrash", None)
            error = getattr(crash, "message", "").split(":")[0]
            if not error.isidentifier() or len(error) > 45:
                error = "Check failed"
            note = f"{error} during {report.when} at {path}:{getattr(crash, 'lineno', line + 1)}. Rerun this case with pytest -v."
            if row["suite"] == "environment":
                note = {
                    "test_requested_device": "Requested device unavailable. Check PyTorch and use ssc.configure(device='auto') or select a valid GPU.",
                    "test_directories": "Check write access to the configured working, data and output directories.",
                    "test_checkpoint_digest": "Check SSC_UNET_CHECKPOINT and compare its SHA-256 with the approved model.",
                    "test_cuda_parity": "Check GPU memory, driver compatibility and CPU–GPU parity.",
                }.get(report.nodeid.split("::")[-1], note)
            row.update(status="failed", note=note)
        elif report.skipped:
            note = str(report.longrepr[-1]).removeprefix("Skipped: ")
            if note == "Exact archive unavailable":
                row.update(
                    status="skipped",
                    note="Exact replay requires the original file hashes. See the separate scientific comparison.",
                )
                return
            if report.nodeid.startswith("tests/geometry/") and "optional full-resolution" in note:
                note = "Supply a matching HMI slot with data_dir."
                if os.getenv("SSC_HMI_BLOCKED"):
                    row.update(
                        status="blocked",
                        note="The acquisition suite did not supply valid HMI data.",
                    )
                    return
            elif "could not import" in note:
                note = (
                    "Install the optional "
                    + ("PyArrow" if "pyarrow" in note else "PyTorch")
                    + " dependency."
                )
            row.update(status="skipped", note=note)
        elif report.when == "call":
            row.update(status="passed", note="")


def main():
    mode, *suites = sys.argv[1:]
    import socket

    if mode == "online":
        socket.setdefaulttimeout(45)
    else:

        def deny_network(sock, address):
            raise OSError("Network disabled during offline verification")

        socket.socket.connect = deny_network
    capture = Capture(mode)
    started = time.monotonic()
    code = pytest.main(
        [
            "-q",
            "--disable-warnings",
            "-p",
            "no:cacheprovider",
            "-c",
            "pytest.ini",
            *["tests/" + s for s in suites],
        ],
        plugins=[capture],
    )
    from ..provenance import environment

    hardware = environment()
    # User paths, personal settings and tokens must stay out of public reports.
    hardware.pop("threads", None)
    result = dict(
        hardware=hardware,
        code=int(code),
        seconds=time.monotonic() - started,
        errors=capture.collection_errors,
        rows=list(capture.rows.values()),
        inputs=capture.session.hashes,
        observed=capture.session.observed,
        archive_matches=capture.session.matches,
        comparison=capture.session.comparison,
    )
    Path("outcome.json").write_text(json.dumps(result, allow_nan=False), encoding="utf-8")


if __name__ == "__main__":
    main()
