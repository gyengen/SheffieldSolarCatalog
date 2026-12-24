#!/usr/bin/env python3
"""
Case Study 7: Sunspot Morphology — McIntosh Penumbral Symmetry,
Mount Wilson / Hale Magnetic Complexity, and Spherical Limb Orientation.

Standalone, reproducible analysis and figure-generation script operating
directly on the archived 53-slot 108-day SDO/HMI dataset (`ssc 0.4.0.dev1`,
Schema 2.5, May 2010 – December 2025):

- `morphology-spots-stride4.csv`: 1,202 whole spots across 53 scheduled
  108-day snapshots (`slot_idx % 4 == 0`: 47 active, 5 spotless discs,
  1 missing HARP on 2012-09-11).
- `morphology-matched-groups.csv`: 143 unique NOAA active-region dominant
  spots matched to independent daily NOAA/SWPC Solar Region Summaries (SRS).

Reproduces:
- All primary statistics and Mann-Whitney / OLS / Kruskal-Wallis tests.
- Statistical sensitivity checks: HC3 heteroscedasticity-robust SEs,
  quadratic-in-log10(area_msh) specification, 5,000-resample bootstrap
  95% confidence intervals, non-parametric rank-transformed OLS ANCOVA,
  area-and-mu-controlled Hale complexity regression, and East/West limb
  symmetry plus cos(2 * dphi_tan) axial alignment checks.
- Machine-readable summary (`morphology-results.json`).
- All three publication SVG figures (`morphology-mcintosh-symmetry.svg`,
  `morphology-area-and-hale.svg`, `morphology-limb-orientation.svg`).

Usage:
    python morphology-analysis.py
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path

import matplotlib
matplotlib.use("Agg")
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from scipy import stats

BLUE = "#1f77b4"
ORANGE = "#ff7f0e"
TEAL = "#2ca02c"
GREY = "#7f7f7f"


def angular_offset_from_tangent(orientation_deg: np.ndarray, theta_deg: np.ndarray) -> np.ndarray:
    """Unsigned acute angular offset in [0, 90] deg from exact limb tangent (theta_deg + 90) mod 180."""
    phi_tan = (theta_deg + 90.0) % 180.0
    diff = np.abs(((orientation_deg - phi_tan + 90.0) % 180.0) - 90.0)
    return diff


def ols_with_hc3(y: np.ndarray, X: np.ndarray) -> tuple[np.ndarray, np.ndarray, np.ndarray, np.ndarray, np.ndarray]:
    """Ordinary least squares returning (beta, se_ols, p_ols, se_hc3, p_hc3)."""
    n, k = X.shape
    XtX_inv = np.linalg.inv(X.T @ X)
    beta = XtX_inv @ (X.T @ y)
    resid = y - X @ beta
    df = max(n - k, 1)

    s2 = float(np.sum(resid ** 2) / df)
    se_ols = np.sqrt(np.diag(s2 * XtX_inv))
    t_ols = beta / se_ols
    p_ols = 2.0 * stats.t.sf(np.abs(t_ols), df=df)

    # MacKinnon-White HC3 heteroscedasticity-consistent covariance
    h = np.sum((X @ XtX_inv) * X, axis=1)
    w = (resid / np.clip(1.0 - h, 1e-6, None)) ** 2
    cov_hc3 = XtX_inv @ (X.T @ (w[:, None] * X)) @ XtX_inv
    se_hc3 = np.sqrt(np.diag(cov_hc3))
    t_hc3 = beta / se_hc3
    p_hc3 = 2.0 * stats.t.sf(np.abs(t_hc3), df=df)
    return beta, se_ols, p_ols, se_hc3, p_hc3


def ols_asym_effect(
    df: pd.DataFrame,
    metric: str,
    run_sensitivity: bool = False,
    n_boot: int = 5000,
    seed: int = 42,
) -> dict:
    """Evaluate symmetric vs. asymmetric gap raw and controlled for log10(area_msh) and mu."""
    sub = df[["is_asym", "area_msh", "mu", metric]].dropna().copy()
    sub = sub[sub["area_msh"] > 0]
    y = sub[metric].to_numpy(float)
    asym = sub["is_asym"].to_numpy(float)
    logA = np.log10(sub["area_msh"].to_numpy(float))
    logA_c = logA - float(np.mean(logA))
    mu = sub["mu"].to_numpy(float)

    n = len(sub)
    sym_vals = y[asym == 0]
    asym_vals = y[asym == 1]

    u_raw, p_raw = stats.mannwhitneyu(sym_vals, asym_vals, alternative="two-sided")
    auc_raw = float(u_raw / (len(sym_vals) * len(asym_vals)))

    X = np.column_stack([np.ones(n), asym, logA_c, mu])
    beta, se_ols, p_ols, se_hc3, p_hc3 = ols_with_hc3(y, X)

    # Non-parametric test on residuals after removing area and mu only
    X_nuis = np.column_stack([np.ones(n), logA_c, mu])
    b_nuis = np.linalg.lstsq(X_nuis, y, rcond=None)[0]
    y_res = y - X_nuis @ b_nuis
    u_res, p_res = stats.mannwhitneyu(y_res[asym == 0], y_res[asym == 1], alternative="two-sided")
    auc_res = float(u_res / (len(sym_vals) * len(asym_vals)))

    out = dict(
        n_total=int(n),
        n_sym=int(len(sym_vals)),
        n_asym=int(len(asym_vals)),
        sym_median=float(np.median(sym_vals)),
        sym_iqr=[float(np.percentile(sym_vals, 25)), float(np.percentile(sym_vals, 75))],
        asym_median=float(np.median(asym_vals)),
        asym_iqr=[float(np.percentile(asym_vals, 25)), float(np.percentile(asym_vals, 75))],
        mw_raw_u=float(u_raw),
        mw_raw_p=float(p_raw),
        auc_raw=auc_raw,
        ols_asym_coef=float(beta[1]),
        ols_asym_se=float(se_ols[1]),
        ols_asym_t=float(beta[1] / se_ols[1]),
        ols_asym_p=float(p_ols[1]),
        ols_asym_se_hc3=float(se_hc3[1]),
        ols_asym_p_hc3=float(p_hc3[1]),
        ols_logA_coef=float(beta[2]),
        ols_logA_se=float(se_ols[2]),
        ols_logA_se_hc3=float(se_hc3[2]),
        ols_logA_p_hc3=float(p_hc3[2]),
        ols_mu_coef=float(beta[3]),
        ols_mu_se=float(se_ols[3]),
        mw_resid_u=float(u_res),
        mw_resid_p=float(p_res),
        auc_resid=auc_res,
    )

    if run_sensitivity:
        X_quad = np.column_stack([np.ones(n), asym, logA_c, logA_c ** 2, mu])
        bq, _, _, se3q, p3q = ols_with_hc3(y, X_quad)

        y_rank = stats.rankdata(y) / n
        br, _, _, se3r, p3r = ols_with_hc3(y_rank, X)

        rng = np.random.default_rng(seed)
        idx = np.arange(n)
        boots = np.empty(n_boot, dtype=float)
        for i in range(n_boot):
            bi = rng.choice(idx, size=n, replace=True)
            boots[i] = np.linalg.lstsq(X[bi], y[bi], rcond=None)[0][1]
        ci_lo, ci_hi = np.percentile(boots, [2.5, 97.5])

        out["sensitivity"] = dict(
            quadratic_logA_asym_coef=float(bq[1]),
            quadratic_logA_asym_se_hc3=float(se3q[1]),
            quadratic_logA_asym_p_hc3=float(p3q[1]),
            rank_ols_asym_coef=float(br[1]),
            rank_ols_asym_p_hc3=float(p3r[1]),
            bootstrap_95ci=[float(ci_lo), float(ci_hi)],
            bootstrap_resamples=int(n_boot),
        )
    return out


def make_figures(matched: pd.DataFrame, spots: pd.DataFrame, results: dict, out_dir: Path) -> None:
    plt.rcParams.update(
        {
            "font.family": "sans-serif",
            "font.size": 10,
            "axes.titlesize": 11,
            "axes.labelsize": 10,
            "axes.spines.top": False,
            "axes.spines.right": False,
            "axes.grid": True,
            "grid.alpha": 0.25,
            "grid.linestyle": "--",
            "figure.facecolor": "white",
            "axes.facecolor": "white",
        }
    )

    # Figure 1: McIntosh penumbral classes across circularity, solidity, convexity
    m5 = matched[matched["mu"] >= 0.5].copy()
    order = ["x", "r", "s", "a", "h", "k"]
    labels = [
        f"x\nnone\nN={int((m5['p_class'] == 'x').sum())}",
        f"r\nrudim.\nN={int((m5['p_class'] == 'r').sum())}",
        f"s\nsm. sym\nN={int((m5['p_class'] == 's').sum())}",
        f"a\nsm. asym\nN={int((m5['p_class'] == 'a').sum())}",
        f"h\nlg. sym\nN={int((m5['p_class'] == 'h').sum())}",
        f"k\nlg. asym\nN={int((m5['p_class'] == 'k').sum())}",
    ]
    colors = [GREY, "#7b8a97", BLUE, ORANGE, "#155a8a", "#d95f02"]

    fig, axes = plt.subplots(1, 3, figsize=(14.0, 4.5), dpi=180)
    rng = np.random.default_rng(42)
    metrics_info = [
        ("circularity", "Circularity ($4\\pi N / P^2$)", (0.0, 1.18)),
        ("solidity", "Solidity ($A / A_{\\mathrm{hull}}$)", (0.42, 1.05)),
        ("convexity", "Convexity ($P_{\\mathrm{hull}} / P$)", (0.38, 1.05)),
    ]
    for ax, (col, ylabel, ylim) in zip(axes, metrics_info):
        data = [m5.loc[m5["p_class"] == p, col].dropna().to_numpy() for p in order]
        bp = ax.boxplot(
            data,
            positions=np.arange(len(order)),
            widths=0.50,
            patch_artist=True,
            showfliers=False,
            medianprops=dict(color="#111111", linewidth=2.0),
            whiskerprops=dict(color="#555555", linewidth=1.1),
            capprops=dict(color="#555555", linewidth=1.1),
        )
        for patch, c in zip(bp["boxes"], colors):
            patch.set_facecolor(c)
            patch.set_alpha(0.32)
            patch.set_edgecolor(c)
            patch.set_linewidth(1.3)
        for xi, (vals, c) in enumerate(zip(data, colors)):
            jitter = rng.uniform(-0.14, 0.14, size=len(vals))
            ax.scatter(xi + jitter, vals, s=22, color=c, alpha=0.72, edgecolors="white", linewidths=0.3, zorder=3)

        st = results["mcintosh_sym_vs_asym_mu05"][col]
        ax.set_xticks(np.arange(len(order)))
        ax.set_xticklabels(labels, fontsize=8.3)
        ax.set_ylabel(ylabel)
        ax.set_ylim(*ylim)
        p_val = st["ols_asym_p"]
        exp = int(np.floor(np.log10(p_val)))
        mant = p_val / (10 ** exp)
        p_txt = f"$p = {mant:.1f} \\times 10^{{{exp}}}$" if p_val < 1e-3 else f"$p = {p_val:.4f}$"
        ax.set_title(
            f"{ylabel.split(' (')[0]}\n"
            f"$\\Delta_{{\\mathrm{{asym}}}} = {st['ols_asym_coef']:+.3f} \\pm {st['ols_asym_se']:.3f}$ ({p_txt})",
            fontsize=9.8,
            pad=8,
        )
        ax.axvline(1.5, color="#cccccc", linestyle=":", linewidth=1.0)

    fig.suptitle(
        f"SSC dominant-spot shape versus NOAA/SWPC McIntosh penumbral class ($\\mu \\geq 0.5$, N = {len(m5)} groups; "
        f"blue = symmetric s/h, orange = asymmetric a/k)",
        fontsize=11,
        fontweight="bold",
        y=1.02,
    )
    fig.tight_layout()
    fig.savefig(out_dir / "morphology-mcintosh-symmetry.svg", bbox_inches="tight")
    plt.close(fig)

    # Figure 2: Area-controlled solidity separation + Hale complexity classes
    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.6), dpi=180)
    ax0, ax1 = axes

    mat = m5[m5["p_class"].isin(["s", "h", "a", "k"])].copy()
    sym = mat[mat["p_class"].isin(["s", "h"])]
    asym = mat[mat["p_class"].isin(["a", "k"])]

    ax0.scatter(
        sym["area_msh"], sym["solidity"], s=36, color=BLUE, alpha=0.78, edgecolors="white", linewidths=0.4,
        label=f"Symmetric (s, h; N = {len(sym)})",
    )
    ax0.scatter(
        asym["area_msh"], asym["solidity"], s=38, marker="^", color=ORANGE, alpha=0.82, edgecolors="white", linewidths=0.4,
        label=f"Asymmetric (a, k; N = {len(asym)})",
    )

    st_sol = results["mcintosh_sym_vs_asym_mu05"]["solidity"]
    x_grid = np.logspace(np.log10(max(5.0, mat["area_msh"].min())), np.log10(mat["area_msh"].max()), 100)
    X = np.column_stack([np.ones(len(mat)), mat["is_asym"], np.log10(mat["area_msh"]), mat["mu"]])
    beta_s, *_ = np.linalg.lstsq(X, mat["solidity"].to_numpy(float), rcond=None)
    mu_med = float(mat["mu"].median())
    y_sym_line = beta_s[0] + beta_s[2] * np.log10(x_grid) + beta_s[3] * mu_med
    y_asym_line = y_sym_line + beta_s[1]
    ax0.plot(x_grid, y_sym_line, color=BLUE, linewidth=2.2, label="Area-adjusted trend (symmetric)")
    ax0.plot(x_grid, y_asym_line, color=ORANGE, linewidth=2.2, linestyle="--", label="Area-adjusted trend (asymmetric)")
    ax0.axvline(250.0, color=GREY, linestyle=":", linewidth=1.1, label="McIntosh 2.5° large-spot scale (~250 MSH)")
    ax0.set_xscale("log")
    ax0.set_xlabel("Dominant whole-spot area [MSH]")
    ax0.set_ylabel("Solidity ($A / A_{\\mathrm{hull}}$)")
    ax0.set_ylim(0.45, 1.03)
    p_sv = st_sol["ols_asym_p"]
    exp_s = int(np.floor(np.log10(p_sv)))
    mant_s = p_sv / (10 ** exp_s)
    ax0.set_title(
        f"(a) Solidity vs. spot area at fixed $\\mu$\n"
        f"$\\Delta_{{\\mathrm{{asym}}}} = {st_sol['ols_asym_coef']:+.3f}$ ($p = {mant_s:.1f} \\times 10^{{{exp_s}}}$)",
        fontsize=10,
    )
    ax0.legend(fontsize=8.2, loc="lower left", frameon=True, framealpha=0.9)

    hale_order = ["Alpha", "Beta", "Beta-Gamma", "Delta"]
    x_pos = np.arange(len(hale_order))
    offsets = [-0.22, 0.0, 0.22]
    m_specs = [
        ("circularity", "Circularity", BLUE, "o"),
        ("solidity", "Solidity", ORANGE, "s"),
        ("convexity", "Convexity", TEAL, "^"),
    ]
    for dx, (col, lbl, c, mk) in zip(offsets, m_specs):
        meds, lo_err, hi_err = [], [], []
        for hg in hale_order:
            vals = m5.loc[m5["hale_grp"] == hg, col].dropna().to_numpy()
            med = np.median(vals) if len(vals) else np.nan
            q25, q75 = (np.percentile(vals, [25, 75]) if len(vals) else (np.nan, np.nan))
            meds.append(med)
            lo_err.append(med - q25)
            hi_err.append(q75 - med)
        ax1.errorbar(
            x_pos + dx, meds, yerr=[lo_err, hi_err], fmt=mk + "-", color=c,
            linewidth=1.8, markersize=7, capsize=4, label=lbl,
        )
    h_counts = [int((m5["hale_grp"] == hg).sum()) for hg in hale_order]
    ax1.set_xticks(x_pos)
    ax1.set_xticklabels([f"{hg}\n(N={n})" for hg, n in zip(hale_order, h_counts)])
    ax1.set_ylabel("Shape metric (median & IQR)")
    ax1.set_ylim(0.08, 1.05)
    kw_c = results["hale_ordering_mu05"]["circularity"]
    kw_s = results["hale_ordering_mu05"]["solidity"]
    ec, mc = int(np.floor(np.log10(kw_c["p"]))), kw_c["p"] / (10 ** int(np.floor(np.log10(kw_c["p"]))))
    es, ms = int(np.floor(np.log10(kw_s["p"]))), kw_s["p"] / (10 ** int(np.floor(np.log10(kw_s["p"]))))
    ax1.set_title(
        f"(b) Ordering across NOAA Hale classes ($\\mu \\geq 0.5$, N = {len(m5)})\n"
        f"Kruskal–Wallis: circ $H={kw_c['H']:.1f}$ ($p={mc:.1f}\\times 10^{{{ec}}}$), sol $H={kw_s['H']:.1f}$ ($p={ms:.1f}\\times 10^{{{es}}}$)",
        fontsize=9.6,
    )
    ax1.legend(fontsize=8.8, loc="lower left", frameon=True, framealpha=0.9)

    fig.tight_layout()
    fig.savefig(out_dir / "morphology-area-and-hale.svg", bbox_inches="tight")
    plt.close(fig)

    # Figure 3: orientation_deg spherical limb-tangent alignment
    sp = spots[(spots["area_msh"] >= 5.0) & spots["orientation_deg"].notna() & spots["theta_deg"].notna()].copy()
    sp["dphi_tan"] = angular_offset_from_tangent(sp["orientation_deg"].to_numpy(), sp["theta_deg"].to_numpy())
    sp["dphi_flip"] = angular_offset_from_tangent(
        (180.0 - sp["orientation_deg"].to_numpy()) % 180.0, sp["theta_deg"].to_numpy()
    )

    fig, axes = plt.subplots(1, 2, figsize=(12.4, 4.5), dpi=180)
    ax0, ax1 = axes

    ax0.scatter(
        sp["mu"], sp["dphi_tan"], s=18, color=BLUE, alpha=0.45, edgecolors="none",
        label=f"Whole spots $\\geq 5$ MSH (N = {len(sp)})",
    )
    bins = np.array([0.0, 0.35, 0.50, 0.65, 0.80, 0.90, 1.01])
    bx, bmed, bq25, bq75 = [], [], [], []
    for lo, hi in zip(bins[:-1], bins[1:]):
        sub = sp[(sp["mu"] >= lo) & (sp["mu"] < hi)]
        if len(sub) >= 5:
            bx.append(sub["mu"].median())
            bmed.append(sub["dphi_tan"].median())
            bq25.append(sub["dphi_tan"].quantile(0.25))
            bq75.append(sub["dphi_tan"].quantile(0.75))
    ax0.errorbar(
        bx, bmed, yerr=[np.array(bmed) - np.array(bq25), np.array(bq75) - np.array(bmed)],
        fmt="o-", color=ORANGE, linewidth=2.2, markersize=7, capsize=4, zorder=4, label="Binned median & IQR",
    )
    ax0.axhline(45.0, color=GREY, linestyle="--", linewidth=1.3, label="Isotropic uniform expectation (45°)")
    ori = results["orientation_limb_alignment"]["ge5_msh"]
    eo = int(np.floor(np.log10(ori["spearman_p"])))
    mo = ori["spearman_p"] / (10 ** eo)
    ax0.set_xlabel("Viewing-angle cosine $\\mu = \\cos\\theta$")
    ax0.set_ylabel("Offset from limb tangent $\\Delta\\phi_{\\mathrm{tan}}$ [deg]")
    ax0.set_xlim(0.15, 1.02)
    ax0.set_ylim(-2, 92)
    ax0.set_title(
        f"(a) Major-axis limb-tangent collapse\n"
        f"Spearman $\\rho = {ori['spearman_rho']:+.3f}$ ($p = {mo:.1f} \\times 10^{{{eo}}}$, N = {ori['n']})"
    )
    ax0.legend(fontsize=8.5, loc="upper left", frameon=True, framealpha=0.9)

    limb = sp[sp["mu"] < 0.5]
    ctr = sp[sp["mu"] >= 0.85]
    h_bins = np.linspace(0, 90, 10)
    ax1.hist(
        limb["dphi_tan"], bins=h_bins, density=True, color=ORANGE, alpha=0.55, edgecolor="#b35300",
        label=f"Near limb ($\\mu < 0.5$, N={len(limb)}; med={limb['dphi_tan'].median():.1f}°)",
    )
    ax1.hist(
        ctr["dphi_tan"], bins=h_bins, density=True, color=BLUE, alpha=0.35, edgecolor=BLUE, linewidth=1.3,
        label=f"Disc centre ($\\mu \\geq 0.85$, N={len(ctr)}; med={ctr['dphi_tan'].median():.1f}°)",
    )
    ax1.hist(
        limb["dphi_flip"], bins=h_bins, density=True, histtype="step", color="#222222", linestyle=":", linewidth=1.8,
        label=f"Sign-flip control at limb (med={limb['dphi_flip'].median():.1f}°)",
    )
    ax1.axhline(1.0 / 90.0, color=GREY, linestyle="--", linewidth=1.2, label="Uniform density (1/90°)")
    ax1.set_xlabel("Offset from limb tangent $\\Delta\\phi_{\\mathrm{tan}}$ [deg]")
    ax1.set_ylabel("Probability density [deg$^{-1}$]")
    ax1.set_xlim(0, 90)
    ax1.set_title("(b) Near-limb alignment vs. disc-centre isotropy & sign control")
    ax1.legend(fontsize=8.2, loc="upper right", frameon=True, framealpha=0.9)

    fig.tight_layout()
    fig.savefig(out_dir / "morphology-limb-orientation.svg", bbox_inches="tight")
    plt.close(fig)


def run_analysis(data_dir: Path, out_dir: Path, write_figures: bool = True) -> dict:
    spots = pd.read_csv(data_dir / "morphology-spots-stride4.csv")
    matched = pd.read_csv(data_dir / "morphology-matched-groups.csv")
    matched["is_asym"] = matched["p_class"].isin(["a", "k"]).astype(float)

    results: dict = {
        "provenance": {
            "ssc_version": "0.4.0.dev1",
            "schema_version": "2.5",
            "git_commit": "87f7763",
            "cadence": "108-day uniform stride (slot_idx % 4 == 0, May 2010 - Dec 2025)",
            "total_scheduled_slots": 53,
            "slot_status_counts": {"ok": 47, "spotless_disc": 5, "missing_harp": 1},
            "total_whole_spots": int(len(spots)),
            "total_unique_groups_detected": int(spots.groupby(["slot_date", "noaa"]).ngroups),
            "matched_srs_groups_all_mu": int(len(matched)),
            "matched_srs_unique_noaa": int(matched["noaa"].nunique()),
            "matched_srs_groups_mu05": int((matched["mu"] >= 0.5).sum()),
            "matched_srs_groups_mu07": int((matched["mu"] >= 0.7).sum()),
            "circularity_gt_1_all_spots": int((spots["circularity"] > 1.0).sum()),
            "orientation_nan_all_spots": int(spots["orientation_deg"].isna().sum()),
        },
        "mcintosh_by_p_all_mu": {},
        "mcintosh_by_p_mu05": {},
        "mcintosh_sym_vs_asym_all_mu": {},
        "mcintosh_sym_vs_asym_mu05": {},
        "mcintosh_sym_vs_asym_mu07": {},
        "mcintosh_small_s_vs_a_mu05": {},
        "mcintosh_large_h_vs_k_all_mu": {},
        "mcintosh_size_threshold_check": {},
        "hale_ordering_mu05": {},
        "hale_ordering_all_mu": {},
        "hale_area_mu_controlled_mu05": {},
        "orientation_limb_alignment": {},
        "orientation_limb_east_west_ge5_msh": {},
    }

    for tag, frame in [("mcintosh_by_p_all_mu", matched), ("mcintosh_by_p_mu05", matched[matched["mu"] >= 0.5])]:
        for p in ["x", "r", "s", "a", "h", "k"]:
            sub = frame[frame["p_class"] == p]
            if len(sub):
                results[tag][p] = {
                    "n": int(len(sub)),
                    "area_msh_median": float(sub["area_msh"].median()),
                    "diameter_deg_median": float((sub["diameter_km"] / 12142.3).median()),
                    "mu_median": float(sub["mu"].median()),
                    "circularity_median": float(sub["circularity"].median()),
                    "circularity_iqr": [float(sub["circularity"].quantile(0.25)), float(sub["circularity"].quantile(0.75))],
                    "solidity_median": float(sub["solidity"].median()),
                    "solidity_iqr": [float(sub["solidity"].quantile(0.25)), float(sub["solidity"].quantile(0.75))],
                    "convexity_median": float(sub["convexity"].median()),
                    "convexity_iqr": [float(sub["convexity"].quantile(0.25)), float(sub["convexity"].quantile(0.75))],
                    "umbra_count_median": float(sub["umbra_count"].median()),
                }

    for tag, frame, do_sens in [
        ("mcintosh_sym_vs_asym_all_mu", matched[matched["p_class"].isin(["s", "h", "a", "k"])], False),
        ("mcintosh_sym_vs_asym_mu05", matched[(matched["mu"] >= 0.5) & (matched["p_class"].isin(["s", "h", "a", "k"]))], True),
        ("mcintosh_sym_vs_asym_mu07", matched[(matched["mu"] >= 0.7) & (matched["p_class"].isin(["s", "h", "a", "k"]))], False),
        ("mcintosh_small_s_vs_a_mu05", matched[(matched["mu"] >= 0.5) & (matched["p_class"].isin(["s", "a"]))], False),
        ("mcintosh_large_h_vs_k_all_mu", matched[matched["p_class"].isin(["h", "k"])], False),
    ]:
        for col in ["circularity", "solidity", "convexity", "area_msh", "umbra_count"]:
            if col in ("circularity", "solidity", "convexity"):
                results[tag][col] = ols_asym_effect(frame, col, run_sensitivity=do_sens)
            else:
                s0 = frame.loc[frame["is_asym"] == 0, col].dropna()
                s1 = frame.loc[frame["is_asym"] == 1, col].dropna()
                _, pv = stats.mannwhitneyu(s0, s1, alternative="two-sided")
                results[tag][col] = dict(
                    n_sym=int(len(s0)), n_asym=int(len(s1)),
                    sym_median=float(s0.median()), asym_median=float(s1.median()),
                    mw_p=float(pv),
                )

    m5 = matched[matched["mu"] >= 0.5].copy()
    sm_mat = m5[m5["p_class"].isin(["s", "a"])]
    lg_mat = m5[m5["p_class"].isin(["h", "k"])]
    _, p_sz = stats.mannwhitneyu(sm_mat["area_msh"], lg_mat["area_msh"], alternative="two-sided")
    results["mcintosh_size_threshold_check"] = dict(
        n_small_sa=int(len(sm_mat)),
        n_large_hk=int(len(lg_mat)),
        small_area_median_msh=float(sm_mat["area_msh"].median()),
        large_area_median_msh=float(lg_mat["area_msh"].median()),
        small_diam_deg_median=float((sm_mat["diameter_km"] / 12142.3).median()),
        large_diam_deg_median=float((lg_mat["diameter_km"] / 12142.3).median()),
        mw_p=float(p_sz),
    )

    for tag, frame in [("hale_ordering_mu05", m5), ("hale_ordering_all_mu", matched)]:
        for col in ["circularity", "solidity", "convexity", "area_msh"]:
            groups_data = {}
            arrays = []
            for hg in ["Alpha", "Beta", "Beta-Gamma", "Delta"]:
                vals = frame.loc[frame["hale_grp"] == hg, col].dropna().to_numpy()
                groups_data[hg] = dict(
                    n=int(len(vals)),
                    median=float(np.median(vals)),
                    iqr=[float(np.percentile(vals, 25)), float(np.percentile(vals, 75))],
                )
                arrays.append(vals)
            h_stat, p_kw = stats.kruskal(*arrays)
            simp = frame.loc[frame["hale_grp"].isin(["Alpha", "Beta"]), col].dropna()
            comp = frame.loc[frame["hale_grp"].isin(["Beta-Gamma", "Delta"]), col].dropna()
            _, p_sc = stats.mannwhitneyu(simp, comp, alternative="two-sided")
            results[tag][col] = dict(
                groups=groups_data, H=float(h_stat), p=float(p_kw),
                simple_median=float(simp.median()), complex_median=float(comp.median()),
                simple_vs_complex_p=float(p_sc),
            )

    # Sensitivity: Hale complexity controlled for log10(area_msh) and mu
    m5_h = m5.copy()
    m5_h["is_complex"] = m5_h["hale_grp"].isin(["Beta-Gamma", "Delta"]).astype(float)
    logA_h = np.log10(m5_h["area_msh"].to_numpy(float))
    logA_h_c = logA_h - float(np.mean(logA_h))
    Xh = np.column_stack([np.ones(len(m5_h)), m5_h["is_complex"].to_numpy(float), logA_h_c, m5_h["mu"].to_numpy(float)])
    for col in ["circularity", "solidity", "convexity"]:
        bh, se_h, p_h, se3_h, p3_h = ols_with_hc3(m5_h[col].to_numpy(float), Xh)
        results["hale_area_mu_controlled_mu05"][col] = dict(
            n=int(len(m5_h)),
            n_simple=int((m5_h["is_complex"] == 0).sum()),
            n_complex=int((m5_h["is_complex"] == 1).sum()),
            ols_complex_coef=float(bh[1]),
            ols_complex_se=float(se_h[1]),
            ols_complex_p=float(p_h[1]),
            ols_complex_se_hc3=float(se3_h[1]),
            ols_complex_p_hc3=float(p3_h[1]),
            ols_logA_coef=float(bh[2]),
            ols_logA_p_hc3=float(p3_h[2]),
        )

    # orientation_deg spherical limb-tangent alignment
    for tag, min_area, min_ecc in [
        ("ge5_msh", 5.0, 0.0),
        ("ge20_msh", 20.0, 0.0),
        ("ge5_msh_ecc03", 5.0, 0.3),
        ("all_spots", 0.0, 0.0),
    ]:
        sp = spots[
            (spots["area_msh"] >= min_area)
            & (spots["eccentricity"] >= min_ecc)
            & spots["orientation_deg"].notna()
            & spots["theta_deg"].notna()
        ].copy()
        sp["dphi_tan"] = angular_offset_from_tangent(sp["orientation_deg"].to_numpy(), sp["theta_deg"].to_numpy())
        sp["dphi_flip"] = angular_offset_from_tangent(
            (180.0 - sp["orientation_deg"].to_numpy()) % 180.0, sp["theta_deg"].to_numpy()
        )
        sp["cos2"] = np.cos(2.0 * np.deg2rad(sp["dphi_tan"]))
        rho, p = stats.spearmanr(sp["mu"], sp["dphi_tan"])
        rho_f, p_f = stats.spearmanr(sp["mu"], sp["dphi_flip"])
        bins_out = {}
        for bname, lo, hi in [
            ("near_limb_mu_lt_05", 0.0, 0.5),
            ("mid_outer_05_07", 0.5, 0.7),
            ("mid_inner_07_085", 0.7, 0.85),
            ("disc_centre_ge_085", 0.85, 1.01),
        ]:
            sub = sp[(sp["mu"] >= lo) & (sp["mu"] < hi)]
            _, ks_p = stats.kstest(sub["dphi_tan"] / 90.0, "uniform") if len(sub) >= 5 else (np.nan, np.nan)
            bins_out[bname] = dict(
                n=int(len(sub)),
                median_deg=float(sub["dphi_tan"].median()),
                iqr_deg=[float(sub["dphi_tan"].quantile(0.25)), float(sub["dphi_tan"].quantile(0.75))],
                frac_within_20deg=float((sub["dphi_tan"] < 20.0).mean()),
                mean_cos2=float(sub["cos2"].mean()),
                flip_control_median_deg=float(sub["dphi_flip"].median()),
                ks_uniform_p=float(ks_p),
            )
        results["orientation_limb_alignment"][tag] = dict(
            n=int(len(sp)),
            spearman_rho=float(rho),
            spearman_p=float(p),
            flip_control_rho=float(rho_f),
            flip_control_p=float(p_f),
            bins=bins_out,
        )

    # East vs. West limb symmetry and elongated disc-centre control (spots >= 5 MSH)
    sp5 = spots[(spots["area_msh"] >= 5.0) & spots["orientation_deg"].notna() & spots["theta_deg"].notna()].copy()
    sp5["dphi_tan"] = angular_offset_from_tangent(sp5["orientation_deg"].to_numpy(), sp5["theta_deg"].to_numpy())
    sp5["cos2"] = np.cos(2.0 * np.deg2rad(sp5["dphi_tan"]))
    for label, mask in [
        ("east_limb_mu_lt_05", (sp5["mu"] < 0.5) & (sp5["lcm_deg"] < 0)),
        ("west_limb_mu_lt_05", (sp5["mu"] < 0.5) & (sp5["lcm_deg"] > 0)),
        ("disc_centre_ecc_ge_05", (sp5["mu"] >= 0.85) & (sp5["eccentricity"] >= 0.5)),
    ]:
        sub = sp5[mask]
        results["orientation_limb_east_west_ge5_msh"][label] = dict(
            n=int(len(sub)),
            median_deg=float(sub["dphi_tan"].median()),
            frac_within_20deg=float((sub["dphi_tan"] < 20.0).mean()),
            mean_cos2=float(sub["cos2"].mean()),
        )

    out_dir.mkdir(parents=True, exist_ok=True)
    (out_dir / "morphology-results.json").write_text(json.dumps(results, indent=2), encoding="utf-8")
    if write_figures:
        make_figures(matched, spots, results, out_dir)
    return results


def main() -> None:
    here = Path(__file__).resolve().parent
    parser = argparse.ArgumentParser(description="Reproduce Case Study 7 morphology statistics and figures.")
    parser.add_argument("--data-dir", type=Path, default=here, help="Directory with archived morphology CSVs.")
    parser.add_argument("--out-dir", type=Path, default=here, help="Output directory for JSON and SVG figures.")
    parser.add_argument("--no-figures", action="store_true", help="Skip regenerating SVG figures.")
    args = parser.parse_args()

    res = run_analysis(args.data_dir, args.out_dir, write_figures=not args.no_figures)
    print(f"Wrote {args.out_dir / 'morphology-results.json'} (N_spots={res['provenance']['total_whole_spots']}, N_matched={res['provenance']['matched_srs_groups_all_mu']})")


if __name__ == "__main__":
    main()
