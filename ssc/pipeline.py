"""Public U-Net whole-spot segmentation and fixed K-means umbra refinement."""

from __future__ import annotations

import logging

import numpy as np

from .alignment import HARP_MEMBER_CODES, MAX_OFFSET, align_harp, verify_pair
from .catalog import Catalog, SunspotGroup
from .configuration import RUN_KEYS, preferences
from .detect import components, disk_maximum, separate_umbrae, umbra_method
from .index import CatalogIndex
from .measure import AREA_METHOD, COMPARISON_AREA_METHOD
from .neural import load_model, predict_full_disk
from .observation import Observation

log = logging.getLogger("ssc")


@preferences("device")
def contour(observations, *, strict=False, device="auto") -> Catalog:
    """Use U-Net for whole spots and fixed K-means settings for their umbrae."""
    if isinstance(observations, Observation):
        observations = [observations]
    else:
        observations = list(observations)
    needs_model = any(any(h.is_numbered for h in obs.harps) for obs in observations)
    loaded_model = load_model(device) if needs_model else None
    groups, model_info = [], {}
    checks = []
    for obs in observations:
        log.info("segmenting %s with U-Net and K-means", obs)
        try:
            found, info = _contour_one(obs, loaded_model, device, strict)
            groups.extend(found)
            if info:
                checks.append(info.pop("alignment"))
                model_info = info
        except Exception:
            if strict:
                raise
            log.warning("observation at %s failed; skipping", obs.time, exc_info=True)
    log.info("found %d active-region group(s)", len(groups))
    if checks:
        model_info["alignment"] = checks
    return Catalog(groups, model_info=model_info, strict=strict)


def _contour_one(
    obs: Observation, loaded_model, device, strict, *, predictor=None, regional=False, timings=None
):
    from astropy import units as u

    if not any(h.is_numbered for h in obs.harps):
        return [], None
    from time import perf_counter

    t0 = perf_counter()
    if regional:
        from .preprocess import prepare_map

        continuum = prepare_map(obs.continuum, "continuum")
        magnetogram = prepare_map(obs.magnetogram, "magnetogram", radial=False)
    else:
        continuum, magnetogram = obs.prepared()
    offset = verify_pair(continuum, magnetogram)
    t1 = perf_counter()
    disk_mask, probabilities, model_info = (predictor or predict_full_disk)(
        continuum.data, device=device, loaded_model=loaded_model, return_probabilities=True
    )
    if timings is not None:
        timings.update(prepare_and_align=t1 - t0, inference=perf_counter() - t1)
    model_info = dict(model_info)
    checks = {
        "time_utc": obs.time.isoformat(),
        "tolerance_px": MAX_OFFSET,
        "max_map_offset_px": offset,
        "harps": [],
    }
    model_info["alignment"] = checks
    model_info["time_scale"] = "UTC"
    model_info["component_connectivity"] = 8
    model_info["harp_member_codes"] = list(HARP_MEMBER_CODES)
    model_info["area_method"] = AREA_METHOD
    model_info["comparison_area_method"] = COMPARISON_AREA_METHOD
    model_info["umbra_refinement"] = umbra_method()
    maximum = disk_maximum(continuum.data)
    checks["continuum_scale_max"] = maximum
    ny, nx = continuum.data.shape
    if disk_mask.shape != (ny, nx):
        raise ValueError(f"model mask {disk_mask.shape} does not match map {(ny, nx)}")
    images = {"continuum": continuum, "magnetogram": magnetogram}
    groups = []

    for harp in obs.harps:
        if not harp.is_numbered:
            continue
        record = {
            "harpnum": harp.harpnum,
            "noaa": harp.noaa,
            "time_offset_s": (harp.time - obs.time).total_seconds(),
        }
        if len(harp.noaa_ars) > 1:
            record["noaa_ars"] = list(harp.noaa_ars)
        checks["harps"].append(record)
        try:
            bl, tr, member, origin_error = align_harp(harp, continuum)
            record["origin_error_px"] = origin_error
            record["member_pixels"] = int(member.sum())
            x0, y0 = (int(v) for v in bl)
            x1, y1 = (int(v) for v in tr)
            if not (0 <= x0 <= x1 < nx and 0 <= y0 <= y1 < ny):
                raise ValueError(f"HARP bounds {bl}, {tr} outside {(nx, ny)}")
            c_sub = continuum.submap(bottom_left=bl * u.pixel, top_right=tr * u.pixel)
            nn_region = disk_mask[y0 : y1 + 1, x0 : x1 + 1]
            if c_sub.data.shape != member.shape or nn_region.shape != member.shape:
                raise ValueError(
                    f"HARP/model mask {member.shape} does not match cutout/ROI "
                    f"{c_sub.data.shape}/{nn_region.shape}"
                )
            # Off-limb pixels were zero-filled for inference only.
            valid = nn_region & member & np.isfinite(c_sub.data)
            penumbra_contours, spots = components(valid)
            whole_spot = spots > 0
            umbra_contours, cores, umbra_parent_spot_ids, unsplit = separate_umbrae(
                c_sub.data, spots
            )
            record["unsplit_spot_ids"] = list(unsplit)
            groups.append(
                SunspotGroup(
                    noaa=harp.noaa,
                    time=obs.time,
                    harpnum=harp.harpnum,
                    regional=regional,
                    roi=(tuple(int(v) for v in bl), tuple(int(v) for v in tr)),
                    penumbra=penumbra_contours,
                    umbra=umbra_contours,
                    penumbra_mask=whole_spot,
                    umbra_mask=cores > 0,
                    pixel_ids={"penumbra": spots, "umbra": cores},
                    umbra_parent_ids=umbra_parent_spot_ids,
                    unsplit_ids=unsplit,
                    images=images,
                    probabilities=None
                    if probabilities is None
                    else probabilities[y0 : y1 + 1, x0 : x1 + 1].copy(),
                )
            )
            record["status"] = "processed" if record["member_pixels"] else "no_members"
        except Exception as exc:
            record.update(status="skipped", reason=str(exc))
            if strict:
                raise
            log.warning("NOAA %s at %s failed; skipping", harp.noaa, obs.time, exc_info=True)
    # Quantify shared detections without changing the HARP inclusion rule.
    checks["shared_spot_pixels"] = []
    for i, group in enumerate(groups):
        for other in groups[:i]:
            x, y = np.maximum(group.roi[0], other.roi[0])
            x1, y1 = np.minimum(group.roi[1], other.roi[1])
            if x <= x1 and y <= y1:

                def part(g, x=x, y=y, x1=x1, y1=y1):
                    a, b = g.roi[0]
                    return g.whole_spot_mask[y - b : y1 - b + 1, x - a : x1 - a + 1]

                checks["shared_spot_pixels"].append(
                    dict(
                        harps=[group.harpnum, other.harpnum],
                        pixels=int((part(group) & part(other)).sum()),
                    )
                )
                if checks["shared_spot_pixels"][-1]["pixels"]:
                    group.overlap = other.overlap = True
    return groups, model_info


@preferences(*RUN_KEYS)
def run(
    start,
    end=None,
    *,
    cadence=60,
    email=None,
    data_dir="ssc_data",
    out_dir="ssc_output",
    formats=("csv", "png"),
    columns="basic",
    include_regions=True,
    extrapolation=False,
    full_disk=False,
    strict=False,
    device="auto",
    style=None,
    poll_seconds=10,
    max_wait_polls=60,
    harp_tolerance_minutes=12,
    export_method="url",
    batch_size=24,
    streaming=True,
    resume=True,
    progress=None,
    local=False,
    quality="flag",
) -> CatalogIndex | Catalog:
    """Download, segment, measure and save an HMI time series.

    Set extrapolation=True or pass PotentialField for optional magnetic profiles.
    formats selects files. columns selects a table preset (basic, magnetic,
    morphology, quality or all) or a list of measurement names. Set
    include_regions=False to suppress separate regional summary tables.
    export_method selects JSOC transfer packaging (``"url"`` or ``"url-tar"``).
    batch_size sets the number of requested slots per streaming JSOC export batch.

    Streaming (default) keeps one observation in memory and returns a
    CatalogIndex. With resume=True, reuse matching committed observations
    from out_dir. A fresh run preserves previous output in its own directory.
    Use streaming=False for the original in-memory Catalog. This mode
    always processes the full request and ignores resume and batch_size.
    """
    options = locals().copy()
    from .planning import validate
    from .streaming import destination, run_streaming

    options = validate(options)
    if streaming:
        return run_streaming(**options)
    from .planning import hardware

    load_model(hardware(device))
    out_dir = destination(options["out_dir"], False)
    formats, data_dir = options["formats"], options["data_dir"]
    from .fetch import download

    observations = download(
        start,
        end,
        cadence=cadence,
        email=email,
        data_dir=data_dir,
        poll_seconds=poll_seconds,
        max_wait_polls=max_wait_polls,
        harp_tolerance_minutes=harp_tolerance_minutes,
        export_method=export_method,
    )
    catalog = contour(observations, strict=strict, device=device)
    catalog.save(
        out_dir,
        formats=formats,
        columns=columns,
        include_regions=include_regions,
        style=style,
        full_disk=full_disk,
    )
    return catalog
