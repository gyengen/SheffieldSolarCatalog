# From pixels to measurements

A change in measured sunspot area can come from the boundary, the viewing angle or both. To investigate a discrepancy, first compare masks on the same image grid. Then hold the mask fixed and compare the surface areas assigned to those pixels.

## Identify a spot and its umbrae

SSC aligns the continuum and magnetic images and uses HMI Active Region Patches (HARPs) to associate features with regions. Check [membership and overlap](../ALIGNMENT.md) before adding counts across patches. A patch identifier and a NOAA number describe different cataloguing systems.

The U-Net outlines the **whole spot**. In the default neural workflow K-means separates darker cores within eligible spots. A single whole spot may contain several umbrae. The penumbral mask contains the remaining whole-spot pixels. If the algorithm reports no umbra, inspect the continuum before interpreting that absence physically. The [model card](../MODEL_CARD.md) describes the training sample and detection limits.

## Measure the surface area

The projected pixel count gives the footprint on the image. Toward the limb, a pixel spans more solar surface. SSC estimates this area from the Jacobian of the transformation to heliographic longitude and latitude. A second calculation divides each pixel into two spherical triangles using its corners.

Compare `area_msh` and `spherical_area_msh` in millionths of a solar hemisphere. Agreement checks the geometry for a shared mask. It cannot establish the accuracy of the boundary. Consult the [data dictionary](../DATA_DICTIONARY.md) for missing values and units.

## Reference observation

The homepage shows the **1 July 2023, 12:00:00 TAI** SDO/HMI record. This slot corresponds to 11:59:23 UTC. The continuum exposure began at 11:59:08.9 UTC. The full disc uses false colour and enhanced contrast for display. The outlined region is NOAA 13354, HARP 9729.

![Whole spots in cyan and umbrae in pink on the HMI continuum](../assets/masks.png)

SSC 0.2.0.dev14 processed this observation on CPU using the released U-Net. The cyan boundaries enclose 17,197 whole-spot pixels in this patch, including 2,994 umbral pixels outlined in pink. These counts describe one observation at its original sampling.

![Estimated radial field in NOAA 13354](../assets/field.png)

The magnetic view shows the radial field estimated from a line-of-sight measurement under a radial-field assumption. Blue represents negative values and red positive values, with the display saturated at ±1,500 G. The assumption becomes particularly sensitive to viewing geometry near the limb. Magnetic outputs remain experimental.

The [archived inputs](https://github.com/cjing00923/Automated-Sunspot-Segmentation/tree/5e3658a389f2ac27c751eef303481dedc1645c8a/ssc_data/data) are identified by the [reference file checksums](https://github.com/gyengen/SheffieldSolarCatalog/blob/master/tests/data/hmi-20230701.json). Images courtesy of NASA/SDO and the HMI science team.

See [verification results](../VERIFICATION.md) and [known limitations](../KNOWN_ISSUES.md) before using these measurements in a study.
