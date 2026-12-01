"""Step 3: Pembentukan Blok Spasial (Spatial Cross-Validation) dengan KMeans."""

from pathlib import Path
import sys

import geopandas as gpd
import matplotlib.pyplot as plt
from sklearn.cluster import KMeans

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def main() -> gpd.GeoDataFrame:
    """Assign 5 spatial CV blocks via KMeans on UTM coordinates."""
    config.ensure_output_dirs()
    config.setup_plotting()

    clean_path = config.DATA_OUT_DIR / "jakarta_clean.csv"
    gdf = config.load_gdf_from_csv(clean_path)

    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    kmeans = KMeans(n_clusters=config.N_BLOCKS, random_state=config.RANDOM_STATE, n_init=20)
    gdf["spatial_block"] = kmeans.fit_predict(coords)

    block_summary = (
        gdf.groupby("spatial_block")
        .agg(
            n_cells=("fid", "count"),
            lst_mean=("LST_day_summer", "mean"),
            tree_mean=("tree_pct", "mean"),
            built_mean=("built_pct", "mean"),
        )
        .round(3)
    )
    config.print_table("Ringkasan 5 Blok Spasial", block_summary, decimals=3)
    block_summary.to_csv(config.TABLES_DIR / "step3_block_summary.csv")

    fig, ax = plt.subplots(figsize=(7.2, 5.8), constrained_layout=True)
    gdf.plot(
        column="spatial_block",
        categorical=True,
        cmap="Set2",
        markersize=16,
        legend=True,
        ax=ax,
        legend_kwds={"title": "Blok Spasial"},
    )
    ax.set_title("Pembagian 5 Blok Spasial (KMeans Koordinat UTM)", fontweight="bold")
    ax.set_xlabel("UTM Easting (m)")
    ax.set_ylabel("UTM Northing (m)")
    ax.set_aspect("equal")

    fig_path = config.FIGURES_DIR / "step3_spatial_blocks.png"
    plt.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)
    print(f"Saved figure: {fig_path}")

    out_path = config.DATA_OUT_DIR / "jakarta_spatial_blocks.csv"
    config.save_gdf_as_csv(gdf, out_path)
    print(f"Saved spatial blocks dataset: {out_path}")
    return gdf


if __name__ == "__main__":
    main()
