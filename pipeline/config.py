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
OUTPUT_DIR = PROJECT_ROOT / "pipeline_outputs"
DATA_OUT_DIR = OUTPUT_DIR / "data"
FIGURES_DIR = OUTPUT_DIR / "figures"
TABLES_DIR = OUTPUT_DIR / "tables"

RANDOM_STATE = 42
N_BLOCKS = 5
EFUA_ID = 4897
EXPECTED_CELLS = 5604
WGS84_CRS = "EPSG:4326"
UTM_CRS = "EPSG:32748"
KEYS = ["eFUA_ID", "fid"]
INDEX_COLS = ["system:index", *KEYS]


def setup_plotting() -> None:
    """Configure global matplotlib and seaborn styling."""
    sns.set_theme(style="whitegrid", context="notebook")
    plt.rcParams["figure.dpi"] = 110


def ensure_output_dirs() -> None:
    """Ensure all output directories exist."""
    for directory in (DATA_OUT_DIR, FIGURES_DIR, TABLES_DIR):
        directory.mkdir(parents=True, exist_ok=True)


def resolve_data_dir() -> Path:
    """Locate the dataset directory containing LST_km.csv."""
    candidate_dirs = [
        PROJECT_ROOT / "Dataset",
        PROJECT_ROOT / "Data/R",
        PROJECT_ROOT / "Dataset/R",
    ]
    data_dir = next((d for d in candidate_dirs if (d / "LST_km.csv").exists()), None)
    if data_dir is None:
        raise FileNotFoundError(
            "Direktori dataset yang memuat LST_km.csv tidak ditemukan."
        )
    return data_dir


def save_gdf_as_csv(gdf: gpd.GeoDataFrame, path: Path) -> None:
    """Save a GeoDataFrame to CSV without its geometry column."""
    path.parent.mkdir(parents=True, exist_ok=True)
    df = pd.DataFrame(gdf.drop(columns=["geometry"], errors="ignore"))
    df.to_csv(path, index=False)


def load_gdf_from_csv(path: Path) -> gpd.GeoDataFrame:
    """Load a CSV produced by save_gdf_as_csv and reconstruct UTM geometry."""
    df = pd.read_csv(path, dtype={"system:index": str})
    return gpd.GeoDataFrame(
        df,
        geometry=gpd.points_from_xy(df["utm_x"], df["utm_y"]),
        crs=UTM_CRS,
    )


def print_table(title: str, df: pd.DataFrame, decimals: int | None = 4) -> None:
    """Print a formatted table with a title to stdout."""
    print(f"\n=== {title} ===")
    to_print = df.round(decimals) if decimals is not None else df
    print(to_print.to_string())
