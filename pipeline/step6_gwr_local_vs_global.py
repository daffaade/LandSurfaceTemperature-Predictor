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
from sklearn.preprocessing import StandardScaler

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def main() -> gpd.GeoDataFrame:
    config.ensure_output_dirs()
    config.setup_plotting()
    np.random.seed(config.RANDOM_STATE)

    gdf = config.load_ready_gdf()
    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    y_vec = gdf[config.TARGET_COL].to_numpy()

    # Standardize all X (z-score) so betas are comparable and Local CN is not scale-biased
    X_std = StandardScaler().fit_transform(gdf[config.FEATURE_COLS].to_numpy())

    selector_full = Sel_BW(
        coords,
        y_vec.reshape(-1, 1),
        X_std,
        kernel="bisquare",
        fixed=False,
        constant=True,
        n_jobs=-1,
    )
    bw_full = selector_full.search(criterion="AICc")
    gwr_full_res = GWR(
        coords,
        y_vec.reshape(-1, 1),
        X_std,
        bw=bw_full,
        kernel="bisquare",
        fixed=False,
        constant=True,
        n_jobs=-1,
    ).fit()

    gdf["beta_intercept"] = gwr_full_res.params[:, 0]
    gdf["beta_tree"] = gwr_full_res.params[:, 1]
    gdf["beta_built"] = gwr_full_res.params[:, 2]
    gdf["beta_pop_density"] = gwr_full_res.params[:, 3]
    gdf["local_r2"] = gwr_full_res.localR2.ravel()

    print(f"Bandwidth optimal (full data): {bw_full:.0f} tetangga terdekat")
    print(
        f"R2: {gwr_full_res.R2:.4f} | Adj R2: {gwr_full_res.adj_R2:.4f} | AICc: {gwr_full_res.aicc:.2f}"
    )

    coef_cols = ["beta_intercept", "beta_tree", "beta_built", "beta_pop_density", "local_r2"]
    coef_summary = gdf[coef_cols].describe().T
    config.print_table(
        "Ringkasan Koefisien Lokal (X Terstandardisasi) & Local R2", coef_summary, decimals=4
    )
    coef_summary.to_csv(config.TABLES_DIR / "step6_gwr_coef_summary.csv")

    fig, axes = plt.subplots(2, 2, figsize=(14, 11), constrained_layout=True)
    coef_specs = [
        ("beta_tree", "Beta1 (z-score): Tutupan Pohon", "RdBu_r", True),
        ("beta_built", "Beta2 (z-score): Area Terbangun", "RdBu_r", True),
        ("beta_pop_density", "Beta3 (z-score): Kepadatan Penduduk", "RdBu_r", True),
        ("local_r2", "Local R2 GWR", "viridis", False),
    ]
    for ax, (col, title, cmap, center_zero) in zip(axes.flat, coef_specs):
        kwargs = {}
        if center_zero:
            vmax = float(np.nanpercentile(np.abs(gdf[col]), 98))
            kwargs = {"vmin": -vmax, "vmax": vmax}
        gdf.plot(
            column=col,
            cmap=cmap,
            markersize=6,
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

    _, vifs_mat, local_cn, _ = gwr_full_res.local_collinearity()
    gdf["local_vif_tree"] = vifs_mat[:, 0]
    gdf["local_vif_built"] = vifs_mat[:, 1]
    gdf["local_vif_pop_density"] = vifs_mat[:, 2]
    gdf["local_cn"] = local_cn.ravel()

    diag_cols = [
        ("Local VIF (X1: tree_pct)", "local_vif_tree", 10.0),
        ("Local VIF (X2: built_pct)", "local_vif_built", 10.0),
        ("Local VIF (X3: pop_density_km2)", "local_vif_pop_density", 10.0),
        ("Local Condition Number", "local_cn", 30.0),
    ]
    col_diag = pd.DataFrame([
        {
            "Metrik": label,
            "Min": gdf[col].min(),
            "Median": gdf[col].median(),
            "P95": gdf[col].quantile(0.95),
            "Max": gdf[col].max(),
            "Sel Melebihi Ambang": int((gdf[col] > thr).sum()),
        }
        for label, col, thr in diag_cols
    ])
    config.print_table("Diagnostik Kolinearitas Lokal", col_diag, decimals=4)
    col_diag.to_csv(config.TABLES_DIR / "step6_collinearity_diag.csv", index=False)

    fig, axes = plt.subplots(2, 2, figsize=(14, 11), constrained_layout=True)
    diag_specs = [
        ("local_vif_tree", "Local VIF: X1 (Tutupan Pohon)", "magma_r"),
        ("local_vif_built", "Local VIF: X2 (Area Terbangun)", "magma_r"),
        ("local_vif_pop_density", "Local VIF: X3 (Kepadatan Penduduk)", "magma_r"),
        ("local_cn", "Local Condition Number (X Terstandardisasi)", "plasma"),
    ]
    for ax, (col, title, cmap) in zip(axes.flat, diag_specs):
        gdf.plot(
            column=col,
            cmap=cmap,
            markersize=6,
            legend=True,
            ax=ax,
            legend_kwds={"shrink": 0.75},
        )
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("UTM Easting (m)")
        ax.set_ylabel("UTM Northing (m)")
        ax.set_aspect("equal")

    diag_fig_path = config.FIGURES_DIR / "step6_collinearity_diagnostics.png"
    plt.savefig(diag_fig_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {diag_fig_path}")

    print("\nMenjalankan uji variasi spasial Monte Carlo (99 iterasi)...", flush=True)
    t0 = time.time()
    mc_pvals = gwr_full_res.spatial_variability(
        selector_full, n_iters=99, seed=config.RANDOM_STATE
    )
    mc_elapsed = time.time() - t0

    mc_table = pd.DataFrame({
        "Parameter": [
            "Intercept",
            "tree_pct (X1, z)",
            "built_pct (X2, z)",
            "pop_density_km2 (X3, z)",
        ],
        "Mean Coef": gwr_full_res.params.mean(axis=0),
        "Std Coef": gwr_full_res.params.std(axis=0),
        "Monte Carlo p-value": mc_pvals,
        "Variasi Spasial Signifikan (alpha=0.05)": [p < 0.05 for p in mc_pvals],
    })
    print(f"\nWaktu uji Monte Carlo (99 iterasi): {mc_elapsed:.1f} detik")
    config.print_table("Uji Variasi Spasial Monte Carlo", mc_table, decimals=4)
    mc_table.to_csv(config.TABLES_DIR / "step6_monte_carlo.csv", index=False)

    print("\n=== Interpretasi Lokal vs. Global ===")
    for name, pval, vif_col in [
        ("X1 (tree_pct)", mc_pvals[1], "local_vif_tree"),
        ("X2 (built_pct)", mc_pvals[2], "local_vif_built"),
        ("X3 (pop_density_km2)", mc_pvals[3], "local_vif_pop_density"),
    ]:
        vif_over = int((gdf[vif_col] > 10).sum())
        status = (
            "mendukung perlakuan LOKAL (variasi spasial signifikan)"
            if pval < 0.05
            else "belum cukup bukti variasi spasial (kandidat perlakuan GLOBAL)"
        )
        note = (
            f"perlu kehati-hatian karena {vif_over} sel memiliki local VIF > 10"
            if vif_over > 0
            else "stabil (local VIF <= 10)"
        )
        print(f"{name}: p = {pval:.4f} -> {status} ({note})")

    out_path = config.DATA_OUT_DIR / "jakarta_gwr_full_results.csv"
    config.save_gdf_as_csv(gdf, out_path)
    print(f"Saved full GWR results: {out_path}")
    return gdf


if __name__ == "__main__":
    main()
