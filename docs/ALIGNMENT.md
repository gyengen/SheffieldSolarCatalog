# Registration and HARP membership

The continuum is the reference grid. See [the measurement sequence](science/measurements.md) for the coordinate conventions and area equations. After north-up rotation SSC removes
symmetric padding to preserve the original HMI sampling and dimensions.
Before inference it transforms nine continuum points into magnetogram
pixel coordinates. A mismatch over 0.5 pixel or a different image shape
rejects the pair. This engineering tolerance needs calibration over more
observations. The registration check adds no further interpolation after north-up rotation.

For Mharp files, SSC converts the parent CCD reference pixel, patch offset,
plate scale and roll into a local TAN projection. It checks the patch origin
against CRVAL within 0.5 pixel. It projects the patch edges, then maps each
target pixel centre back to the nearest source class.

SSC retains codes 33 and 34, the weak-field and strong-field
members of the patch. Code 2 denotes strong field outside the patch. See
[Bobra et al. (2014), Table A.2](https://doi.org/10.1007/s11207-014-0529-3).
SSC intersects the full-disk prediction with these members and finite continuum
samples before labelling connected components. The YOLO coverage check uses
the same membership rule, including for unnumbered patches. The independent
overlap diagnostic still flags pixels shared by retained spot masks.

Pass the prepared continuum map to HarpPatch.roi_and_mask(continuum).
The old width and height arguments alone cannot express pointing or roll.
Manually created patches require the same geometry dictionary as from_file().
With strict=True errors propagate. In eager mode a bad pair can skip its observation and an invalid patch can skip its region. In streaming mode an invalid numbered patch fails the entire observation for retry. Enable logging to see
skips. Successful observation metadata includes alignment offsets, HARP
time differences and processing status. An observation rejected before
inference has no model metadata.

These checks compare angular coordinates at the recorded pointings.
They do not compensate for solar rotation between exposures. The HARP
record time and HMI exposure time can differ even at the same nominal slot.

## Reproduction

Follow the [testing guide](../TESTING.md) to repeat the area checks offline.
To include the full-resolution tests, set SSC_TEST_DATA to a directory containing a single matched continuum,
magnetogram and one or more Mharp bitmap FITS files. The files are external.
The reference case uses the 2023-07-01 12:00:00 TAI slot from the neural
network repository's ssc_data/data directory. The test runs preprocessing
and alignment independently of inference.

## Interpreting area

SSC evaluates the full spherical Jacobian on each image's own WCS.
For latitude B and longitude L in radians the surface element is
R² cos(B) |dL/dx dB/dy − dL/dy dB/dx| dx dy. The longitude gradients
take the shortest local angular difference across a wrap. Each strip includes
one neighbouring row and column on each side so that a change in crop does
not change the derivative at an otherwise identical pixel. No second
line-of-sight foreshortening factor is needed. The [area comparison](DATA_DICTIONARY.md#measurement-rows)
uses an independent calculation at the four WCS-transformed pixel corners.

## Long runs

The [streaming runner](STREAMING.md) records failed observations in the
index. A failed region triggers a retry of that entire observation on
resume. In-memory contouring retains the original per-region behaviour.

## Results for the reference case

Nine map control points gave at most 3.21e-10 pixel offset. All 17 bitmap
origins agreed within 0.000055 pixel. For a separate plausibility check,
nearest-sample active codes (2, 34) and quiet codes (1, 33) independently,
then compare the median absolute prepared radial field over each set,
ignoring non-finite values. Active exceeded quiet in all 10 numbered regions.
This single observation cannot establish general or subpixel accuracy.

## Membership check

For the 1 July 2023 12:00 TAI reference slot, the 10 numbered HARP boxes
included four pairs with shared pixels under the historical filter. With
membership enforced, the aligned masks have 441,163 member pixels before
the continuum validity check and no shared pixels.

The following comparison uses the same full-disk U-Net prediction and
component filters under both rules.

| Bitmap selection | Whole-spot entries | Pixel assignments | Distinct spot pixels |
|---|---:|---:|---:|
| dev9, values greater than one | 49 | 19,050 | 18,971 |
| dev10, codes 33 and 34 | 46 | 18,971 | 18,971 |

The 79 spot pixels previously attributed to HARP 9762 had code 2 there.
They remain part of one detection in HARP 9752. This checks attribution
on one observation. It does not establish the physical number of sunspots.
Use the original data and a fresh output directory to regenerate labels,
local feature IDs and regional totals. The coordinate frame, pixel-area
calculation, magnetic polarity convention and measurement units are unchanged.
