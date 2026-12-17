"""One acquisition per verification session. No exports during ordinary pytest."""

import hashlib
import json
import os
import re
import shutil
import tempfile
from pathlib import Path

import numpy as np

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
    "science": (
        "Compare decoded pixels and observing metadata with the original July slot",
        "Reference data differ. Inspect the record time, selected headers and pixel digests before using them.",
    ),
}

# Compare discrete observables, not comments, export policies or FITS checksums.
HEADER_KEYS = """
T_REC T_OBS DATE-OBS TELESCOP INSTRUME CAMERA WAVELNTH QUALITY BUNIT
CTYPE1 CTYPE2 CUNIT1 CUNIT2 CRPIX1 CRPIX2 CRVAL1 CRVAL2 CDELT1 CDELT2 CROTA2
IMCRPIX1 IMCRPIX2 IMCRVAL1 IMCRVAL2 CRSIZE1 CRSIZE2 RSUN_OBS RSUN_REF
DSUN_OBS CRLT_OBS CRLN_OBS HARPNUM NOAA_AR NOAA_ARS NOAA_NUM
""".split()


def science_signature(path):
    """Fingerprint one image. Preserve raw HARP codes and their scaling metadata."""
    from astropy.io import fits

    bitmap = path.name.lower().endswith(".bitmap.fits")
    with fits.open(path, memmap=False, do_not_scale_image_data=bitmap) as hdus:
        hdu = next(h for h in hdus if h.header.get("NAXIS") == 2)
        keys = HEADER_KEYS + (["BSCALE", "BZERO", "BLANK"] if bitmap else [])
        header = {k: hdu.header.get(k, hdus[0].header.get(k)) for k in keys}
        pixels = hdu.data
        sha = hashlib.sha256(str(pixels.shape).encode())
        for start in range(0, len(pixels), 256):
            block = np.array(pixels[start : start + 256], dtype="<f8", order="C", copy=True)
            block[np.isnan(block)] = np.nan
            block[block == 0] = 0
            sha.update(block)
    encoded = json.dumps(header, sort_keys=True, separators=(",", ":")).encode()
    return {"pixels": sha.hexdigest(), "metadata": hashlib.sha256(encoded).hexdigest()}


def cached_slot(cache):
    """Load a published generation only when every file still matches its digest."""
    try:
        index = json.loads((cache / "current.json").read_text(encoding="utf-8"))
        if not re.fullmatch(r"slot-[a-zA-Z0-9_-]+", index["generation"]):
            return None
        root = cache / index["generation"]
        files = list(root.rglob("*.fits"))
        if (
            len(files) == 19
            and {p.relative_to(root).as_posix(): digest(p) for p in files} == index["files"]
        ):
            return root
    except (OSError, ValueError, TypeError, KeyError):
        pass
    return None


def publish_cache(root, cache):
    """Commit a complete validated generation atomically. Keep previous files intact."""
    cache.mkdir(parents=True, exist_ok=True, mode=0o700)
    generation = Path(tempfile.mkdtemp(prefix="slot-", dir=cache))
    try:
        files = {}
        for path in root.rglob("*.fits"):
            relative = path.relative_to(root)
            output = generation / relative
            output.parent.mkdir(exist_ok=True, parents=True)
            shutil.copyfile(path, output)
            files[relative.as_posix()] = digest(output)
        if len(files) != 19:
            raise ValueError("Incomplete reference slot")
        tmp = cache / (generation.name + ".json")
        tmp.write_text(json.dumps(dict(generation=generation.name, files=files)), encoding="utf-8")
        os.replace(tmp, cache / "current.json")
    except Exception:
        shutil.rmtree(generation, ignore_errors=True)
        raise


class Acquisition:
    def __init__(self, mode, root, email=None):
        self.mode, self.root, self.email = mode, Path(root), email
        self.results = {}
        self.hashes = {}
        self.client = None
        self.observed = None
        self.matches = None
        self.comparison = {}

    def check(self, key):
        for name in CHECKS:
            if name not in self.results:
                self.results[name] = self._check(name)
            if name == key:
                return self.results[name]
        raise KeyError(key)

    def _check(self, key):
        if self.mode == "offline" or (
            self.mode in ("local", "cached") and key not in ("integrity", "science")
        ):
            return "skipped", "Network acquisition disabled."
        for previous, (state, _) in self.results.items():
            if state == "failed":
                return "blocked", f"Requires successful {previous} check."
        if key == "science" and self.mode == "local" and not self.reference_slot:
            return "skipped", "This observation is outside the July 2023 reference slot."
        try:
            ok = getattr(self, "check_" + key)()
        except Exception as exc:
            # DRMS exceptions may contain a request URL with the email.
            hint = CHECKS[key][1]
            if key == "registration":
                hint = "Registration could not be checked. Retry when JSOC is reachable."
            return "failed", f"{type(exc).__name__}. {hint}"
        if key == "science" and ok:
            return (
                "passed",
                f"All 19 image arrays and selected headers match. {self.matches}/19 files are byte-identical.",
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
        self.paths = {p.name.lower(): p for p in c + m + h}
        if len(self.paths) != len(c + m + h):
            return False
        self.hashes = {str(i): digest(p) for i, p in enumerate(c + m + h)}
        self.observed = obs[0].time.isoformat()
        info = Path(__file__).parent / "resources/tests/data/hmi-20230701.json"
        if not info.exists():
            info = Path(__file__).parents[2] / "tests/data/hmi-20230701.json"
        expected = json.loads(info.read_text(encoding="utf-8"))
        self.reference_slot = self.observed == expected["observed_utc"]
        self.reference = {x["file"].lower(): x for x in expected["files"]}
        if self.mode in ("online", "cached") and not self.reference_slot:
            return False
        return True

    def check_science(self):
        if self.paths.keys() != self.reference.keys():
            return False
        self.matches = sum(digest(self.paths[k]) == v["sha256"] for k, v in self.reference.items())
        for k, path in self.paths.items():
            current = science_signature(path)
            self.comparison[k] = {
                field: val == self.reference[k][field] for field, val in current.items()
            }
        return all(all(row.values()) for row in self.comparison.values())
