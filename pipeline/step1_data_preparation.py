"""Step 1: Persiapan & Pembersihan Data untuk eFUA_ID = 4897 (Jakarta)."""

from pathlib import Path
import sys

import geopandas as gpd
import numpy as np
import pandas as pd

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def load_jakarta(data_dir: Path, filename: str, columns: list[str]) -> pd.DataFrame:
    """Read a CSV in chunks and filter rows to Jakarta (eFUA_ID == 4897)."""
    chunks = pd.read_csv(
        data_dir / filename,
        usecols=columns,
        chunksize=150_000,
        dtype={"system:index": str},
    )
    return pd.concat(
        [chunk.loc[chunk["eFUA_ID"].eq(config.EFUA_ID)] for chunk in chunks],
        ignore_index=True,
    )


def main() -> gpd.GeoDataFrame:
    """Load, merge, validate, project, and clean Jakarta grid data."""
    config.ensure_output_dirs()
    data_dir = config.resolve_data_dir()
    print(f"Direktori dataset aktif: {data_dir.resolve()}")

    cover = load_jakarta(data_dir, "LC_km.csv", config.INDEX_COLS + ["ESATree", "ESABuilt"])
    temperature = load_jakarta(data_dir, "LST_km.csv", config.INDEX_COLS + ["LST_day_summer"])
    area = load_jakarta(data_dir, "Area_km.csv", config.INDEX_COLS + ["Area"])
    locations = load_jakarta(data_dir, "EVI_km_global.csv", config.KEYS + ["Latitude", "Longitude"])

    grid = cover.merge(temperature, on=config.INDEX_COLS, how="left", validate="one_to_one")
    grid = grid.merge(area, on=config.INDEX_COLS, how="left", validate="one_to_one")

    assert len(grid) == len(cover) == len(temperature) == len(area) == len(locations) == config.EXPECTED_CELLS
    assert np.array_equal(grid[config.KEYS].to_numpy(), locations[config.KEYS].to_numpy(), equal_nan=True)
    grid[["Latitude", "Longitude"]] = locations[["Latitude", "Longitude"]]

    assert grid[["Area", "ESATree", "ESABuilt", "Latitude", "Longitude"]].notna().all().all()
    assert (grid["Area"] > 0).all()
    assert not grid.duplicated(["Latitude", "Longitude"]).any()

    gdf = gpd.GeoDataFrame(
        grid,
        geometry=gpd.points_from_xy(grid["Longitude"], grid["Latitude"]),
        crs=config.WGS84_CRS,
    ).to_crs(config.UTM_CRS)

    gdf["utm_x"] = gdf.geometry.x
    gdf["utm_y"] = gdf.geometry.y
    gdf["tree_pct"] = 100.0 * gdf["ESATree"] / gdf["Area"]
    gdf["built_pct"] = 100.0 * gdf["ESABuilt"] / gdf["Area"]

    n_missing_lst = int(gdf["LST_day_summer"].isna().sum())
    lst_mean = float(gdf["LST_day_summer"].mean())
    gdf["lst_imputed"] = gdf["LST_day_summer"].isna()
    gdf["LST_day_summer"] = gdf["LST_day_summer"].fillna(lst_mean)

    zero_cover = gdf.loc[(gdf["tree_pct"] == 0) & (gdf["built_pct"] == 0)]

    cleaning_log = pd.DataFrame([
        ("Filter wilayah", f"eFUA_ID == {config.EFUA_ID}", len(gdf)),
        ("Merge & verifikasi lokasi", "Key system:index + urutan baris EVI_km_global.csv", len(gdf)),
        ("Proyeksi koordinat", f"{config.WGS84_CRS} -> {config.UTM_CRS} (UTM Zone 48S, meter)", len(gdf)),
        ("Imputasi target LST", f"Fillna mean ({lst_mean:.4f} C) pada {n_missing_lst} sel kosong", len(gdf)),
        ("Inspeksi sel nol", f"Teridentifikasi {len(zero_cover)} sel dengan X1=0 & X2=0 (dipertahankan)", len(gdf)),
    ], columns=["Tahap", "Aturan", "Jumlah Sel"])

    config.print_table("Log Pembersihan Data", cleaning_log, decimals=None)
    zero_cols = [
        "system:index", "fid", "Latitude", "Longitude",
        "Area", "tree_pct", "built_pct", "LST_day_summer", "lst_imputed",
    ]
    zero_df = pd.DataFrame(zero_cover[zero_cols])
    print(f"\nInspeksi {len(zero_cover)} sel dengan tree_pct = 0 dan built_pct = 0:")
    print(zero_df.to_string())

    clean_path = config.DATA_OUT_DIR / "jakarta_clean.csv"
    config.save_gdf_as_csv(gdf, clean_path)
    cleaning_log.to_csv(config.TABLES_DIR / "step1_cleaning_log.csv", index=False)
    zero_df.to_csv(config.TABLES_DIR / "step1_zero_cover_cells.csv", index=False)

    print(f"\nSaved cleaned dataset: {clean_path}")
    return gdf


if __name__ == "__main__":
    main()
