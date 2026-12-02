"""Step 2: Exploratory Data Analysis (EDA) - spatial maps, stats, correlations, and 50-NN collinearity."""

from itertools import combinations
from pathlib import Path
import sys

import geopandas as gpd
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
    fig, axes = plt.subplots(2, 2, figsize=(14, 11), constrained_layout=True)
    specs = [
        (config.TARGET_COL, "Target Y: LST Siang (°C)", "inferno"),
        ("tree_pct", "Prediktor X1: Tutupan Pohon (%)", "YlGn"),
        ("built_pct", "Prediktor X2: Area Terbangun (%)", "OrRd"),
        ("pop_density_km2", "Prediktor X3: Kepadatan Penduduk (jiwa/km²)", "PuRd"),
    ]
    for ax, (col, title, cmap) in zip(axes.flat, specs):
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

    out_path = config.FIGURES_DIR / "step2a_spatial_distribution.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {out_path}")


def run_stats_and_correlations(gdf: gpd.GeoDataFrame) -> None:
    analysis_cols = [config.TARGET_COL, *config.FEATURE_COLS]
    desc_df = gdf[analysis_cols].describe().T
    config.print_table("Statistik Deskriptif", desc_df, decimals=4)
    desc_df.to_csv(config.TABLES_DIR / "step2b_descriptive_stats.csv")

    fig, axes = plt.subplots(2, 2, figsize=(13, 8.5), constrained_layout=True)
    labels = [
        (config.TARGET_COL, "LST_day_summer (°C)", "tab:red"),
        ("tree_pct", "tree_pct / X1 (%)", "tab:green"),
        ("built_pct", "built_pct / X2 (%)", "tab:orange"),
        ("pop_density_km2", "pop_density_km2 / X3 (jiwa/km²)", "tab:purple"),
    ]
    for ax, (col, xlabel, color) in zip(axes.flat, labels):
        sns.histplot(gdf[col], bins=30, kde=True, color=color, ax=ax)
        ax.set_xlabel(xlabel)
        ax.set_ylabel("Jumlah Sel")

    hist_path = config.FIGURES_DIR / "step2b_distributions.png"
    plt.savefig(hist_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {hist_path}")

    corr_rows = []
    for var_a, var_b in combinations(analysis_cols, 2):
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
    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    nn_idx = cKDTree(coords).query(coords, k=51)[1][:, 1:]

    pairs = [
        ("tree_pct", "built_pct", "local_r_tree_built", "X1 vs X2 (Pohon vs Terbangun)"),
        ("tree_pct", "pop_density_km2", "local_r_tree_pop", "X1 vs X3 (Pohon vs Kepadatan)"),
        ("built_pct", "pop_density_km2", "local_r_built_pop", "X2 vs X3 (Terbangun vs Kepadatan)"),
    ]

    summary_rows = []
    fig, axes = plt.subplots(1, 3, figsize=(18, 5.5), constrained_layout=True)

    for ax, (col_a, col_b, out_col, title) in zip(axes, pairs):
        vals_a = gdf[col_a].to_numpy()
        vals_b = gdf[col_b].to_numpy()
        local_r = np.empty(len(gdf))
        for i, idx in enumerate(nn_idx):
            a_sub, b_sub = vals_a[idx], vals_b[idx]
            if a_sub.std() == 0 or b_sub.std() == 0:
                local_r[i] = np.nan
            else:
                local_r[i] = np.corrcoef(a_sub, b_sub)[0, 1]

        gdf[out_col] = local_r
        high_col = gdf[out_col].abs() >= 0.80
        desc = gdf[out_col].describe()
        summary_rows.append({
            "Pasangan": title,
            "Mean": desc["mean"],
            "Std": desc["std"],
            "Min": desc["min"],
            "Median": desc["50%"],
            "Max": desc["max"],
            "Sel |r| >= 0.80": int(high_col.sum()),
            "Persen (%)": 100.0 * high_col.mean(),
        })

        gdf.plot(
            column=out_col,
            cmap="coolwarm",
            vmin=-1,
            vmax=1,
            markersize=6,
            legend=True,
            ax=ax,
            legend_kwds={"shrink": 0.75},
        )
        if high_col.any():
            gdf.loc[high_col].plot(
                ax=ax,
                facecolor="none",
                edgecolor="black",
                markersize=14,
                linewidth=0.6,
                label=f"|r| >= 0.80 ({int(high_col.sum())} sel)",
            )
            ax.legend(loc="lower right", fontsize=8)
        ax.set_title(f"Korelasi Lokal 50-NN: {title}", fontsize=10, fontweight="bold")
        ax.set_xlabel("UTM Easting (m)")
        ax.set_ylabel("UTM Northing (m)")
        ax.set_aspect("equal")

    local_summary = pd.DataFrame(summary_rows)
    config.print_table("Ringkasan Korelasi Lokal (50 NN)", local_summary, decimals=4)
    local_summary.to_csv(config.TABLES_DIR / "step2c_local_collinearity_summary.csv", index=False)

    out_path = config.FIGURES_DIR / "step2c_local_collinearity_50nn.png"
    plt.savefig(out_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {out_path}")
    return gdf


def main() -> gpd.GeoDataFrame:
    config.ensure_output_dirs()
    config.setup_plotting()

    gdf = config.load_ready_gdf()
    run_spatial_distribution(gdf)
    run_stats_and_correlations(gdf)
    gdf = run_local_collinearity(gdf)

    eda_path = config.DATA_OUT_DIR / "jakarta_eda.csv"
    config.save_gdf_as_csv(gdf, eda_path)
    print(f"Saved EDA dataset: {eda_path}")
    return gdf


if __name__ == "__main__":
    main()
