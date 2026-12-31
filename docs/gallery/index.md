# Case studies

These case studies demonstrate how SSC can support solar physics research using real SDO/HMI observations. We explore established scientific relationships, compare measurements across solar catalogues, and highlight both agreements and methodological differences. The accompanying figures and, where applicable, downloadable datasets provide practical examples for researchers wishing to explore SSC’s scientific capabilities.

The studies progress from solar-cycle and catalogue comparisons to individual regions, sunspot measurements, and magnetic modelling. A recovered trend is a scientific consistency check, not a guarantee of accuracy for every observation.

**Note on magnetic products:** Optional potential-field extrapolation products (`magnetic_structure`, `potential_field`, `decay_index`) are **experimental**. Photospheric LOS-derived fluxes carry continuum-mask and viewing-angle caveats (`mu >= 0.8` recommended; see [Known issues](../KNOWN_ISSUES.md#geometry-and-magnetic-field-conventions) and [3. Limitations of magnetic field extrapolation](../issues/magnetic-extrapolation.md)).

| Case study | Objective |
| --- | --- |
| [**1. Two solar cycles: Butterfly diagram, Hale’s law, and Joy’s law**](solar-cycles.md) | Explore solar-cycle butterfly drift, magnetic polarity reversals, and bipolar tilt angles. |
| [**2. Tracking the solar cycle against WDC-SILSO**](silso-cycle.md) | Compare SSC sunspot area and active-region magnetic flux with the WDC-SILSO daily sunspot number. |
| [**3. Cross-catalogue comparison: Debrecen and NOAA/SWPC**](cross-catalog.md) | Compare active-region positions and whole-spot, umbral, and penumbral areas without treating any catalogue as ground truth. |
| [**4. Sunspot group growth**](noaa-13354-growth.md) | Follow the measured growth of a single sunspot group. |
| [**5. Magnetic evolution of NOAA 13354**](noaa-13354.md) | Reproduce changes in the spatial organisation of its magnetic field. |
| [**6. Umbra-to-whole-spot ratio across Cycles 24 & 25**](umbra-fraction.md) | Examine how umbral area fraction varies with spot size and across Cycles 24 & 25. |
| [**7. Sunspot magnetic flux and brightness**](spot-scaling.md) | Explore flux–area and brightness–size relations and viewing-angle effects. |
| [**8. Sunspot shape and viewing geometry**](spot-geometry.md) | Examine shape, perimeter–area scaling, group structure and foreshortening. |
| [**9. Sunspot morphology: McIntosh penumbral symmetry, Hale complexity, and limb orientation**](morphology.md) | Compare shape descriptors with McIntosh classes and test limb orientation. |
| [**10. Magnetic complexity and polarity inversion lines**](magnetic-complexity.md) | Compare PIL length, nearby flux and mean gradient across NOAA magnetic classes. |
| [**11. Magnetic field extrapolation: Critical height and polarity separation**](modelling.md) | Compare modelled critical height with polarity separation. |
| [**12. Magnetic flux, polarity separation, and critical height**](flux-scaling.md) | Compare region flux with SHARP and published scaling relations. |

For instructions on processing observations, inspecting labels, and analysing the catalogue, follow the [Research workflow](../guide/index.md).
