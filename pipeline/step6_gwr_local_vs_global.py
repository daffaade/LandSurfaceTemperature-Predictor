"""Step 6: Analisis Koefisien Lokal vs. Global (GWR Full Data, Monte Carlo, & Kolinearitas Lokal)."""

from pathlib import Path
import sys
import time

import geopandas as gpd
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
from mgwr.gwr import GWR
from mgwr.sel_bw import Sel_BW

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def main() -> gpd.GeoDataFrame:
    """Fit full-data GWR, map local coefficients, run Monte Carlo test, and inspect local collinearity."""
    config.ensure_output_dirs()
    config.setup_plotting()
    np.random.seed(config.RANDOM_STATE)

    clean_path = config.DATA_OUT_DIR / "jakarta_clean.csv"
    gdf = config.load_gdf_from_csv(clean_path)

    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    X_feat = gdf[["tree_pct", "built_pct"]].to_numpy()
    y_vec = gdf["LST_day_summer"].to_numpy()

    selector_full = Sel_BW(
        coords,
        y_vec.reshape(-1, 1),
        X_feat,
        kernel="bisquare",
        fixed=False,
        constant=True,
        n_jobs=1,
    )
    bw_full = selector_full.search(criterion="AICc")
    gwr_full_res = GWR(
        coords,
        y_vec.reshape(-1, 1),
        X_feat,
        bw=bw_full,
        kernel="bisquare",
        fixed=False,
        constant=True,
        n_jobs=1,
    ).fit()

    gdf["beta_intercept"] = gwr_full_res.params[:, 0]
    gdf["beta_tree"] = gwr_full_res.params[:, 1]
    gdf["beta_built"] = gwr_full_res.params[:, 2]
    gdf["local_r2"] = gwr_full_res.localR2.ravel()

    print(f"Bandwidth optimal (full data): {bw_full:.0f} tetangga terdekat")
    print(
        f"R2: {gwr_full_res.R2:.4f} | Adj R2: {gwr_full_res.adj_R2:.4f} | AICc: {gwr_full_res.aicc:.2f}"
    )

    coef_summary = gdf[["beta_intercept", "beta_tree", "beta_built", "local_r2"]].describe().T
    config.print_table("Ringkasan Koefisien Lokal & Local R2 (GWR Full Data)", coef_summary, decimals=4)
    coef_summary.to_csv(config.TABLES_DIR / "step6_gwr_coef_summary.csv")

    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), constrained_layout=True)
    coef_specs = [
        ("beta_tree", "Koefisien Lokal Beta1: Tutupan Pohon", "RdBu_r", True),
        ("beta_built", "Koefisien Lokal Beta2: Area Terbangun", "RdBu_r", True),
        ("local_r2", "Local R2 GWR", "viridis", False),
    ]
    for ax, (col, title, cmap, center_zero) in zip(axes, coef_specs):
        kwargs = {}
        if center_zero:
            vmax = float(np.nanpercentile(np.abs(gdf[col]), 98))
            kwargs = {"vmin": -vmax, "vmax": vmax}
        gdf.plot(
            column=col,
            cmap=cmap,
            markersize=14,
            legend=True,
            ax=ax,
            legend_kwds={"shrink": 0.75},
            **kwargs,
        )
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("UTM Easting (m)")
        ax.set_ylabel("UTM Northing (m)")
        ax.set_aspect("equal")

    coef_fig_path = config.FIGURES_DIR / "step6_gwr_coefficients.png"
    plt.savefig(coef_fig_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {coef_fig_path}")

    t0 = time.time()
    mc_pvals = gwr_full_res.spatial_variability(
        selector_full, n_iters=99, seed=config.RANDOM_STATE
    )
    mc_elapsed = time.time() - t0

    _, vifs_mat, local_cn, _ = gwr_full_res.local_collinearity()
    gdf["local_vif_tree"] = vifs_mat[:, 0]
    gdf["local_vif_built"] = vifs_mat[:, 1]
    gdf["local_cn"] = local_cn.ravel()

    mc_table = pd.DataFrame({
        "Parameter": ["Intercept", "tree_pct (X1)", "built_pct (X2)"],
        "Mean Coef": gwr_full_res.params.mean(axis=0),
        "Std Coef": gwr_full_res.params.std(axis=0),
        "Monte Carlo p-value": mc_pvals,
        "Variasi Spasial (alpha=0.05)": [p < 0.05 for p in mc_pvals],
    })
    print(f"\nWaktu uji Monte Carlo (99 iterasi): {mc_elapsed:.1f} detik")
    config.print_table("Uji Variasi Spasial Monte Carlo", mc_table, decimals=4)
    mc_table.to_csv(config.TABLES_DIR / "step6_monte_carlo.csv", index=False)

    col_diag = pd.DataFrame({
        "Metrik": ["Local VIF (X1)", "Local VIF (X2)", "Local Condition Number"],
        "Min": [
            gdf["local_vif_tree"].min(),
            gdf["local_vif_built"].min(),
            gdf["local_cn"].min(),
        ],
        "Median": [
            gdf["local_vif_tree"].median(),
            gdf["local_vif_built"].median(),
            gdf["local_cn"].median(),
        ],
        "P95": [
            gdf["local_vif_tree"].quantile(0.95),
            gdf["local_vif_built"].quantile(0.95),
            gdf["local_cn"].quantile(0.95),
        ],
        "Max": [
            gdf["local_vif_tree"].max(),
            gdf["local_vif_built"].max(),
            gdf["local_cn"].max(),
        ],
        "Sel Melebihi Ambang": [
            int((gdf["local_vif_tree"] > 10).sum()),
            int((gdf["local_vif_built"] > 10).sum()),
            int((gdf["local_cn"] > 30).sum()),
        ],
    })
    config.print_table("Diagnostik Kolinearitas Lokal", col_diag, decimals=4)
    col_diag.to_csv(config.TABLES_DIR / "step6_collinearity_diag.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13.5, 5.5), constrained_layout=True)
    gdf.plot(
        column="local_vif_tree",
        cmap="magma_r",
        markersize=14,
        legend=True,
        ax=axes[0],
        legend_kwds={"shrink": 0.75},
    )
    axes[0].set_title("Local VIF (X1 & X2)", fontweight="bold")
    axes[0].set_xlabel("UTM Easting (m)")
    axes[0].set_ylabel("UTM Northing (m)")
    axes[0].set_aspect("equal")

    gdf.plot(
        column="local_cn",
        cmap="plasma",
        markersize=14,
        legend=True,
        ax=axes[1],
        legend_kwds={"shrink": 0.75},
    )
    axes[1].set_title("Local Condition Number", fontweight="bold")
    axes[1].set_xlabel("UTM Easting (m)")
    axes[1].set_ylabel("UTM Northing (m)")
    axes[1].set_aspect("equal")

    diag_fig_path = config.FIGURES_DIR / "step6_collinearity_diagnostics.png"
    plt.savefig(diag_fig_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {diag_fig_path}")

    print("\n=== Interpretasi Lokal vs. Global ===")
    for name, pval, vif_over in [
        ("X1 (tree_pct)", mc_pvals[1], int((gdf["local_vif_tree"] > 10).sum())),
        ("X2 (built_pct)", mc_pvals[2], int((gdf["local_vif_built"] > 10).sum())),
    ]:
        status = "LOKAL" if pval < 0.05 else "GLOBAL"
        note = (
            f"perlu kehati-hatian karena {vif_over} sel memiliki local VIF > 10"
            if vif_over > 0
            else "stabil (local VIF <= 10)"
        )
        print(f"{name}: p = {pval:.4f} -> kandidat {status} ({note})")

    out_path = config.DATA_OUT_DIR / "jakarta_gwr_full_results.csv"
    config.save_gdf_as_csv(gdf, out_path)
    print(f"Saved full GWR results: {out_path}")
    return gdf


if __name__ == "__main__":
    main()
