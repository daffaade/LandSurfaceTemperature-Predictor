"""Step 2: Exploratory Data Analysis (EDA) - spatial maps, stats, correlations, and 50-NN collinearity."""

from pathlib import Path
import sys

import geopandas as gpd
import libpysal
import matplotlib.pyplot as plt
import numpy as np
import pandas as pd
import seaborn as sns
from scipy.spatial import cKDTree
from scipy.stats import pearsonr, spearmanr

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def run_spatial_distribution(gdf: gpd.GeoDataFrame) -> None:
    """Step 2a: Plot spatial distributions of Y, X1, and X2."""
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), constrained_layout=True)
    specs = [
        ("LST_day_summer", "Target Y: LST Siang (C)", "inferno"),
        ("tree_pct", "Prediktor X1: Tutupan Pohon (%)", "YlGn"),
        ("built_pct", "Prediktor X2: Area Terbangun (%)", "OrRd"),
    ]
    for ax, (col, title, cmap) in zip(axes, specs):
        gdf.plot(
            column=col,
            cmap=cmap,
            markersize=14,
            legend=True,
            ax=ax,
            legend_kwds={"shrink": 0.75},
        )
        ax.set_title(title, fontsize=11, fontweight="bold")
        ax.set_xlabel("UTM Easting (m)")
        ax.set_ylabel("UTM Northing (m)")
        ax.set_aspect("equal")

    out_path = config.FIGURES_DIR / "step2a_spatial_distribution.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {out_path}")


def run_stats_and_correlations(gdf: gpd.GeoDataFrame) -> None:
    """Step 2b: Descriptive stats, distribution histograms, and Pearson/Spearman correlations."""
    analysis_cols = ["LST_day_summer", "tree_pct", "built_pct"]
    desc_df = gdf[analysis_cols].describe().T
    config.print_table("Statistik Deskriptif", desc_df, decimals=4)
    desc_df.to_csv(config.TABLES_DIR / "step2b_descriptive_stats.csv")

    fig, axes = plt.subplots(1, 3, figsize=(16, 4.2), constrained_layout=True)
    labels = [
        ("LST_day_summer", "LST_day_summer (C)", "tab:red"),
        ("tree_pct", "tree_pct / X1 (%)", "tab:green"),
        ("built_pct", "built_pct / X2 (%)", "tab:orange"),
    ]
    for ax, (col, xlabel, color) in zip(axes, labels):
        sns.histplot(gdf[col], bins=30, kde=True, color=color, ax=ax)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Jumlah Sel")

    hist_path = config.FIGURES_DIR / "step2b_distributions.png"
    plt.savefig(hist_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {hist_path}")

    corr_rows = []
    for var_a, var_b in [
        ("tree_pct", "LST_day_summer"),
        ("built_pct", "LST_day_summer"),
        ("tree_pct", "built_pct"),
    ]:
        pr = pearsonr(gdf[var_a], gdf[var_b])
        sr = spearmanr(gdf[var_a], gdf[var_b])
        corr_rows.append({
            "Variabel A": var_a,
            "Variabel B": var_b,
            "Pearson r": pr.statistic,
            "p-value (Pearson)": pr.pvalue,
            "Spearman rho": sr.statistic,
            "p-value (Spearman)": sr.pvalue,
        })

    corr_df = pd.DataFrame(corr_rows)
    config.print_table("Korelasi Global (Pearson & Spearman)", corr_df, decimals=6)
    corr_df.to_csv(config.TABLES_DIR / "step2b_global_correlations.csv", index=False)


def run_local_collinearity(gdf: gpd.GeoDataFrame) -> gpd.GeoDataFrame:
    """Step 2c: Compute 50-NN local Pearson correlation between X1 and X2."""
    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    X_mat = gdf[["tree_pct", "built_pct"]].to_numpy()

    knn50 = libpysal.weights.KNN.from_array(coords, k=50)
    nn_idx = cKDTree(coords).query(coords, k=51)[1][:, 1:]

    local_r = np.empty(len(gdf))
    for i, idx in enumerate(nn_idx):
        sub = X_mat[idx]
        if sub[:, 0].std() == 0 or sub[:, 1].std() == 0:
            local_r[i] = np.nan
        else:
            local_r[i] = np.corrcoef(sub[:, 0], sub[:, 1])[0, 1]

    gdf["local_r_50nn"] = local_r
    high_col = gdf["local_r_50nn"].abs() >= 0.80

    print(f"\nRata-rata tetangga KNN libpysal: {knn50.mean_neighbors:.1f}")
    print(
        f"Sel dengan |r| >= 0.80 (50 tetangga): {int(high_col.sum())} "
        f"dari {len(gdf)} sel ({100 * high_col.mean():.2f}%)"
    )

    local_summary = gdf["local_r_50nn"].describe().to_frame().T
    config.print_table("Ringkasan Korelasi Lokal (50 NN)", local_summary, decimals=4)
    local_summary.to_csv(config.TABLES_DIR / "step2c_local_collinearity_summary.csv")

    fig, ax = plt.subplots(figsize=(7.5, 6), constrained_layout=True)
    gdf.plot(
        column="local_r_50nn",
        cmap="coolwarm",
        vmin=-1,
        vmax=1,
        markersize=14,
        legend=True,
        ax=ax,
        legend_kwds={"label": "Korelasi Lokal r (X1 vs X2, 50 NN)", "shrink": 0.75},
    )
    gdf.loc[high_col].plot(
        ax=ax,
        facecolor="none",
        edgecolor="black",
        markersize=26,
        linewidth=0.9,
        label=f"|r| >= 0.80 ({int(high_col.sum())} sel)",
    )
    ax.set_title("Peta Kolinearitas Lokal X1 vs X2 (50 Tetangga Terdekat)", fontweight="bold")
    ax.set_xlabel("UTM Easting (m)")
    ax.set_ylabel("UTM Northing (m)")
    ax.set_aspect("equal")
    ax.legend(loc="lower right")

    out_path = config.FIGURES_DIR / "step2c_local_collinearity_50nn.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {out_path}")
    return gdf


def main() -> gpd.GeoDataFrame:
    """Run all EDA sub-steps on the cleaned Jakarta dataset."""
    config.ensure_output_dirs()
    config.setup_plotting()

    clean_path = config.DATA_OUT_DIR / "jakarta_clean.csv"
    gdf = config.load_gdf_from_csv(clean_path)

    run_spatial_distribution(gdf)
    run_stats_and_correlations(gdf)
    gdf = run_local_collinearity(gdf)

    eda_path = config.DATA_OUT_DIR / "jakarta_eda.csv"
    config.save_gdf_as_csv(gdf, eda_path)
    print(f"Saved EDA dataset: {eda_path}")
    return gdf


if __name__ == "__main__":
    main()
