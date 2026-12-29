"""Measurement definitions available without loading images or querying JSOC."""

from difflib import get_close_matches


def _definitions():
    d = {}

    def add(unit_name, **items):
        for key, value in items.items():
            d[key] = f"{value} [{unit_name}]"

    add(
        "identifier",
        spot_key="Feature and image type",
        feature_id="Feature within exposure, HARP and NOAA region",
        noaa="NOAA active region",
        harpnum="HMI active-region patch",
        obs_type="Continuum or magnetogram",
        quantity="Measured physical quantity",
        unit="Image BUNIT or unknown",
        feature="Whole spot, umbra or penumbra only. Region denotes the model footprint",
        spot_id="Local component number, zero for the entire model region",
        parent_spot_id="Enclosing whole spot",
        area_method="Surface area estimator",
        device="Solver backend",
        quality_flags="Pipe-separated warnings or ok",
    )
    add("UTC", time="Continuum exposure time")
    add(
        "count",
        n_pixels="Footprint pixels on the relevant grid",
        n_valid="Finite image samples",
        spots="Whole spots in a patch",
        umbrae="Umbra components in a patch",
        umbra_count="Umbrae within the parent spot",
    )
    add(
        "fraction",
        valid_fraction="Valid samples divided by footprint size",
        flux_valid_fraction="Surface area with valid magnetic data divided by mask area",
        flux_imbalance="Signed divided by unsigned flux",
        umbra_fraction="Umbral surface area divided by whole-spot area, missing for unsplit spots",
        intensity_contrast="Mean intensity divided by local background minus one",
        area_disagreement="Absolute fractional difference of Jacobian and corner areas relative to the corner estimate",
        context_fraction="Valid fraction of the full model boundary",
        domain_imbalance="Signed divided by unsigned flux across the full boundary",
    )
    add(
        "arcsec",
        x_arcsec="Helioprojective centroid x",
        y_arcsec="Helioprojective centroid y",
        r_arcsec="Projected centroid distance from map origin",
        limb_distance_arcsec="Apparent solar radius minus centroid distance",
    )
    add(
        "degrees",
        lat_deg="Stonyhurst latitude",
        lon_deg="Carrington longitude modulo 360",
        lcm_deg="Stonyhurst longitude",
        theta_deg="Centroid azimuth from positive image x",
        orientation_deg="Image principal axis modulo 180",
        tilt_deg="Bipolar axis from local west towards north",
        inclination_deg="Mean acute angle to vertical",
        latitude_deg="Model centre Stonyhurst latitude",
        longitude_deg="Model centre Stonyhurst longitude",
    )
    for suffix, unit in [
        ("msh", "millionths of a solar hemisphere"),
        ("km2", "km²"),
        ("deg2", "square degrees"),
    ]:
        add(
            unit,
            **{
                "area_" + suffix: "Solar surface area using the recorded area method",
                "spherical_area_"
                + suffix: "Independent area from spherical triangles at pixel corners",
            },
        )
    add(
        "image unit",
        sum="Sum of finite samples, without area weighting",
        mean="Mean of finite samples",
        min="Minimum finite sample",
        max="Maximum finite sample",
        std="Population standard deviation",
        background_intensity="Median positive nonspot intensity in the HARP cutout",
        boundary_intensity="Mean intensity on the umbral side of the penumbra interface",
    )
    add(
        "Mx",
        positive_flux_mx="Integral of positive normal field",
        negative_flux_mx="Integral of negative normal field, retaining its sign",
        signed_flux_mx="Net normal magnetic flux through the footprint",
        unsigned_flux_mx="Integral of absolute normal field over the footprint. Photospheric values require complete magnetic coverage",
        near_strong_pil_flux_mx="Unsigned flux within 15 Mm of strong inversion-line segments",
        active_positive_flux_mx="Integral of positive unsmoothed normal field within the mesoscale active-flux mask (|B_smooth| >= 100 G)",
        active_negative_flux_mx="Integral of negative unsmoothed normal field within the mesoscale active-flux mask (|B_smooth| >= 100 G), retaining its sign",
        active_signed_flux_mx="Net unsmoothed normal magnetic flux within the mesoscale active-flux mask (|B_smooth| >= 100 G)",
        active_unsigned_flux_mx="Total unsigned unsmoothed normal magnetic flux within the mesoscale active-flux mask (|B_smooth| >= 100 G), excluding quiet-Sun background",
    )
    add(
        "px",
        x_px="Full-disc geometric centroid x",
        y_px="Full-disc geometric centroid y",
        magnetic_x_px="Absolute flux weighted centroid x",
        magnetic_y_px="Absolute flux weighted centroid y",
        perimeter_px="Four-direction Crofton perimeter",
        centroid_offset_px="Distance between geometric and magnetic centroids",
    )
    add("km", diameter_km="Diameter of a circle with equal surface area")
    add(
        "boolean",
        touches_boundary="Mask touches a cutout edge",
        has_umbra="Parent contains at least one umbra",
    )
    add(
        "dimensionless",
        mu="Cosine of the viewing angle",
        nn_mean_probability="Mean uncalibrated whole-spot score",
        nn_boundary_probability="Mean uncalibrated whole-spot score along the inner boundary",
        circularity="Four pi times pixel count divided by squared perimeter",
        eccentricity="Eccentricity from image moments",
        solidity="Mask to convex-hull area ratio",
        convexity="Hull to mask perimeter ratio",
        decay_index="Negative log slope of mean horizontal field above the inversion line versus height",
    )
    for prefix in ("field", "intensity"):
        add(
            "dimensionless",
            **{
                prefix + "_skewness": prefix.capitalize() + " standardised third moment",
                prefix + "_excess_kurtosis": prefix.capitalize()
                + " standardised fourth moment minus three",
            },
        )
    add(
        "Mm",
        pil_length_mm="Smoothed polarity inversion line length",
        strong_pil_length_mm="Inversion-line length with gradient at least 50 G/Mm",
        polarity_separation_mm="Separation of polarity centres",
        step_mm="Model grid spacing",
        height_mm="Geometric height above the lower boundary",
        h10_mm="First upward crossing of decay index 1",
        h15_mm="First upward crossing of decay index 1.5",
        h20_mm="First upward crossing of decay index 2",
    )
    add(
        "G",
        boundary_field_g="Mean absolute estimated radial field at the umbral interface",
        mean_bz="Mean model vertical field",
        mean_abs_bz="Mean absolute model vertical field",
        mean_bh="Mean horizontal field magnitude",
        mean_b="Mean total field magnitude",
        max_b="Maximum total field magnitude",
        std_b="Population standard deviation of total field magnitude",
        pil_mean_bh="Mean horizontal field above the photospheric inversion line",
    )
    add("G/Mm", mean_gradient_g_mm="Mean horizontal gradient magnitude of vertical field")
    add("erg", potential_energy_erg="Cumulative model energy in the fixed column up to this height")
    add("erg/cm³", energy_density="Mean squared model field divided by eight pi")
    add("dyn/cm²", magnetic_pressure="Mean magnetic pressure in Gaussian units")
    add(
        "count",
        unsplit_spots="Whole spots in a patch that did not meet the umbral split criterion",
    )
    add(
        "fraction",
        largest_spot_fraction="Area of the largest whole spot divided by total whole-spot area",
        contrast_aw="Area-weighted mean whole-spot intensity contrast",
    )
    add(
        "arcsec",
        x_arcsec_min="Minimum whole-spot centroid x (spread bound, not penumbral edge)",
        x_arcsec_max="Maximum whole-spot centroid x (spread bound, not penumbral edge)",
        y_arcsec_min="Minimum whole-spot centroid y (spread bound, not penumbral edge)",
        y_arcsec_max="Maximum whole-spot centroid y (spread bound, not penumbral edge)",
    )
    add("dimensionless", mu_aw="Area-weighted mean cosine of the viewing angle")
    add("G", mean_field_g="Area-weighted mean magnetogram radial field estimate across whole spots")
    from .atmosphere import DECAY, STRUCTURE
    from .metrics import EXTRA, FIELD
    from .potential import METRICS

    magnetic = set(FIELD + STRUCTURE + DECAY) | set(METRICS)
    for name in d:
        if name in {"sum", "mean", "max", "min", "std", "valid_fraction", "mean_field_g"}:
            d[name] += ". Experimental for magnetic data."
        elif name in magnetic:
            d[name] += ". Experimental magnetic diagnostic."
        elif (
            name
            in {
                "x_px",
                "y_px",
                "lat_deg",
                "lon_deg",
                "lcm_deg",
                "x_arcsec",
                "y_arcsec",
                "r_arcsec",
                "theta_deg",
            }
            or name.startswith(("area_", "spherical_area_"))
            and name != "area_method"
        ):
            d[name] += ". Numerically tested given the supplied mask and geometry."
        elif name in {"umbra_count", "umbrae", "has_umbra", "umbra_fraction"}:
            d[name] += ". Detected cores only. Independent boundary validation pending."
        elif name in EXTRA and name not in {"touches_boundary", "quality_flags"}:
            d[name] += ". Experimental diagnostic."
    return d


def describe(name=None):
    """Describe one measurement or return the full public dictionary."""
    definitions = _definitions()
    if name is None:
        return definitions
    if name not in definitions:
        raise ValueError(
            f"Unknown field {name!r}. Closest names {get_close_matches(name, definitions)}"
        )
    return definitions[name]


def exported_definitions(columns, include_regions, formats, model=None):
    """Include definitions only for the selected columns in the public tables."""
    from .analysis import REGION_ENRICHED, region_fields, table_columns
    from .io import TABLE_FORMATS

    if not set(formats) & TABLE_FORMATS:
        return {}
    selected = table_columns(columns, "sqlite" in formats)
    if include_regions:
        selected.extend(region_fields(columns))
        selected.extend(REGION_ENRICHED)
    if model:
        from .atmosphere import TABLES, fields
        from .potential import PotentialField

        config = PotentialField(**model)
        for table in TABLES:
            selected.extend(fields(table, config))
    definitions = describe()
    return {k: definitions[k] for k in dict.fromkeys(selected)}
