# 10. Magnetic complexity and polarity inversion lines

> **Dataset:** May 2010 – December 2025 · 480 matched HARP / NOAA region pairs within 60° of central meridian; 404 with available magnetic diagnostics · `ssc 0.3.2.dev1`
>
> **SSC parameters evaluated:** `magnetic_structure.strong_pil_length_mm`, `near_strong_pil_flux_mx`, `mean_gradient_g_mm`, `active_unsigned_flux_mx`.
>
> **Status:** SSC PIL, gradient, and active-flux diagnostics are **experimental** (see [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md)).

A **polarity inversion line (PIL)** marks the boundary where positive and negative magnetic fields meet at the solar surface. Active regions with long, high-gradient PILs store more magnetic stress and are classically linked with complex magnetic configurations ([Schrijver 2007](https://doi.org/10.1086/511857)).

Here we check whether SSC's magnetic diagnostics increase systematically across NOAA/SWPC's four Mount Wilson (Hale) magnetic complexity classes: from simple unipolar (**Alpha**) and bipolar (**Beta**) groups to mixed-polarity (**Beta-gamma**) and strongly sheared **Delta** regions (where opposite-polarity umbrae share a single penumbra). We match the 27-day active-region series to NOAA daily reports, keeping the 404 regions within 60° of central meridian that pass SSC's magnetogram coverage check.

## Magnetic diagnostics across NOAA Hale classes

![Strong PIL length, nearby flux and mean gradient by NOAA Hale class.](../assets/cross-catalog-hale-pil.svg)

*Figure 1. Distributions of strong-gradient PIL length (`strong_pil_length_mm`), magnetic flux within 15 Mm of strong PILs (`near_strong_pil_flux_mx`), and mean horizontal field gradient (`mean_gradient_g_mm`) across NOAA Hale classes for 404 active regions within 60° of central meridian. Boxes show medians and interquartile ranges; zeros in logarithmic panels sit at the plotting floor.*

SSC computes three PIL and gradient diagnostics alongside active unsigned flux: the length of high-gradient polarity inversion lines (`strong_pil_length_mm`), the magnetic flux concentrated within 15 Mm of those lines (`near_strong_pil_flux_mx`, an operational analogue of Schrijver's $R$ parameter), and the mean horizontal gradient across the active-region patch (`mean_gradient_g_mm`).

| Median SSC parameter | Alpha (110) | Beta (225) | Beta-gamma (47) | Delta (22) |
| --- | ---: | ---: | ---: | ---: |
| Strong PIL length (Mm) | 32.8 | 56.2 | 223.7 | 362.0 |
| Near-strong-PIL flux (10²¹ Mx) | 3.14 | 4.20 | 17.62 | 25.65 |
| Mean gradient (G/Mm) | 39.8 | 43.1 | 48.9 | 49.6 |
| Active unsigned flux (10²¹ Mx) | 3.77 | 5.99 | 18.19 | 31.37 |

All four medians rise monotonically from Alpha to Delta, with strong PIL length jumping elevenfold (32.8 to 362.0 Mm) and near-PIL flux jumping more than eightfold (3.14 to 25.65 × 10²¹ Mx). Tightening the longitude cut to 45° from central meridian preserves the same ordering. Mean gradient shows a much smaller contrast (39.8 to 49.6 G/Mm) because it averages across the full rectangular patch, including surrounding weak fields.

## What we learn

SSC's PIL length and near-PIL flux separate simple from magnetically complex NOAA classes strongly at the population level, as expected physically. Individual classes still overlap appreciably, and more complex regions also tend to be larger and carry more total magnetic flux; this check confirms consistent population behaviour rather than size-independent classification or flare-forecasting skill.

[Download 212-rotation active-region table (CSV)](../assets/solar-cycles-regions.csv) · [Download complete statistics & audit (JSON)](../assets/cross-catalog-results.json) · [Download analysis & figure script (Python)](../assets/cross-catalog-analysis.py)

**References.**
- C. J. Schrijver (2007), [A Characteristic Magnetic Field Pattern Associated with All Major Solar Flares and Its Use in Flare Forecasting](https://doi.org/10.1086/511857), *ApJ* 655, L117–L120.
- NOAA Space Weather Prediction Center (SWPC), *Solar Region Summaries (SRS)*, 2010–2025.

Observations courtesy of NASA/SDO and the HMI science team and NOAA/SWPC.

---

[All case studies](index.md) · [← Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation](morphology.md) · [Next → Magnetic field extrapolation: Critical height and polarity separation](modelling.md)
