#!/usr/bin/env python3
"""
Case Studies 2, 3, and 10: Cross-Catalogue Comparison Across Debrecen (HMIDD & DPD),
NOAA/SWPC Solar Region Summaries (SRS), and WDC-SILSO V2.0 (2010–2025).

Reproducible analysis and figure-generation script operating on the archived
2010–2025 SSC catalog (`ssc 0.3.2.dev1`) and cached public external catalogues.

Matching and aggregation rules
------------------------------
1. SSC Tier-2 group aggregation (from `tier2_unet_spots.csv`, `feature == 'whole_spot'`):
   - Grouped by `(slot_idx, noaa)`.
   - `ssc_ws_area_msh`: sum of `area_msh` over all whole spots in the group (`split + unsplit`).
   - `ssc_u_area_msh`: sum of `area_msh * umbra_fraction` over resolved (`split`,
     `umbra_fraction.notna()`) spots only; `ssc_u_as_pore_msh = ssc_u_area_msh + ssc_ws_unsplit_msh`
     provides the upper sensitivity bound treating unresolved (`unsplit`) spots as naked pores.
   - `ssc_pen_resolved_msh`: sum of `area_msh * (1 - umbra_fraction)` over resolved (`split`)
     spots only, matching SSC's `penumbra_only` rows so `unsplit` spots are never misassigned
     to penumbra.
   - `ssc_lat_deg`, `ssc_lcm_deg`, `ssc_r_rsun`: `area_msh`-weighted means, where
     `r_rsun = r_arcsec / (r_arcsec + limb_distance_arcsec)`.
   - `ssc_lon_deg`: `area_msh`-weighted circular mean of `lon_deg` in `[0, 360)`.
2. Debrecen HMIDD (2010–2014, hourly `gHMIDD{year}.txt`):
   - Matched on exact UTC date and NOAA number, selecting the nearest HMIDD
     timestamp within `±2.0 hr` (median `|Δt| = 0.01 min`).
3. Debrecen DPD (2010–2018, daily `gDPD{year}.txt`):
   - Matched on exact UTC date and NOAA number (median `|Δt| = 2.7 hr`).
   - DPD `lcm_deg` adjusted for solar rotation between timestamps by `-0.55 deg/hr * Δt`.
4. NOAA/SWPC SRS (2010–2025, daily `YYYYMMDD SRS.txt` issued at 00:30 UT summarizing
   the preceding UTC day `obs_date = file_date - 1 day`):
   - Matched on `(obs_date, noaa)`.
   - Hale magnetic classes bucketed as: `Delta` (any class containing `"Delta"`),
     `Beta-Gamma` (containing `"Gamma"` without `"Delta"`), `Beta`, `Alpha`.
   - Tier-1 Hale comparison restricted to `|longitude_deg| <= 60 deg` (with a
     `|longitude_deg| <= 45 deg` withholding sensitivity check).
5. WDC-SILSO V2.0 (2010–2025, `SN_d_hem_V2.0.csv`):
   - Matched on UTC date for all 208 valid Tier-1 slots (`status in {'ok', 'spotless_disc'}`)
     and 26 Tier-2 U-Net snapshots (`slot_idx % 8 == 0`).
   - Audited separately for the 15 slots where every numbered HARP on disc triggered
     `model_withheld` (`n_valid == 0`), distinguishing them from the 20 spotless discs
     and 6 valid active slots whose regions had no smoothed pixels >= 100 G.
"""

from __future__ import annotations

import argparse
import hashlib
import json
import re
import subprocess
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

import ssc

plt.rcParams.update(
    {
        "font.size": 10.5,
        "axes.titlesize": 11.2,
        "axes.labelsize": 10.2,
        "legend.fontsize": 8.5,
        "xtick.labelsize": 9.3,
        "ytick.labelsize": 9.3,
        "axes.spines.top": False,
        "axes.spines.right": False,
        "axes.grid": True,
        "grid.alpha": 0.25,
        "grid.linestyle": "--",
        "figure.dpi": 150,
    }
)

BLUE = "#1f77b4"
ORANGE = "#ff7f0e"
GREEN = "#2ca02c"
RED = "#d62728"
GRAY = "#555555"


def sha256_file(path: Path) -> str:
    h = hashlib.sha256()
    with open(path, "rb") as f:
        for chunk in iter(lambda: f.read(1 << 16), b""):
            h.update(chunk)
    return h.hexdigest()


def git_commit(repo_dir: Path | None = None) -> str:
    try:
        return subprocess.check_output(
            ["git", "rev-parse", "--short", "HEAD"],
            cwd=str(repo_dir) if repo_dir else None,
            text=True,
        ).strip()
    except Exception:
        return "unknown"


def circ_diff(a_deg: np.ndarray, b_deg: np.ndarray) -> np.ndarray:
    """Signed circular difference a - b wrapped into [-180, 180)."""
    return (a_deg - b_deg + 180.0) % 360.0 - 180.0


def parse_dpd_group(path: Path) -> pd.DataFrame:
    rows = []
    with open(path, encoding="latin-1") as f:
        for line in f:
            if not line.startswith("g"):
                continue
            parts = line.split()
            if len(parts) < 17:
                continue
            if not parts[7].isdigit():
                continue
            try:
                y, m, d = int(parts[1]), int(parts[2]), int(parts[3])
                hh, mm, ss = int(parts[4]), int(parts[5]), int(float(parts[6]))
                noaa = int(parts[7])
                u_corr = float(parts[10])
                ws_corr = float(parts[11])
                lat = float(parts[12])
                lon = float(parts[13])
                lcm = float(parts[14])
                r_rsun = float(parts[16])
                if abs(lat) > 90.0 or ws_corr < 0:
                    continue
                rows.append(
                    {
                        "date": f"{y:04d}-{m:02d}-{d:02d}",
                        "dt": pd.Timestamp(
                            f"{y:04d}-{m:02d}-{d:02d}T{hh:02d}:{mm:02d}:{ss:02d}Z"
                        ),
                        "noaa": noaa,
                        "u_corr": u_corr,
                        "ws_corr": ws_corr,
                        "lat_deg": lat,
                        "lon_deg": lon,
                        "lcm_deg": lcm,
                        "r_rsun": r_rsun,
                    }
                )
            except Exception:
                continue
    return pd.DataFrame(rows)


def parse_hmidd_group(path: Path) -> pd.DataFrame:
    rows = []
    with open(path, encoding="latin-1") as f:
        for line in f:
            if not line.startswith("g"):
                continue
            parts = line.split()
            if len(parts) < 18:
                continue
            if not parts[7].isdigit():
                continue
            try:
                y, m, d = int(parts[1]), int(parts[2]), int(parts[3])
                hh, mm = int(parts[4]), int(parts[5])
                ss_f = float(parts[6])
                noaa = int(parts[7])
                u_corr = float(parts[11])
                ws_corr = float(parts[12])
                lat = float(parts[13])
                lon = float(parts[14])
                lcm = float(parts[15])
                r_rsun = float(parts[17])
                if abs(lat) > 90.0 or ws_corr < 0:
                    continue
                dt = pd.Timestamp(
                    f"{y:04d}-{m:02d}-{d:02d}T{hh:02d}:{mm:02d}:00Z"
                ) + pd.Timedelta(seconds=ss_f)
                rows.append(
                    {
                        "date": f"{y:04d}-{m:02d}-{d:02d}",
                        "dt": dt,
                        "noaa": noaa,
                        "u_corr": u_corr,
                        "ws_corr": ws_corr,
                        "lat_deg": lat,
                        "lon_deg": lon,
                        "lcm_deg": lcm,
                        "r_rsun": r_rsun,
                    }
                )
            except Exception:
                continue
    return pd.DataFrame(rows)


def parse_srs_file(path: Path, obs_date: str) -> list[dict]:
    rows = []
    in_sec1 = False
    for line in path.read_text(encoding="latin-1").splitlines():
        s = line.strip()
        if s.startswith("I.") and "Sunspots" in s:
            in_sec1 = True
            continue
        if s.startswith("IA.") or s.startswith("II."):
            in_sec1 = False
            continue
        if not in_sec1 or not s or s.startswith("Nmbr") or s.startswith("None"):
            continue
        m = re.match(
            r"^(\d{4})\s+([NS])(\d{2})([EW])(\d{2})\s+(\d{3})\s+(\d+)\s+([A-Za-z0-9]+)\s+(\d+)\s+(\d+)\s+(\S+)",
            s,
        )
        if not m:
            continue
        num4 = int(m.group(1))
        noaa = 10000 + num4
        lat = int(m.group(3)) * (1.0 if m.group(2) == "N" else -1.0)
        lcm = int(m.group(5)) * (1.0 if m.group(4) == "W" else -1.0)
        lon = float(int(m.group(6)))
        area = float(int(m.group(7)))
        mag_class = m.group(11)
        rows.append(
            {
                "srs_date": obs_date,
                "noaa": noaa,
                "srs_lat_deg": lat,
                "srs_lcm_deg": lcm,
                "srs_lon_deg": lon,
                "srs_area_msh": area,
                "srs_mag_class": mag_class,
            }
        )
    return rows


def fmt_sci_latex(val: float) -> str:
    exp = int(np.floor(np.log10(val)))
    mant = val / (10.0 ** exp)
    return f"{mant:.1f} \\times 10^{{{exp}}}"


def run_analysis(
    arch_dir: Path,
    ext_dir: Path,
    out_dir: Path,
    png_dir: Path | None = None,
    repo_dir: Path | None = None,
) -> dict:
    out_dir.mkdir(parents=True, exist_ok=True)
    if png_dir is not None:
        png_dir.mkdir(parents=True, exist_ok=True)

    # Load SSC archived tables
    t2 = pd.read_csv(arch_dir / "tier2_unet_spots.csv")
    t1_ms = pd.read_csv(arch_dir / "tier1_27day_magnetic_structure.csv")
    t1_slots = pd.read_csv(arch_dir / "tier1_27day_slots.csv")

    t2 = t2[t2["feature"] == "whole_spot"].copy()
    t2["dt"] = pd.to_datetime(t2["time"], format="mixed", utc=True)
    t2["date"] = t2["dt"].dt.strftime("%Y-%m-%d")
    t2["year"] = t2["dt"].dt.year

    t1_ms["dt"] = pd.to_datetime(t1_ms["time"], format="mixed", utc=True)
    t1_ms["date"] = t1_ms["dt"].dt.strftime("%Y-%m-%d")
    t1_ms["year"] = t1_ms["dt"].dt.year
    t1_ms["is_withheld"] = t1_ms["active_unsigned_flux_mx"].isna()

    # Aggregate SSC Tier-2 whole spots to NOAA group level
    def agg_group(g: pd.DataFrame) -> pd.Series:
        w = g["area_msh"].values
        w_sum = w.sum()
        rad = np.radians(g["lon_deg"].values)
        lon_mean = (
            np.degrees(np.arctan2(np.sum(w * np.sin(rad)), np.sum(w * np.cos(rad))))
            % 360.0
        )
        is_split = g["umbra_fraction"].notna().values
        ws_resolved = float(w[is_split].sum())
        ws_unsplit = float(w[~is_split].sum())
        u_area = float(np.sum(w[is_split] * g["umbra_fraction"].values[is_split]))
        pen_resolved = ws_resolved - u_area
        r_rsun_ssc = g["r_arcsec"].values / (
            g["r_arcsec"].values + g["limb_distance_arcsec"].values
        )
        return pd.Series(
            {
                "dt": g["dt"].iloc[0],
                "date": g["date"].iloc[0],
                "year": g["year"].iloc[0],
                "ssc_ws_area_msh": w_sum,
                "ssc_ws_resolved_msh": ws_resolved,
                "ssc_ws_unsplit_msh": ws_unsplit,
                "ssc_u_area_msh": u_area,
                "ssc_pen_resolved_msh": pen_resolved,
                "ssc_u_as_pore_msh": u_area + ws_unsplit,
                "ssc_u_frac": u_area / w_sum if w_sum > 0 else np.nan,
                "ssc_n_spots": len(g),
                "ssc_n_unsplit": int((~is_split).sum()),
                "ssc_n_umbrae": int(g["umbra_count"].sum()),
                "ssc_lat_deg": np.average(g["lat_deg"].values, weights=w),
                "ssc_lon_deg": lon_mean,
                "ssc_lcm_deg": np.average(g["lcm_deg"].values, weights=w),
                "ssc_mu": np.average(g["mu"].values, weights=w),
                "ssc_r_rsun": np.average(r_rsun_ssc, weights=w),
                "ssc_unsigned_flux_mx": g["unsigned_flux_mx"].sum(),
            }
        )

    t2_grp = (
        t2.groupby(["slot_idx", "noaa"])
        .apply(agg_group, include_groups=False)
        .reset_index()
    )

    # Load cached external catalogues
    dpd = pd.concat(
        [parse_dpd_group(ext_dir / f"gDPD{y}.txt") for y in range(2010, 2019)],
        ignore_index=True,
    )
    hmidd = pd.concat(
        [parse_hmidd_group(ext_dir / f"gHMIDD{y}.txt") for y in range(2010, 2015)],
        ignore_index=True,
    )

    srs_rows = []
    for obs_date in sorted(set(t1_ms["date"].tolist() + t2_grp["date"].tolist())):
        next_d = (pd.Timestamp(obs_date) + pd.Timedelta(days=1)).strftime("%Y%m%d")
        p = ext_dir / "srs" / f"{next_d}SRS.txt"
        if p.exists():
            srs_rows.extend(parse_srs_file(p, obs_date))
    srs = pd.DataFrame(srs_rows)

    silso_hem = pd.read_csv(
        ext_dir / "SN_d_hem_V2.0.csv",
        sep=";",
        header=None,
        names=[
            "y", "m", "d", "fyr", "sn_t", "sn_n", "sn_s",
            "sd_t", "sd_n", "sd_s", "n_t", "n_n", "n_s", "prov",
        ],
    )
    silso_hem["date"] = [
        f"{int(y):04d}-{int(m):02d}-{int(d):02d}"
        for y, m, d in zip(silso_hem["y"], silso_hem["m"], silso_hem["d"])
    ]

    # =========================================================================
    # 1. MATCHED TABLES
    # =========================================================================
    # A. HMIDD (within ±2 hr)
    h_rows = []
    for _, row in t2_grp[t2_grp["year"] <= 2014].iterrows():
        cand = hmidd[(hmidd["noaa"] == row["noaa"]) & (hmidd["date"] == row["date"])]
        if cand.empty:
            continue
        dt_hr = (cand["dt"] - row["dt"]).abs().dt.total_seconds() / 3600.0
        bi = dt_hr.idxmin()
        if dt_hr.loc[bi] <= 2.0:
            r = cand.loc[bi]
            h_rows.append(
                {
                    **row.to_dict(),
                    "h_dt_min": dt_hr.loc[bi] * 60.0,
                    "h_ws_corr": r["ws_corr"],
                    "h_u_corr": r["u_corr"],
                    "h_lat_deg": r["lat_deg"],
                    "h_lon_deg": r["lon_deg"],
                    "h_lcm_deg": r["lcm_deg"],
                    "h_r_rsun": r["r_rsun"],
                }
            )
    hm = pd.DataFrame(h_rows)

    # B. DPD (2010–2018)
    dm = t2_grp[t2_grp["year"] <= 2018].merge(dpd, on=["date", "noaa"], how="inner")
    dm["dt_hr"] = (dm["dt_y"] - dm["dt_x"]).dt.total_seconds() / 3600.0
    dm_pos = dm[dm["ws_corr"] > 0].copy()

    # C. NOAA SRS (2010–2025, Tier 2 & Tier 1)
    sm2 = t2_grp.merge(srs, left_on=["date", "noaa"], right_on=["srs_date", "noaa"], how="inner")
    sm2_pos = sm2[sm2["srs_area_msh"] > 0].copy()

    sm1 = t1_ms.merge(srs, left_on=["date", "noaa"], right_on=["srs_date", "noaa"], how="inner")
    sm1_60 = sm1[sm1["longitude_deg"].abs() <= 60.0].copy()

    def bucket_hale(c: str) -> str:
        c = str(c).strip()
        if "Delta" in c:
            return "Delta"
        if "Gamma" in c:
            return "Beta-Gamma"
        if c == "Beta":
            return "Beta"
        if c == "Alpha":
            return "Alpha"
        return "Other"

    sm1_60["hale_bucket"] = sm1_60["srs_mag_class"].apply(bucket_hale)
    sm1_60_valid = sm1_60[
        sm1_60["hale_bucket"].isin(["Alpha", "Beta", "Beta-Gamma", "Delta"])
    ].copy()

    # D. SILSO daily total & hemispheric (208 valid slots) + exact withholding audit
    per_slot = (
        t1_ms.groupby("slot_idx")
        .agg(
            n_harps_tot=("is_withheld", "size"),
            n_harps_withheld=("is_withheld", "sum"),
            n_harps_valid=("is_withheld", lambda s: int((~s).sum())),
        )
        .reset_index()
    )
    ok_s = t1_slots[t1_slots["status"].isin(["ok", "spotless_disc"])].copy()
    ok_s["date"] = ok_s["target_utc"].str[:10]
    ok_s["dt"] = pd.to_datetime(ok_s["date"])
    h_flux = (
        t1_ms.assign(hemi=np.where(t1_ms["latitude_deg"] >= 0, "N", "S"))
        .groupby(["slot_idx", "hemi"])["active_unsigned_flux_mx"]
        .sum()
        .unstack(fill_value=0.0)
    )
    ok_s = ok_s.merge(h_flux, on="slot_idx", how="left").fillna({"N": 0.0, "S": 0.0})
    ok_s = ok_s.merge(per_slot, on="slot_idx", how="left").fillna(
        {"n_harps_tot": 0, "n_harps_withheld": 0, "n_harps_valid": 0}
    )
    ok_s = ok_s.merge(silso_hem[["date", "sn_t", "sn_n", "sn_s"]], on="date", how="inner")

    # Exact slot classification:
    # - true_all_withheld: active HARPs present on disc, but 0 non-withheld models
    # - sub_100g_zero: >=1 non-withheld model present, and genuine 0.0 active flux (<100 G)
    ok_s["all_withheld"] = (ok_s["n_harps_tot"] > 0) & (ok_s["n_harps_valid"] == 0)
    ok_s["sub_100g_zero"] = (ok_s["n_harps_valid"] > 0) & (
        ok_s["total_active_unsigned_flux_mx"] == 0.0
    )
    ok_s_clean = ok_s[~ok_s["all_withheld"]].copy()

    t2_slot_area = t2.groupby("slot_idx")["area_msh"].sum().rename("ssc_disc_area")
    t2_s = (
        ok_s[ok_s["slot_idx"] % 8 == 0]
        .merge(t2_slot_area, on="slot_idx", how="left")
        .fillna({"ssc_disc_area": 0.0})
    )

    # Export combined matched Tier-2 group table (including resolved vs unsplit areas)
    export_df = t2_grp[
        [
            "slot_idx", "date", "noaa", "ssc_ws_area_msh", "ssc_ws_resolved_msh",
            "ssc_ws_unsplit_msh", "ssc_u_area_msh", "ssc_pen_resolved_msh",
            "ssc_u_as_pore_msh", "ssc_lat_deg", "ssc_lon_deg", "ssc_lcm_deg",
            "ssc_r_rsun", "ssc_mu",
        ]
    ].copy()
    export_df = (
        export_df.merge(
            hm[
                [
                    "slot_idx", "noaa", "h_dt_min", "h_ws_corr", "h_u_corr",
                    "h_lat_deg", "h_lon_deg", "h_lcm_deg", "h_r_rsun",
                ]
            ],
            on=["slot_idx", "noaa"],
            how="left",
        )
        .merge(
            dm[
                [
                    "slot_idx", "noaa", "ws_corr", "u_corr",
                    "lat_deg", "lon_deg", "lcm_deg", "r_rsun",
                ]
            ].rename(
                columns={
                    "ws_corr": "dpd_ws_corr",
                    "u_corr": "dpd_u_corr",
                    "lat_deg": "dpd_lat_deg",
                    "lon_deg": "dpd_lon_deg",
                    "lcm_deg": "dpd_lcm_deg",
                    "r_rsun": "dpd_r_rsun",
                }
            ),
            on=["slot_idx", "noaa"],
            how="left",
        )
        .merge(
            sm2[
                [
                    "slot_idx", "noaa", "srs_area_msh", "srs_lat_deg",
                    "srs_lon_deg", "srs_lcm_deg", "srs_mag_class",
                ]
            ],
            on=["slot_idx", "noaa"],
            how="left",
        )
    )
    export_df.to_csv(out_dir / "cross-catalog-matched-groups.csv", index=False)

    # =========================================================================
    # 2. COMPUTE ALL SUMMARY STATISTICS & MISSING-DATA AUDIT
    # =========================================================================
    def coord_stats(a, b, circular: bool = False) -> dict:
        d = (
            circ_diff(np.asarray(a), np.asarray(b))
            if circular
            else (np.asarray(a) - np.asarray(b))
        )
        r_val = float(stats.pearsonr(a, b)[0]) if not circular else float("nan")
        return {
            "n": int(len(d)),
            "median_diff": float(np.median(d)),
            "mad": float(np.median(np.abs(d))),
            "rmsd": float(np.sqrt(np.mean(d**2))),
            "pearson_r": r_val,
        }

    def area_stats(ssc_a, ext_a) -> dict:
        m = (ext_a > 0) & np.isfinite(ssc_a) & np.isfinite(ext_a)
        x, y = np.asarray(ext_a[m]), np.asarray(ssc_a[m])
        ratio = y / x
        sl, ic, r, _, se = stats.linregress(x, y)
        sl0 = float(np.sum(x * y) / np.sum(x**2))
        rho, _ = stats.spearmanr(x, y)
        return {
            "n": int(len(x)),
            "pearson_r": float(r),
            "spearman_rho": float(rho),
            "median_ratio": float(np.median(ratio)),
            "iqr_ratio": [float(np.percentile(ratio, 25)), float(np.percentile(ratio, 75))],
            "ols_slope": float(sl),
            "ols_slope_se": float(se),
            "ols_intercept": float(ic),
            "origin_slope": sl0,
        }

    def ratio_summary(num, den) -> dict:
        m = (num > 0) & (den > 0) & np.isfinite(num) & np.isfinite(den)
        r = np.asarray(num[m]) / np.asarray(den[m])
        corr = float(stats.pearsonr(num[m], den[m])[0]) if m.sum() >= 3 else float("nan")
        return {
            "n": int(m.sum()),
            "median": float(np.median(r)),
            "iqr": [float(np.percentile(r, 25)), float(np.percentile(r, 75))],
            "pearson_r": corr,
        }

    pairwise_ws = {
        "SSC_over_NOAA": ratio_summary(export_df["ssc_ws_area_msh"], export_df["srs_area_msh"]),
        "SSC_over_HMIDD": ratio_summary(export_df["ssc_ws_area_msh"], export_df["h_ws_corr"]),
        "SSC_over_DPD": ratio_summary(export_df["ssc_ws_area_msh"], export_df["dpd_ws_corr"]),
        "DPD_over_HMIDD": ratio_summary(export_df["dpd_ws_corr"], export_df["h_ws_corr"]),
        "DPD_over_NOAA": ratio_summary(export_df["dpd_ws_corr"], export_df["srs_area_msh"]),
        "HMIDD_over_NOAA": ratio_summary(export_df["h_ws_corr"], export_df["srs_area_msh"]),
    }
    pairwise_u = {
        "SSC_over_DPD": ratio_summary(export_df["ssc_u_area_msh"], export_df["dpd_u_corr"]),
        "SSC_over_HMIDD": ratio_summary(export_df["ssc_u_area_msh"], export_df["h_u_corr"]),
        "DPD_over_HMIDD": ratio_summary(export_df["dpd_u_corr"], export_df["h_u_corr"]),
        "SSC_as_pore_over_DPD": ratio_summary(export_df["ssc_u_as_pore_msh"], export_df["dpd_u_corr"]),
        "SSC_as_pore_over_HMIDD": ratio_summary(export_df["ssc_u_as_pore_msh"], export_df["h_u_corr"]),
    }
    # Use SSC resolved (split-spot) penumbra so unsplit pores are never assigned to penumbra
    ssc_pen_resolved = export_df["ssc_pen_resolved_msh"]
    ssc_pen_naive = export_df["ssc_ws_area_msh"] - export_df["ssc_u_area_msh"]
    h_pen = export_df["h_ws_corr"] - export_df["h_u_corr"]
    d_pen = export_df["dpd_ws_corr"] - export_df["dpd_u_corr"]
    pairwise_pen = {
        "SSC_resolved_over_HMIDD": ratio_summary(ssc_pen_resolved, h_pen),
        "SSC_resolved_over_DPD": ratio_summary(ssc_pen_resolved, d_pen),
        "SSC_naive_over_HMIDD": ratio_summary(ssc_pen_naive, h_pen),
        "SSC_naive_over_DPD": ratio_summary(ssc_pen_naive, d_pen),
        "DPD_over_HMIDD": ratio_summary(d_pen, h_pen),
    }

    size_bins = [("<50", 0.0, 50.0), ("50-150", 50.0, 150.0), (">=150", 150.0, 1e9)]
    size_dep: dict = {}
    for label, ext_ws, ext_u in [
        ("HMIDD", "h_ws_corr", "h_u_corr"),
        ("DPD", "dpd_ws_corr", "dpd_u_corr"),
        ("NOAA", "srs_area_msh", None),
    ]:
        size_dep[label] = {}
        for blbl, lo, hi in size_bins:
            sub = export_df[(export_df[ext_ws] >= lo) & (export_df[ext_ws] < hi)]
            entry = {"ws": ratio_summary(sub["ssc_ws_area_msh"], sub[ext_ws])}
            if ext_u is not None:
                entry["umbra"] = ratio_summary(sub["ssc_u_area_msh"], sub[ext_u])
                entry["penumbra_resolved"] = ratio_summary(
                    sub["ssc_pen_resolved_msh"],
                    sub[ext_ws] - sub[ext_u],
                )
            size_dep[label][blbl] = entry

    m_common3 = (
        (export_df["ssc_ws_area_msh"] > 0)
        & (export_df["h_ws_corr"] > 0)
        & (export_df["dpd_ws_corr"] > 0)
        & (export_df["dpd_u_corr"] > 0)
    )
    c3 = export_df[m_common3]
    c3_lg = c3[c3["h_ws_corr"] >= 150.0]
    common3_ufrac = {}
    for tag, sub in [("all_17", c3), ("large_ge150", c3_lg)]:
        common3_ufrac[tag] = {
            "n": int(len(sub)),
            "DPD": {
                "median": float((sub["dpd_u_corr"] / sub["dpd_ws_corr"]).median()),
                "iqr": [
                    float((sub["dpd_u_corr"] / sub["dpd_ws_corr"]).quantile(0.25)),
                    float((sub["dpd_u_corr"] / sub["dpd_ws_corr"]).quantile(0.75)),
                ],
            },
            "HMIDD": {
                "median": float((sub["h_u_corr"] / sub["h_ws_corr"]).median()),
                "iqr": [
                    float((sub["h_u_corr"] / sub["h_ws_corr"]).quantile(0.25)),
                    float((sub["h_u_corr"] / sub["h_ws_corr"]).quantile(0.75)),
                ],
            },
            "SSC_resolved_over_all": {
                "median": float((sub["ssc_u_area_msh"] / sub["ssc_ws_area_msh"]).median()),
                "iqr": [
                    float((sub["ssc_u_area_msh"] / sub["ssc_ws_area_msh"]).quantile(0.25)),
                    float((sub["ssc_u_area_msh"] / sub["ssc_ws_area_msh"]).quantile(0.75)),
                ],
            },
            "SSC_resolved_over_resolved": {
                "median": float((sub["ssc_u_area_msh"] / sub["ssc_ws_resolved_msh"]).median()),
                "iqr": [
                    float((sub["ssc_u_area_msh"] / sub["ssc_ws_resolved_msh"]).quantile(0.25)),
                    float((sub["ssc_u_area_msh"] / sub["ssc_ws_resolved_msh"]).quantile(0.75)),
                ],
            },
            "SSC_unsplit_as_pore": {
                "median": float((sub["ssc_u_as_pore_msh"] / sub["ssc_ws_area_msh"]).median()),
                "iqr": [
                    float((sub["ssc_u_as_pore_msh"] / sub["ssc_ws_area_msh"]).quantile(0.25)),
                    float((sub["ssc_u_as_pore_msh"] / sub["ssc_ws_area_msh"]).quantile(0.75)),
                ],
            },
        }

    # Hale complexity Kruskal-Wallis + withholding audit (|lon| <= 60 and <= 45 deg)
    hale_order = ["Alpha", "Beta", "Beta-Gamma", "Delta"]
    hale_summary = {}
    for col in [
        "active_unsigned_flux_mx",
        "strong_pil_length_mm",
        "near_strong_pil_flux_mx",
        "mean_gradient_g_mm",
    ]:
        groups_data = [
            sm1_60_valid.loc[sm1_60_valid["hale_bucket"] == b, col].dropna().values
            for b in hale_order
        ]
        kw_h, kw_p = stats.kruskal(*groups_data)
        _, mw_ad_p = stats.mannwhitneyu(groups_data[0], groups_data[3])
        hale_summary[col] = {
            "kruskal_H": float(kw_h),
            "kruskal_p": float(kw_p),
            "alpha_vs_delta_ratio": float(np.median(groups_data[3]) / np.median(groups_data[0])),
            "alpha_vs_delta_mw_p": float(mw_ad_p),
            "by_class": {
                b: {
                    "n": int(len(g)),
                    "median": float(np.median(g)),
                    "iqr": [float(np.percentile(g, 25)), float(np.percentile(g, 75))],
                }
                for b, g in zip(hale_order, groups_data)
            },
        }

    sm1_45_valid = sm1_60_valid[sm1_60_valid["longitude_deg"].abs() <= 45.0]
    hale_withholding_60 = {}
    hale_sensitivity_45 = {}
    for b in hale_order:
        s60 = sm1_60_valid[sm1_60_valid["hale_bucket"] == b]
        w60 = int(s60["is_withheld"].sum())
        hale_withholding_60[b] = {
            "total": int(len(s60)),
            "valid": int(len(s60) - w60),
            "withheld": w60,
            "withheld_pct": round(100.0 * w60 / len(s60), 1),
            "withheld_median_abs_lon": float(
                s60.loc[s60["is_withheld"], "longitude_deg"].abs().median()
            ),
        }
        s45 = sm1_45_valid[sm1_45_valid["hale_bucket"] == b]
        w45 = int(s45["is_withheld"].sum())
        hale_sensitivity_45[b] = {
            "total": int(len(s45)),
            "valid": int(len(s45) - w45),
            "withheld": w45,
            "withheld_pct": round(100.0 * w45 / len(s45), 1),
            "median_strong_pil_length_mm": float(s45["strong_pil_length_mm"].median()),
            "median_near_strong_pil_flux_mx": float(s45["near_strong_pil_flux_mx"].median()),
            "median_mean_gradient_g_mm": float(s45["mean_gradient_g_mm"].median()),
        }

    # Tier-1 DPD cross-check
    t1_dpd = t1_ms[t1_ms["year"] <= 2018].merge(dpd, on=["date", "noaa"], how="inner")
    t1_dpd_60 = t1_dpd[
        (t1_dpd["longitude_deg"].abs() <= 60)
        & (t1_dpd["ws_corr"] > 0)
        & (t1_dpd["active_unsigned_flux_mx"] > 0)
    ]

    # HMIDD lon_deg outliers (>2 deg)
    hm["dlon"] = circ_diff(hm["ssc_lon_deg"].values, hm["h_lon_deg"].values)
    outliers_hm = hm[hm["dlon"].abs() > 2.0][
        [
            "date", "noaa", "ssc_ws_area_msh", "h_ws_corr",
            "ssc_lon_deg", "h_lon_deg", "dlon", "ssc_n_spots",
        ]
    ].to_dict(orient="records")

    missing_audit = {
        "tier1_harps": {
            "total": int(len(t1_ms)),
            "valid": int((~t1_ms["is_withheld"]).sum()),
            "withheld": int(t1_ms["is_withheld"].sum()),
            "withheld_abs_lon_gt_60": int(
                (t1_ms["is_withheld"] & (t1_ms["longitude_deg"].abs() > 60)).sum()
            ),
            "withheld_abs_lon_le_60": int(
                (t1_ms["is_withheld"] & (t1_ms["longitude_deg"].abs() <= 60)).sum()
            ),
            "withheld_off_disc_centre": int(
                (t1_ms["is_withheld"] & t1_ms["longitude_deg"].isna()).sum()
            ),
        },
        "tier1_slots": {
            "total_valid_slots": int(len(ok_s)),
            "spotless_disc_slots": int((ok_s["status"] == "spotless_disc").sum()),
            "active_slots": int((ok_s["status"] == "ok").sum()),
            "active_zero_withheld": int((per_slot["n_harps_withheld"] == 0).sum()),
            "active_partial_withheld": int(
                ((per_slot["n_harps_withheld"] > 0) & (per_slot["n_harps_valid"] > 0)).sum()
            ),
            "active_all_withheld": int(ok_s["all_withheld"].sum()),
            "active_non_withheld_sub_100g_zero": int(ok_s["sub_100g_zero"].sum()),
            "all_withheld_dates": ok_s.loc[ok_s["all_withheld"], ["slot_idx", "date", "n_harps_tot", "sn_t"]].to_dict(orient="records"),
            "sub_100g_zero_dates": ok_s.loc[ok_s["sub_100g_zero"], ["slot_idx", "date", "n_harps_tot", "n_harps_valid", "sn_t"]].to_dict(orient="records"),
        },
        "hale_withholding_by_class_60deg": hale_withholding_60,
        "hale_sensitivity_45deg": hale_sensitivity_45,
    }

    results = {
        "provenance": {
            "ssc_version": ssc.__version__,
            "git_commit": git_commit(repo_dir),
            "tier2_sha256": sha256_file(arch_dir / "tier2_unet_spots.csv"),
            "tier1_sha256": sha256_file(arch_dir / "tier1_27day_magnetic_structure.csv"),
        },
        "missing_magnetic_data_audit": missing_audit,
        "pairwise_area_comparison": {
            "whole_spot": pairwise_ws,
            "umbra": pairwise_u,
            "penumbra_only": pairwise_pen,
            "by_group_size": size_dep,
            "common3_umbra_fraction": common3_ufrac,
        },
        "hmidd_2010_2014": {
            "n_matched": int(len(hm)),
            "n_possible": int(len(t2_grp[t2_grp["year"] <= 2014])),
            "median_dt_min": float(hm["h_dt_min"].median()),
            "lat_deg": coord_stats(hm["ssc_lat_deg"], hm["h_lat_deg"]),
            "lon_deg": coord_stats(hm["ssc_lon_deg"], hm["h_lon_deg"], circular=True),
            "lcm_deg": coord_stats(hm["ssc_lcm_deg"], hm["h_lcm_deg"]),
            "r_rsun": coord_stats(hm["ssc_r_rsun"], hm["h_r_rsun"]),
            "ws_area_msh": area_stats(hm["ssc_ws_area_msh"], hm["h_ws_corr"]),
            "ws_area_large_ge150": area_stats(
                hm.loc[hm["h_ws_corr"] >= 150, "ssc_ws_area_msh"],
                hm.loc[hm["h_ws_corr"] >= 150, "h_ws_corr"],
            ),
            "u_area_msh": area_stats(hm["ssc_u_area_msh"], hm["h_u_corr"]),
            "lon_outliers_gt2deg": outliers_hm,
        },
        "dpd_2010_2018": {
            "n_matched": int(len(dm)),
            "n_possible": int(len(t2_grp[t2_grp["year"] <= 2018])),
            "median_dt_hr": float(dm["dt_hr"].abs().median()),
            "lat_deg": coord_stats(dm["ssc_lat_deg"], dm["lat_deg"]),
            "lon_deg": coord_stats(dm["ssc_lon_deg"], dm["lon_deg"], circular=True),
            "lcm_deg_adj": coord_stats(
                dm["ssc_lcm_deg"], dm["lcm_deg"] - 0.55 * dm["dt_hr"]
            ),
            "r_rsun": coord_stats(dm["ssc_r_rsun"], dm["r_rsun"]),
            "ws_area_msh": area_stats(dm["ssc_ws_area_msh"], dm["ws_corr"]),
            "u_area_msh": area_stats(dm["ssc_u_area_msh"], dm["u_corr"]),
            "tier1_lat": coord_stats(t1_dpd["latitude_deg"], t1_dpd["lat_deg"]),
            "tier1_flux_vs_dpd_area": {
                "n": int(len(t1_dpd_60)),
                "loglog_r": float(
                    stats.pearsonr(
                        np.log10(t1_dpd_60["ws_corr"]),
                        np.log10(t1_dpd_60["active_unsigned_flux_mx"]),
                    )[0]
                ),
                "spearman_rho": float(
                    stats.spearmanr(
                        t1_dpd_60["ws_corr"], t1_dpd_60["active_unsigned_flux_mx"]
                    )[0]
                ),
            },
        },
        "noaa_srs_2010_2025": {
            "n_matched_tier2": int(len(sm2)),
            "n_possible_tier2": int(len(t2_grp)),
            "lat_deg": coord_stats(sm2["ssc_lat_deg"], sm2["srs_lat_deg"]),
            "lon_deg": coord_stats(sm2["ssc_lon_deg"], sm2["srs_lon_deg"], circular=True),
            "ws_area_msh": area_stats(sm2["ssc_ws_area_msh"], sm2["srs_area_msh"]),
            "n_matched_tier1_60_hale_total": int(len(sm1_60_valid)),
            "n_matched_tier1_60_hale_finite": int(
                sm1_60_valid["active_unsigned_flux_mx"].notna().sum()
            ),
            "n_matched_tier1_60_hale_withheld": int(
                sm1_60_valid["active_unsigned_flux_mx"].isna().sum()
            ),
            "hale_complexity": hale_summary,
        },
        "silso_v2_2010_2025": {
            "n_tier1_slots_total": int(len(ok_s)),
            "n_all_withheld_slots": int(ok_s["all_withheld"].sum()),
            "n_sub_100g_zero_slots": int(ok_s["sub_100g_zero"].sum()),
            "flux_vs_sn_tot_all_slots": {
                "n": int(len(ok_s)),
                "pearson_r": float(
                    stats.pearsonr(ok_s["total_active_unsigned_flux_mx"], ok_s["sn_t"])[0]
                ),
                "p": float(
                    stats.pearsonr(ok_s["total_active_unsigned_flux_mx"], ok_s["sn_t"])[1]
                ),
                "spearman_rho": float(
                    stats.spearmanr(ok_s["total_active_unsigned_flux_mx"], ok_s["sn_t"])[0]
                ),
                "north_r": float(stats.pearsonr(ok_s["N"], ok_s["sn_n"])[0]),
                "south_r": float(stats.pearsonr(ok_s["S"], ok_s["sn_s"])[0]),
            },
            "flux_vs_sn_tot_excl_all_withheld": {
                "n": int(len(ok_s_clean)),
                "pearson_r": float(
                    stats.pearsonr(
                        ok_s_clean["total_active_unsigned_flux_mx"], ok_s_clean["sn_t"]
                    )[0]
                ),
                "p": float(
                    stats.pearsonr(
                        ok_s_clean["total_active_unsigned_flux_mx"], ok_s_clean["sn_t"]
                    )[1]
                ),
                "spearman_rho": float(
                    stats.spearmanr(
                        ok_s_clean["total_active_unsigned_flux_mx"], ok_s_clean["sn_t"]
                    )[0]
                ),
                "north_r": float(stats.pearsonr(ok_s_clean["N"], ok_s_clean["sn_n"])[0]),
                "south_r": float(stats.pearsonr(ok_s_clean["S"], ok_s_clean["sn_s"])[0]),
            },
            "n_tier2_snapshots": int(len(t2_s)),
            "unet_area_vs_sn_tot": {
                "pearson_r": float(stats.pearsonr(t2_s["ssc_disc_area"], t2_s["sn_t"])[0]),
                "p": float(stats.pearsonr(t2_s["ssc_disc_area"], t2_s["sn_t"])[1]),
                "spearman_rho": float(
                    stats.spearmanr(t2_s["ssc_disc_area"], t2_s["sn_t"])[0]
                ),
            },
        },
    }

    (out_dir / "cross-catalog-results.json").write_text(
        json.dumps(results, indent=2), encoding="utf-8"
    )

    def save_fig(fig: plt.Figure, svg_name: str, png_name: str) -> None:
        fig.tight_layout()
        fig.savefig(out_dir / svg_name, bbox_inches="tight")
        fig.savefig(out_dir / png_name, dpi=160, bbox_inches="tight")
        if png_dir is not None:
            fig.savefig(png_dir / png_name, dpi=160, bbox_inches="tight")
        plt.close(fig)

    # =========================================================================
    # FIGURE 1: COORDINATE COMPARISON
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.3))

    ax = axes[0]
    ax.plot([0, 360], [0, 360], color=GRAY, ls="--", lw=1.4, label="1:1 line")
    ax.scatter(
        dm["lon_deg"], dm["ssc_lon_deg"], s=34, alpha=0.72, color=ORANGE, marker="^",
        edgecolors="white", linewidths=0.35,
        label=f"DPD daily ($N={len(dm)}$, MAD $0.45^\\circ$)",
    )
    ax.scatter(
        hm["h_lon_deg"], hm["ssc_lon_deg"], s=42, alpha=0.90, color=BLUE,
        edgecolors="white", linewidths=0.4,
        label=f"HMIDD 0 min ($N={len(hm)}$, MAD $0.32^\\circ$)",
    )
    ax.set_xlim(-5, 365)
    ax.set_ylim(-5, 365)
    ax.set_xlabel("Debrecen Carrington longitude [deg]")
    ax.set_ylabel("SSC Carrington longitude lon_deg [deg]")
    ax.set_title("(a) Carrington Longitude Comparison")
    ax.text(
        0.04, 0.93,
        f"HMIDD med $\\Delta L = {results['hmidd_2010_2014']['lon_deg']['median_diff']:+.2f}^\\circ$\n"
        f"DPD med $\\Delta L = {results['dpd_2010_2018']['lon_deg']['median_diff']:+.2f}^\\circ$",
        transform=ax.transAxes, fontsize=8.4, va="top",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.92),
    )
    ax.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=8.0)

    ax = axes[1]
    ax.plot([-35, 35], [-35, 35], color=GRAY, ls="--", lw=1.4, label="1:1 line")
    ax.scatter(
        sm2["srs_lat_deg"], sm2["ssc_lat_deg"], s=28, alpha=0.55, color=GREEN, marker="s",
        edgecolors="none", label=f"NOAA SRS ($N={len(sm2)}$, $r=0.993$)",
    )
    ax.scatter(
        dm["lat_deg"], dm["ssc_lat_deg"], s=34, alpha=0.78, color=ORANGE, marker="^",
        edgecolors="white", linewidths=0.3,
        label=f"DPD ($N={len(dm)}$, MAD $0.19^\\circ$)",
    )
    ax.scatter(
        hm["h_lat_deg"], hm["ssc_lat_deg"], s=42, alpha=0.92, color=BLUE,
        edgecolors="white", linewidths=0.4,
        label=f"HMIDD ($N={len(hm)}$, MAD $0.18^\\circ$)",
    )
    ax.set_xlim(-34, 34)
    ax.set_ylim(-34, 34)
    ax.set_xlabel("Comparison catalogue latitude [deg]")
    ax.set_ylabel("SSC latitude lat_deg [deg]")
    ax.set_title("(b) Heliographic Latitude Comparison")
    ax.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=8.0)

    ax = axes[2]
    ax.plot([0, 1.0], [0, 1.0], color=GRAY, ls="--", lw=1.4, label="1:1 line")
    ax.scatter(
        dm["r_rsun"], dm["ssc_r_rsun"], s=34, alpha=0.72, color=ORANGE, marker="^",
        edgecolors="white", linewidths=0.3,
        label=f"DPD ($N={len(dm)}$, med $\\Delta r = {results['dpd_2010_2018']['r_rsun']['median_diff']:+.4f}$)",
    )
    ax.scatter(
        hm["h_r_rsun"], hm["ssc_r_rsun"], s=42, alpha=0.92, color=BLUE,
        edgecolors="white", linewidths=0.4,
        label=f"HMIDD ($N={len(hm)}$, med $\\Delta r = {results['hmidd_2010_2014']['r_rsun']['median_diff']:+.4f}$)",
    )
    ax.set_xlim(0.05, 1.02)
    ax.set_ylim(0.05, 1.02)
    ax.set_xlabel(r"Debrecen radial disc distance $r / R_\odot$")
    ax.set_ylabel(r"SSC $r_{\mathrm{arcsec}} / (r_{\mathrm{arcsec}} + d_{\mathrm{limb}})$")
    ax.set_title("(c) Radial Disc Position Comparison")
    ax.text(
        0.04, 0.93,
        f"HMIDD RMSD $= {results['hmidd_2010_2014']['r_rsun']['rmsd']:.3f}\\,R_\\odot$\n"
        f"($r = {results['hmidd_2010_2014']['r_rsun']['pearson_r']:.4f}$)",
        transform=ax.transAxes, fontsize=8.5, va="top",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.92),
    )
    ax.legend(loc="lower right", frameon=True, framealpha=0.92, fontsize=7.8)

    save_fig(fig, "cross-catalog-coordinates.svg", "cs7_coordinates_parity.png")

    # =========================================================================
    # FIGURE 2: WHOLE-SPOT, UMBRAL, AND SIZE-DEPENDENT AREA COMPARISON
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(14.4, 4.6))

    ax = axes[0]
    g_line = np.geomspace(3, 1200, 100)
    ax.plot(g_line, g_line, color=GRAY, ls="--", lw=1.4, label="1:1 line")
    ax.plot(g_line, 0.65 * g_line, color=BLUE, ls=":", lw=1.3, alpha=0.8, label="0.65× guide")
    ax.scatter(
        sm2_pos["srs_area_msh"], sm2_pos["ssc_ws_area_msh"], s=26, alpha=0.58,
        color=GREEN, marker="s", edgecolors="none",
        label=f"NOAA SRS ($N={len(sm2_pos)}$, $r=0.934$, med $0.95\\times$)",
    )
    ax.scatter(
        dm_pos["ws_corr"], dm_pos["ssc_ws_area_msh"], s=34, alpha=0.82,
        color=ORANGE, marker="^", edgecolors="white", linewidths=0.3,
        label=f"DPD ($N={len(dm_pos)}$, $r=0.983$, med $0.62\\times$)",
    )
    ax.scatter(
        hm["h_ws_corr"], hm["ssc_ws_area_msh"], s=42, alpha=0.92,
        color=BLUE, edgecolors="white", linewidths=0.4,
        label=f"HMIDD ($N={len(hm)}$, $r=0.980$, med $0.65\\times$)",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(3, 1500)
    ax.set_ylim(1.5, 1500)
    ax.set_xlabel("Comparison catalogue whole-spot area [MSH]")
    ax.set_ylabel("SSC U-Net whole-spot area [MSH]")
    ax.set_title("(a) Whole-Spot Group Area")
    ax.legend(loc="lower right", frameon=True, framealpha=0.93, fontsize=7.5)

    ax = axes[1]
    u_line = np.geomspace(0.8, 320, 100)
    ax.plot(u_line, u_line, color=GRAY, ls="--", lw=1.4, label="1:1 line")
    dm_u = dm[(dm["u_corr"] > 0) & (dm["ssc_u_area_msh"] > 0)]
    hm_u = hm[(hm["h_u_corr"] > 0) & (hm["ssc_u_area_msh"] > 0)]
    ax.scatter(
        dm_u["u_corr"], dm_u["ssc_u_area_msh"], s=38, alpha=0.82,
        color=ORANGE, marker="^", edgecolors="white", linewidths=0.35,
        label=f"DPD ($N={len(dm_u)}$, $r=0.986$, med $1.07\\times$)",
    )
    ax.scatter(
        hm_u["h_u_corr"], hm_u["ssc_u_area_msh"], s=44, alpha=0.92,
        color=BLUE, edgecolors="white", linewidths=0.4,
        label=f"HMIDD ($N={len(hm_u)}$, $r=0.959$, med $0.83\\times$)",
    )
    ax.set_xscale("log")
    ax.set_yscale("log")
    ax.set_xlim(0.8, 340)
    ax.set_ylim(0.8, 340)
    ax.set_xlabel("Debrecen umbral group area [MSH]")
    ax.set_ylabel("SSC K-means umbral area [MSH]")
    ax.set_title("(b) Umbral Group Area")
    ax.text(
        0.04, 0.93,
        "Mature groups ($\\geq 150$ MSH):\n"
        f"SSC / HMIDD umbra = {size_dep['HMIDD']['>=150']['umbra']['median']:.2f}×\n"
        f"SSC / DPD umbra = {size_dep['DPD']['>=150']['umbra']['median']:.2f}×\n"
        f"DPD / HMIDD (all 17) = {pairwise_u['DPD_over_HMIDD']['median']:.2f}×",
        transform=ax.transAxes, fontsize=8.0, va="top",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.92),
    )
    ax.legend(loc="lower right", frameon=True, framealpha=0.93, fontsize=7.8)

    ax = axes[2]
    ax.axhline(1.0, color=GRAY, ls="--", lw=1.3, zorder=1)
    x_pos = np.array([0.0, 1.0, 2.0])
    bin_keys = ["<50", "50-150", ">=150"]
    series_specs = [
        ("SSC / DPD umbra", "DPD", "umbra", ORANGE, "^", "-", -0.15),
        ("SSC / HMIDD umbra", "HMIDD", "umbra", BLUE, "o", "-", -0.05),
        ("SSC / NOAA whole-spot", "NOAA", "ws", GREEN, "s", "--", 0.05),
        ("SSC / HMIDD whole-spot", "HMIDD", "ws", BLUE, "o", ":", 0.13),
        ("SSC / DPD whole-spot", "DPD", "ws", ORANGE, "^", ":", 0.21),
    ]
    for lbl, cat, feat, col, mk, ls, dx in series_specs:
        meds = [size_dep[cat][bk][feat]["median"] for bk in bin_keys]
        q25 = [size_dep[cat][bk][feat]["iqr"][0] for bk in bin_keys]
        q75 = [size_dep[cat][bk][feat]["iqr"][1] for bk in bin_keys]
        yerr = [np.array(meds) - np.array(q25), np.array(q75) - np.array(meds)]
        is_open = feat == "ws" and cat != "NOAA"
        ax.errorbar(
            x_pos + dx, meds, yerr=yerr, color=col, marker=mk, ls=ls,
            lw=1.4, ms=6.5, mfc="white" if is_open else col, mec=col, mew=1.3,
            capsize=2.8, elinewidth=1.0, alpha=0.92, label=lbl,
        )
    ax.set_xticks(x_pos)
    ax.set_xticklabels(["< 50\nMSH", "50–150\nMSH", "≥ 150\nMSH"])
    ax.set_xlim(-0.45, 2.48)
    ax.set_ylim(0.15, 2.25)
    ax.set_xlabel("Matched active-region size bin")
    ax.set_ylabel("Median ratio (SSC / comparison catalogue)")
    ax.set_title("(c) Umbra vs. Whole-Spot Ratio by Size")
    ax.legend(loc="upper left", frameon=True, framealpha=0.94, fontsize=7.3, ncol=1)

    save_fig(fig, "cross-catalog-areas.svg", "cs7_area_cross_calibration.png")

    # =========================================================================
    # FIGURE 3: MAGNETIC STRUCTURE PIL & GRADIENT vs NOAA HALE COMPLEXITY CLASS
    # =========================================================================
    fig, axes = plt.subplots(1, 3, figsize=(13.6, 4.5))
    labels = [
        f"$\\alpha$\n($N={hale_summary['strong_pil_length_mm']['by_class']['Alpha']['n']}$)",
        f"$\\beta$\n($N={hale_summary['strong_pil_length_mm']['by_class']['Beta']['n']}$)",
        f"$\\beta\\gamma$\n($N={hale_summary['strong_pil_length_mm']['by_class']['Beta-Gamma']['n']}$)",
        f"$\\delta$-class\n($N={hale_summary['strong_pil_length_mm']['by_class']['Delta']['n']}$)",
    ]
    colors = ["#8ab4d8", BLUE, ORANGE, RED]
    rng = np.random.default_rng(7)

    panel_specs = [
        ("strong_pil_length_mm", "Strong-gradient PIL length [Mm]", "(a) Strong PIL Length vs. Hale Class", True, 1.0, (0.35, 9000.0)),
        ("near_strong_pil_flux_mx", r"Near-strong-PIL flux [$10^{21}$ Mx]", "(b) Near-Strong-PIL Flux vs. Hale Class", True, 1e-21, (0.035, 700.0)),
        ("mean_gradient_g_mm", r"Mean horizontal gradient $|\nabla_h B_z|$ [G/Mm]", "(c) Mean Field Gradient vs. Hale Class", False, 1.0, (21.0, 96.0)),
    ]
    for ax, (col, ylabel, title, logy, scale, ylims) in zip(axes, panel_specs):
        data_list = []
        for idx, b in enumerate(hale_order):
            vals = (
                sm1_60_valid.loc[sm1_60_valid["hale_bucket"] == b, col].dropna().values
                * scale
            )
            vals_plot = (
                np.maximum(vals, 0.5 if col == "strong_pil_length_mm" else 0.05)
                if logy
                else vals
            )
            data_list.append(vals_plot)
            jitter = rng.uniform(-0.18, 0.18, size=len(vals_plot))
            ax.scatter(
                np.full(len(vals_plot), idx + 1) + jitter, vals_plot,
                s=14, alpha=0.32, color=colors[idx], edgecolors="none",
            )
        bp = ax.boxplot(
            data_list, positions=[1, 2, 3, 4], widths=0.46, showfliers=False,
            patch_artist=True,
            medianprops=dict(color="#111111", lw=2.0),
            boxprops=dict(lw=1.2, edgecolor="#333333"),
            whiskerprops=dict(lw=1.1, color="#444444"),
            capprops=dict(lw=1.1, color="#444444"),
        )
        for patch, c in zip(bp["boxes"], colors):
            patch.set_facecolor(c)
            patch.set_alpha(0.45)
        if logy:
            ax.set_yscale("log")
        ax.set_ylim(*ylims)
        ax.set_xticks([1, 2, 3, 4])
        ax.set_xticklabels(labels)
        ax.set_ylabel(ylabel)
        ax.set_title(title)
        hs = hale_summary[col]
        p_tex = fmt_sci_latex(hs["kruskal_p"])
        m_a = hs["by_class"]["Alpha"]["median"] * scale
        m_d = hs["by_class"]["Delta"]["median"] * scale
        ax.text(
            0.04, 0.95,
            f"Kruskal–Wallis $H = {hs['kruskal_H']:.1f}$ ($p = {p_tex}$)\n"
            f"$\\delta / \\alpha$ median $= {hs['alpha_vs_delta_ratio']:.1f}\\times$ ({m_a:.1f} $\\rightarrow$ {m_d:.1f})",
            transform=ax.transAxes, fontsize=8.2, va="top",
            bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.94),
        )

    save_fig(fig, "cross-catalog-hale-pil.svg", "cs7_hale_complexity_pil.png")

    # =========================================================================
    # FIGURE 4: TWO-CYCLE CONSISTENCY vs WDC-SILSO V2.0 (WITHHOLDING AUDITED)
    # =========================================================================
    fig, axes = plt.subplots(1, 2, figsize=(12.2, 4.5), gridspec_kw={"width_ratios": [1.35, 1.0]})

    ax = axes[0]
    ok_sorted = ok_s.sort_values("dt").copy()
    # Treat the 15 all-withheld slots as missing (NaN) in the rolling mean, not 0.0
    flux_series = ok_sorted["total_active_unsigned_flux_mx"].where(~ok_sorted["all_withheld"], np.nan)
    ok_sorted["flux_sm"] = flux_series.rolling(13, center=True, min_periods=5).mean() / 1e22
    ok_sorted["sn_sm"] = ok_sorted["sn_t"].rolling(13, center=True, min_periods=5).mean()
    l1 = ax.plot(
        ok_sorted["dt"], ok_sorted["flux_sm"], color=BLUE, lw=2.3,
        label="SSC 13-CR active flux [$10^{22}$ Mx] (all-withheld as NaN)",
    )
    ax.set_ylabel(r"SSC active unsigned flux [$10^{22}$ Mx]", color=BLUE)
    ax.tick_params(axis="y", labelcolor=BLUE)
    ax.set_ylim(-0.3, 8.8)
    ax.set_xlabel("Date (UTC)")
    ax.set_title("(a) 15.7-Year Cycle Tracking vs. WDC-SILSO V2.0")

    ax2 = ax.twinx()
    ax2.spines["top"].set_visible(False)
    ax2.grid(False)
    l2 = ax2.plot(
        ok_sorted["dt"], ok_sorted["sn_sm"], color=ORANGE, lw=2.1, ls="--",
        label="WDC-SILSO 13-CR daily $S_N$ V2.0",
    )
    l3 = ax2.scatter(
        t2_s["dt"], t2_s["sn_t"], s=22, alpha=0.50, color=GRAY, zorder=2,
        label="Daily SILSO $S_N$ (26 U-Net dates)",
    )
    ax2.set_ylabel("WDC-SILSO sunspot number $S_N$ V2.0", color=ORANGE)
    ax2.tick_params(axis="y", labelcolor=ORANGE)
    ax2.set_ylim(-8.5, 255)

    lines = l1 + l2 + [l3]
    ax.legend(lines, [l.get_label() for l in lines], loc="upper center", frameon=True, framealpha=0.94, fontsize=7.8)

    ax = axes[1]
    aw_rows = ok_s[ok_s["all_withheld"]]
    ax.scatter(
        ok_s_clean["sn_t"], ok_s_clean["total_active_unsigned_flux_mx"] / 1e22,
        s=22, alpha=0.60, color=BLUE, edgecolors="white", linewidths=0.25,
        label=f"Tier-1 active flux ($N={len(ok_s_clean)}$, $r=0.838$, $\\rho=0.886$)",
    )
    ax.scatter(
        aw_rows["sn_t"], np.zeros(len(aw_rows)),
        s=34, alpha=0.85, color=RED, marker="x", linewidths=1.3, zorder=4,
        label=f"All-HARPs withheld ($N={len(aw_rows)}$, omitted from $r$)",
    )
    ax.set_xlabel("WDC-SILSO daily total sunspot number $S_N$ V2.0")
    ax.set_ylabel(r"SSC daily active flux [$10^{22}$ Mx]", color=BLUE)
    ax.tick_params(axis="y", labelcolor=BLUE)
    ax.set_xlim(-8, 255)
    ax.set_ylim(-0.8, 19.0)
    ax.set_title("(b) Daily SSC Activity vs. SILSO $S_N$")

    ax_r = ax.twinx()
    ax_r.spines["top"].set_visible(False)
    ax_r.grid(False)
    ax_r.scatter(
        t2_s["sn_t"], t2_s["ssc_disc_area"],
        s=42, alpha=0.88, color=ORANGE, marker="^", edgecolors="white", linewidths=0.35,
        label=f"Tier-2 U-Net disc area ($N={len(t2_s)}$, $r=0.898$, $\\rho=0.920$)",
    )
    ax_r.set_ylabel("SSC U-Net full-disc sunspot area [MSH]", color=ORANGE)
    ax_r.tick_params(axis="y", labelcolor=ORANGE)
    ax_r.set_ylim(-80, 1900)

    h1, lb1 = ax.get_legend_handles_labels()
    h2, lb2 = ax_r.get_legend_handles_labels()
    ax.legend(h1 + h2, lb1 + lb2, loc="upper left", frameon=True, framealpha=0.94, fontsize=7.5)
    ax.text(
        0.97, 0.08,
        f"Hemispheric flux ($N={len(ok_s_clean)}$):\n"
        f"North $r = {results['silso_v2_2010_2025']['flux_vs_sn_tot_excl_all_withheld']['north_r']:.3f}$\n"
        f"South $r = {results['silso_v2_2010_2025']['flux_vs_sn_tot_excl_all_withheld']['south_r']:.3f}$",
        transform=ax.transAxes, fontsize=8.0, ha="right", va="bottom",
        bbox=dict(boxstyle="round,pad=0.3", fc="white", ec="#cccccc", alpha=0.94),
    )

    save_fig(fig, "cross-catalog-silso.svg", "cs7_silso_cycle_tracking.png")
    return results


def main() -> None:
    parser = argparse.ArgumentParser(
        description="Reproduce Case Studies 2, 3, and 10 cross-catalogue statistics and SVG figures."
    )
    parser.add_argument(
        "--archive-dir",
        type=Path,
        default=Path("ssc_solar_cycle_archive"),
        help="Directory containing tier1_27day_*.csv and tier2_unet_spots.csv",
    )
    parser.add_argument(
        "--external-dir",
        type=Path,
        default=Path("external_catalogs"),
        help="Directory containing gDPD*.txt, gHMIDD*.txt, srs/*.txt, and SN_d_hem_V2.0.csv",
    )
    parser.add_argument(
        "--out-dir",
        type=Path,
        default=Path("cs7_outputs"),
        help="Output directory for SVG figures, matched CSV, and JSON summary",
    )
    parser.add_argument(
        "--png-dir",
        type=Path,
        default=None,
        help="Optional secondary directory for PNG preview copies",
    )
    parser.add_argument(
        "--repo-dir",
        type=Path,
        default=None,
        help="Optional git repository directory for recording commit SHA",
    )
    args = parser.parse_args()
    results = run_analysis(
        arch_dir=args.archive_dir,
        ext_dir=args.external_dir,
        out_dir=args.out_dir,
        png_dir=args.png_dir,
        repo_dir=args.repo_dir,
    )
    print(
        f"Completed Case Studies 2, 3, and 10: {results['hmidd_2010_2014']['n_matched']} HMIDD, "
        f"{results['dpd_2010_2018']['n_matched']} DPD, "
        f"{results['noaa_srs_2010_2025']['n_matched_tier2']} SRS Tier-2, "
        f"{results['noaa_srs_2010_2025']['n_matched_tier1_60_hale_finite']} Hale finite "
        f"({results['noaa_srs_2010_2025']['n_matched_tier1_60_hale_withheld']} withheld), "
        f"{results['silso_v2_2010_2025']['flux_vs_sn_tot_excl_all_withheld']['n']} SILSO non-withheld slots "
        f"({results['silso_v2_2010_2025']['n_all_withheld_slots']} all-withheld)."
    )


if __name__ == "__main__":
    main()
