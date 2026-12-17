"""One acquisition per verification session. No exports during ordinary pytest."""

import json
import re
from pathlib import Path

from .. import fetch
from ..observation import build_observations, parse_jsoc_time
from ..provenance import digest

SLOT = "2023.07.01_12:00:00_TAI"
REGISTER = (
    "Register at http://jsoc.stanford.edu/ajax/register_email.html and call "
    'ssc.configure(email="your registered address") or set JSOC_EMAIL.'
)
CHECKS = {
    "email": ("Check the JSOC email format", REGISTER),
    "connectivity": (
        "Reach the JSOC metadata service",
        "Check your network and JSOC availability.",
    ),
    "registration": ("Confirm JSOC recognises the address", REGISTER),
    "discovery": (
        "Locate all three HMI series at 12:00 TAI on 1 July 2023",
        "Check JSOC series availability.",
    ),
    "download": (
        "Export continuum, magnetogram and HARP FITS",
        "Check export availability, free space and JSOC limits.",
    ),
    "integrity": (
        "Read one paired 4096 × 4096 observation and its HARP maps",
        "Supply one matching slot with complete FITS files.",
    ),
}


class Acquisition:
    def __init__(self, mode, root, email=None):
        self.mode, self.root, self.email = mode, Path(root), email
        self.results = {}
        self.hashes = {}
        self.client = None
        self.observed = None
        self.matches = None

    def check(self, key):
        for name in CHECKS:
            if name not in self.results:
                self.results[name] = self._check(name)
            if name == key:
                return self.results[name]
        raise KeyError(key)

    def _check(self, key):
        if self.mode == "offline" or (self.mode == "local" and key != "integrity"):
            return "skipped", "Network acquisition disabled."
        for previous, (state, _) in self.results.items():
            if state == "failed":
                return "blocked", f"Requires successful {previous} check."
        try:
            ok = getattr(self, "check_" + key)()
        except Exception as exc:
            # DRMS exceptions may contain a request URL with the email.
            hint = CHECKS[key][1]
            if key == "registration":
                hint = "Registration could not be checked. Retry when JSOC is reachable."
            return "failed", f"{type(exc).__name__}. {hint}"
        if key == "integrity" and not ok and self.mode == "online" and self.hashes:
            return (
                "failed",
                f"Observed UTC {self.observed}. {self.matches} of 19 archived SHA-256 hashes matched. Supply the original July 2023 files for exact replay.",
            )
        return ("passed", "") if ok else ("failed", CHECKS[key][1])

    def check_email(self):
        return re.fullmatch(r"[^@\s]+@[^@\s]+\.[^@\s]+", self.email or "")

    def check_connectivity(self):
        import drms

        self.client = drms.Client()
        return self.client.info(fetch.CONTINUUM_SERIES) is not None

    def check_registration(self):
        return self.client.check_email(self.email)

    def check_discovery(self):
        queries = fetch.query_strings(parse_jsoc_time(SLOT), None, 60)
        return all(
            len(self.client.query(q.split("{")[0], key="T_REC", n=1)) for q in queries.values()
        )

    def check_download(self):
        files = fetch._download_files(
            parse_jsoc_time(SLOT),
            None,
            cadence=60,
            email=self.email,
            data_dir=self.root,
            poll_seconds=5,
            max_wait_polls=30,
        )
        return all(
            files.get(k) and all(p.is_file() for p in files[k])
            for k in ("continuum", "magnetogram", "harp")
        )

    def check_integrity(self):
        paths = [
            sorted(self.root.rglob(f"*.{kind}.fits"))
            for kind in ("continuum", "magnetogram", "bitmap")
        ]
        c, m, h = paths
        if len(c) != 1 or len(m) != 1 or not h:
            return False
        obs = build_observations(c, m, h)
        if len(obs) != 1 or not obs[0].harps or len(obs[0].harps) != len(h):
            return False
        if any(
            image.data.shape != (4096, 4096) for image in (obs[0].continuum, obs[0].magnetogram)
        ):
            return False
        self.hashes = {str(i): digest(p) for i, p in enumerate(c + m + h)}
        self.observed = obs[0].time.isoformat()
        if self.mode == "online":
            expected = json.loads(Path("tests/data/hmi-20230701.json").read_text(encoding="utf-8"))
            archived = sorted(x["sha256"] for x in expected["files"])
            actual = sorted(self.hashes.values())
            self.matches = len(set(archived).intersection(actual))
            return self.observed == expected["observed_utc"] and actual == archived
        return True
