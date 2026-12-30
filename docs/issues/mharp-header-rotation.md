# 4. Early-mission HMI HARP header rotation mismatch

**Upstream data issue** · Observed in JSOC `hmi.Mharp_720s` (2010–2012)

Some early-mission **2010–2012** active-region files from Stanford JSOC (`hmi.Mharp_720s`) contain an internal **`0.069°` rotation mismatch** in their header metadata. This is **not** a flipped (180°) image. It is a small, fixed discrepancy between the reported rotation angle (`CROTA2`) and the sky position of the patch corner (`CRVAL1/2`).

When an active region sits more than ~415 pixels from disc centre, this mismatch pushes SSC's alignment safety check past **`0.5` pixels** (`AlignmentError: inconsistent HARP origin`). Rather than risking a misregistered mask, SSC **marks the slot as `failed` in `catalog.coverage()`** (exported as `coverage.parquet` in published catalogue releases) and moves on.

## Why SSC flags these frames as failed

- **What likely broke upstream:** On consecutive 12-minute frames of the same region (for example NOAA-numbered `HARP 1` on 11 May 2010, and unnumbered `HARP 195` observed during the upstream JSOC header check on 28 September 2010), the patch's pixel corners and `CROTA2` moved smoothly while `CRVAL1/2` suddenly jumped by `0.9–2.3 px` and `LON_MIN` became `NaN`. That points to a stale `CRVAL1/2` header value rather than a shifted bitmap. *(SSC skips unnumbered HARPs before `align_harp()`, so only NOAA-numbered HARPs raise `AlignmentError` during SSC runs.)*
- **Maximum possible position shift:** **`~0 px`** if only `CRVAL1/2` is stale, or at most **`~2.3 px` (`~1.15″`, `~830 km`)** near the solar limb if `CROTA2` were wrong.
- **Why we still reject them:** We have not yet verified the alignment directly against continuum sunspot pixels inside the downloaded images, so SSC keeps its strict `0.5 px` safeguard unchanged.

## How common it is

- **Only seen in 2010–2012:** In a spot check of 77 read-only JSOC frames across May 2010–December 2026 (3 timed out), mismatches appeared **only in 2010–2012** (`6 / 346` patches, `1.7%`; **`0 / 571`** across 2013–2026). Every affected row in the sample also had `LON_MIN = NaN`, though `98` normal 2010–2012 patches had `LON_MIN = NaN` without any rotation error.
- **Observed in real 2010–2011 processing:** Across the first `7,611` active-region slots processed in our 12-minute catalogue run, **`607` slots (`8.0%`)** failed due to `AlignmentError`, and no other unexpected errors occurred. *(The exact full-mission count will be recorded in `catalog.coverage()` and `coverage.parquet` once the run finishes.)*
- **Published notes:** Web searches on 27 December 2026 found no JSOC erratum or published note documenting this exact `0.069°` mismatch.

| Example region | Date (TAI) | Rotation diff (°) | Alignment error (px) |
| --- | --- | ---: | ---: |
| `HARP 1` (NOAA 11067) | `2010-05-11 09:24` / `09:36` | `+0.0691` | `2.28` |
| `HARP 198` (NOAA 11111) | `2010-09-28 00:00` / `01:12` | `+0.0691` | `2.25–2.26` |
| `HARP 195` (unnumbered, upstream check only) | `2010-09-28 07:36` | `+0.0691` | `0.88` |
| `HARP 338` (NOAA 11145) | `2011-01-16 00:00` | `+0.0691` | `1.86` |

*(Checks 12 minutes earlier or later read `0.0000°` / `< 0.002 px`.)*

## What to do when using the catalogue

- **Never treat `failed` slots as zero sunspots.** Keep `failed` separate from `no_spots` when computing daily or monthly averages during 2010–2012.
- If a later visual check on downloaded images confirms the bitmaps are unaffected, only those specific 2010–2012 timestamps need to be reprocessed, with any override documented explicitly.

---

**See also:** [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [2. Dark-umbra U-Net dropout](dark-umbra-dropout.md) · [3. Limitations of magnetic field extrapolation](magnetic-extrapolation.md) · [5. JSOC bulk export limits and polling reliability](jsoc-export-limits.md)
