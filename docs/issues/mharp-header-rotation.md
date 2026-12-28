# 4. Early-mission HMI HARP header rotation mismatch

**Upstream data issue** · Observed in JSOC `hmi.Mharp_720s` (2010–2012) · Audited via read-only DRMS metadata queries on 27 December 2026

Certain early-mission **SDO/HMI definitive HARP** (`hmi.Mharp_720s`) records contain an internal **+0.06909°** (~4.1′) rotation discrepancy between the reported `CROTA2` keyword and the angle implied by the patch's pixel corner (`CRPIX1/2`, `IMCRPIX1/2`) and sky coordinates (`CRVAL1/2`). When a NOAA-numbered HARP sits far enough from disc centre that this mismatch exceeds SSC's `MAX_OFFSET = 0.5 px` WCS consistency check in [`ssc/alignment.py`](../../ssc/alignment.py), SSC **rejects the observation** with:

```text
ssc.alignment.AlignmentError: inconsistent HARP origin (<error> px)
```

In streaming runs (`strict=False`), the slot is **recorded as `failed` during `segmentation` in `coverage.parquet`** rather than silently dropped or replaced with zero measurements. The rest of the chunk continues normally.

> **Status:** SSC intentionally keeps `MAX_OFFSET = 0.5 px` unchanged and treats affected observations as **failed**. Do not relax the tolerance without independent verification on the actual continuum and bitmap FITS files.

## What was observed

For a healthy `hmi.Mharp_720s` record, projecting the lower-left patch corner (`CRPIX1`, `CRPIX2`) relative to full-disc centre (`IMCRPIX1`, `IMCRPIX2`) using `CROTA2` and `CDELT1/2` matches `CRVAL1/2` to `< 0.002 px`. On affected records, `CROTA2` disagrees with the angle implied by `(CRPIX → CRVAL)` by a constant **`+0.06909°`** (to five significant figures):

| `HARPNUM` | `NOAA_AR` | `T_REC` (TAI) | `CROTA2` (°) | Implied angle (°) | Diff (°) | Origin error (px) | `LON_MIN` |
| ---: | ---: | --- | ---: | ---: | ---: | ---: | --- |
| 1 | 11067 | `2010.05.11_09:00:00` | `180.082535` | `180.082534` | `+0.000001` | `0.0007` | `53.61°` |
| 1 | 11067 | `2010.05.11_09:12:00` | `180.082611` | `180.082611` | `+0.000000` | `0.0009` | `53.74°` |
| 1 | 11067 | `2010.05.11_09:24:00` | `180.082504` | `180.013413` | **`+0.069091`** | **`2.2779`** | `NaN` |
| 1 | 11067 | `2010.05.11_09:36:00` | `180.082520` | `180.013428` | **`+0.069092`** | **`2.2790`** | `NaN` |
| 195 | 0 | `2010.09.28_07:36:00` | `180.082687` | `180.013595` | **`+0.069092`** | **`0.8834`** | `NaN` |
| 195 | 0 | `2010.09.28_07:48:00` | `180.082657` | `180.082657` | `+0.000000` | `0.0006` | `-20.62°` |
| 198 | 11111 | `2010.09.28_00:00:00` | `180.082672` | `180.013580` | **`+0.069092`** | **`2.2553`** | *(not queried)* |
| 198 | 11111 | `2010.09.28_01:12:00` | `180.082672` | `180.013581` | **`+0.069091`** | **`2.2511`** | *(not queried)* |
| 338 | 11145 | `2011.01.16_00:00:00` | `180.082596` | `180.013503` | **`+0.069093`** | **`1.8554`** | *(not queried)* |

*(All checked `HARP 1` records had processing timestamp `DATE = 2012-04-10T05:37:25Z–26Z`. This is **not** a 180° image-flip issue; raw HMI images are normally oriented near `180°`, which SSC handles through WCS.)*

## Why SSC reports these slots as failed

SSC's `_patch_wcs` builds the HARP bitmap WCS from `IMCRPIX1/2`, `IMCRVAL1/2`, `CROTA2`, `CDELT1/2`, and `CRPIX1/2`, and uses `CRVAL1/2` strictly as an independent cross-check.

- On `HARP 1` (`2010-05-11 09:12 → 09:24 TAI`), `CRPIX` stepped smoothly by `(-1, -1) px` and the sky corner implied by `header CROTA2` moved smoothly by `(+0.501″, +0.529″)` (matching `0.5043″/px`), whereas `CRVAL1/2` jumped discontinuously by `(+1.084″, −0.461″)` (`2.28 px`) and `LON_MIN` became `NaN`.
- Mid-disk `HARP 195` (`2010-09-28 07:36 TAI`) showed the same `0.883 px` jump and `LON_MIN = NaN`, returning to `0.001 px` and a finite `LON_MIN` 12 minutes later.
- **Implied positional error bound** if a record were accepted anyway: **`~0 px`** if `CRVAL1/2` is the sole stale keyword, or at worst **`r × sin(0.06909°)` ≈ `0–2.3 px` (`0–1.15″`, `0–830 km`)** from disc centre to the solar limb if `CROTA2` were wrong.

Because this has **not** yet been checked directly against actual continuum sunspot pixels inside the downloaded FITS files, SSC conservatively treats affected frames as **failed** rather than accepting an unverified geometry.

## Estimated prevalence in JSOC `hmi.Mharp_720s`

Web searches performed on 27 December 2026 found **no published note or JSOC erratum** documenting this exact `+0.06909°` `CROTA2`/`CRVAL` discrepancy in `hmi.Mharp_720s` (absence from search results does not prove none exists).

To estimate prevalence independently, we ran a read-only DRMS metadata census querying one frame per month (`YYYY.MM.15_00:00:00_TAI`) across **May 2010–December 2014** and two frames per year (January and July) across **2015–2026** (80 requested dates; 3 timed out: `2022-07-15`, `2024-01-15`, `2026-07-15`):

| Period | Sampled dates | Total HARPs | `0.069°` mismatch | `> 0.5 px` error | Numbered-HARP slots failed | `0.069°` with `LON_MIN = NaN` | Normal HARPs with `LON_MIN = NaN` |
| --- | ---: | ---: | ---: | ---: | ---: | ---: | ---: |
| 2010 (May–Dec) | 8 | 44 | 1 (`2.3%`) | 1 | `0 / 7` | 1 | 13 |
| 2011 (Jan–Dec) | 12 | 152 | 2 (`1.3%`) | 2 | `1 / 12` | 2 | 40 |
| 2012 (Jan–Dec) | 12 | 150 | 3 (`2.0%`) | 3 | `0 / 12` | 3 | 45 |
| **2010–2012 subtotal** | **32** | **346** | **6 (`1.73%`)** | **6** | **`1 / 31` (`3.23%`)** | **6 / 6** | **98** |
| 2013 (Jan–Dec) | 12 | 171 | 0 | 0 | `0 / 12` | 0 | 50 |
| 2014 (Jan–Dec) | 12 | 193 | 0 | 0 | `0 / 11` | 0 | 58 |
| 2015–2026 (Jan & Jul) | 21 | 207 | 0 | 0 | `0 / 16` | 0 | 60 |

**Key caveats on this estimate:**
- **Confined to 2010–2012 in our sample** (zero hits in `571` HARPs across `2013–2026`), though the **exact end date inside 2012–2013 has not yet been determined**.
- **Wide uncertainty on slot failure rate:**
  - Any HARP in 2010–2012: **`6 / 346 = 1.73%`** (95% Wilson CI: `0.80%–3.73%`).
  - Dates with ≥ 1 affected HARP (numbered or unnumbered): **`6 / 32 = 18.75%`** (95% Wilson CI: `8.89%–35.31%`).
  - **Numbered-HARP slots failed** (the subset SSC processes): **`1 / 31 = 3.23%`** (95% Wilson CI: `0.57%–16.19%`). Applied crudely to the `117,120` 12-minute slots in May 2010–December 2012 (`16.1%` of the `726,960`-slot 2010–2026 archive), this suggests **~700 to ~19,000 affected slots** (~**0.1%–2.6%** of the full 16.6-year run). Treat this only as an order-of-magnitude bound until the exact count is measured from the completed catalogue's `coverage.parquet`.
- **`LON_MIN = NaN` is correlated, not diagnostic:** Every `0.069°` record in the census (`6 / 6`) had `LON_MIN = NaN`, but `98` normal 2010–2012 HARPs also had `LON_MIN = NaN` with clean geometry (`< 0.5 px`).
- **Separate observation not yet diagnosed:** On `2010-05-11`, `hmi.ic_45s` reported `CROTA2 ≈ 179.930°` while `hmi.Mharp_720s` reported `CROTA2 ≈ 180.083°` (`~0.153°` difference); SSC's WCS reprojection accounts for differing `CROTA2` values between continuum and HARP series.

## Impact on downstream analyses

- Affected slots remain explicitly marked `failed` (with `stage = "segmentation"`) in `coverage.parquet` and `catalog_metadata.json`.
- **Never treat these gaps as zero sunspots.** Filter or report the `failed` count separately from `no_spots` when computing daily/monthly averages across 2010–2012.
- If a future audit confirms on downloaded FITS images that `header CROTA2` aligns the HARP bitmap accurately while `CRVAL1/2` is stale, only the affected 2010–2012 timestamps need to be reprocessed—and any such override should be documented and flagged explicitly.

---

**See also:** [Known issues](index.md) · [1. Readiness and general limitations](../KNOWN_ISSUES.md) · [2. Dark-umbra U-Net dropout](dark-umbra-dropout.md) · [3. Limitations of magnetic field extrapolation](magnetic-extrapolation.md)
