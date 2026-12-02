"""Shared configuration, paths, and helper utilities for the LST Jakarta pipeline."""

from pathlib import Path
import warnings

import matplotlib

matplotlib.use("Agg")

import geopandas as gpd
import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns

warnings.filterwarnings("ignore", category=FutureWarning)

PROJECT_ROOT = Path(__file__).resolve().parent.parent
READY_DATA_PATH = PROJECT_ROOT / "data_preprocessing" / "jakarta_lst_ready.csv"
OUTPUT_DIR = PROJECT_ROOT / "pipeline_outputs"
DATA_OUT_DIR = OUTPUT_DIR / "data"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR = OUTPUT_DIR / "tables"

RANDOM_STATE = 42
N_BLOCKS = 5
EFUA_ID = 4897
EXPECTED_CELLS = 5384
UTM_CRS = "EPSG:32748"

TARGET_COL = "LST_day_summer"
FEATURE_COLS = ["tree_pct", "built_pct", "pop_density_km2"]
FEATURE_LABELS = {
    "tree_pct": "Tutupan Pohon (%)",
    "built_pct": "Area Terbangun (%)",
    "pop_density_km2": "Kepadatan Penduduk (jiwa/km²)",
}


def setup_plotting() -> None:
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams["figure.dpi"] = 110


def ensure_output_dirs() -> None:
    for directory in (DATA_OUT_DIR, FIGURES_DIR, TABLES_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def save_gdf_as_csv(gdf: gpd.GeoDataFrame, path: Path) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(gdf.drop(columns=["geometry"], errors="ignore"))
    df.to_csv(path, index=False)


def load_gdf_from_csv(path: Path) -> gpd.GeoDataFrame:
    df = pd.read_csv(path, dtype={"system:index": str})
    return gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["utm_x"], df["utm_y"]),
        crs=UTM_CRS,
    )


def load_ready_gdf() -> gpd.GeoDataFrame:
    gdf = load_gdf_from_csv(READY_DATA_PATH)
    req_cols = [*FEATURE_COLS, TARGET_COL, "utm_x", "utm_y"]
    assert len(gdf) == EXPECTED_CELLS, f"Expected {EXPECTED_CELLS} rows, got {len(gdf)}"
    assert gdf[req_cols].notna().all().all(), "Found NaN in required modeling columns"
    return gdf


def print_table(title: str, df: pd.DataFrame, decimals: int | None = 4) -> None:
    print(f"\n=== {title} ===")
    to_print = df.round(decimals) if decimals is not None else df
    print(to_print.to_string())
