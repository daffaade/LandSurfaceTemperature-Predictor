"""
Pipeline Data Cleaning & Preprocessing — Suhu Permukaan Siang Hari (LST) Jakarta
Cakupan Wilayah : Inti DKI Jakarta & Jabodetabek (eFUA_name == 'Jakarta', eFUA_ID == 4897)
Prediktor       : X1 = tree_pct, X2 = built_pct, X3 = Landscan_pop
Target          : Y  = LST_day_summer (diimputasi dengan Interpolasi Spasial IDW pada sel kosong)
"""

from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer
from scipy.spatial import cKDTree

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data"
OUT_DIR = PROJECT_DIR / "data_preprocessing"

TARGET_EFUA_ID = 4897
IDW_K_NEIGHBORS = 8
IDW_POWER = 2.0
CHUNK_SIZE = 200_000


def filter_jakarta_chunks(filepath: Path, usecols: list[str] | None = None) -> pd.DataFrame:
    """Baca CSV global secara bertahap (chunked) dan ambil baris Jakarta (eFUA_ID == 4897)."""
    dtype_spec = {"system:index": str}
    chunks = pd.read_csv(
        filepath,
        usecols=usecols,
        chunksize=CHUNK_SIZE,
        dtype=dtype_spec,
    )
    filtered = []
    for chunk in chunks:
        mask = (
            chunk["eFUA_name"].astype(str).str.contains("jakarta", case=False, na=False)
            & (chunk["eFUA_ID"] == TARGET_EFUA_ID)
        )
        if mask.any():
            filtered.append(chunk.loc[mask])
    df = pd.concat(filtered, ignore_index=True)
    df["eFUA_ID"] = df["eFUA_ID"].astype(int)
    df["fid"] = df["fid"].astype(int)
    return df


def idw_interpolate(
    coords_utm: np.ndarray,
    values: np.ndarray,
    k: int = IDW_K_NEIGHBORS,
    power: float = IDW_POWER,
) -> tuple[np.ndarray, np.ndarray]:
    """
    Interpolasi spasial Inverse Distance Weighting (IDW) berbasis koordinat meter UTM.
    Hanya mengisi nilai NaN menggunakan k tetangga terdekat yang memiliki nilai valid.
    """
    filled = values.astype(float).copy()
    missing_mask = np.isnan(filled)
    if not missing_mask.any():
        return filled, missing_mask

    obs_coords = coords_utm[~missing_mask]
    obs_vals = filled[~missing_mask]
    miss_coords = coords_utm[missing_mask]

    tree = cKDTree(obs_coords)
    dists, nn_idx = tree.query(miss_coords, k=k)
    dists = np.maximum(dists, 1e-6)  # Cegah pembagian nol

    weights = 1.0 / (dists ** power)
    weights /= weights.sum(axis=1, keepdims=True)
    filled[missing_mask] = np.sum(weights * obs_vals[nn_idx], axis=1)
    return filled, missing_mask


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Memulai data cleaning & preprocessing untuk Jakarta (eFUA_ID = {TARGET_EFUA_ID})...")

    # 1. Ekstrak & bersihkan masing-masing tabel CSV (buang kolom '.geo' kosong agar ringan)
    area_cols = ["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid", "Area"]
    lc_cols = ["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid", "ESATree", "ESABuilt", "ESAGrass"]
    lst_cols = ["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid", "LST_day_summer", "LST_night_summer"]
    pop_cols = ["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid", "Landscan_pop"]
    evi_cols = ["OID_", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid", "Shape_Length", "Shape_Area", "Latitude", "Longitude"]

    area_df = filter_jakarta_chunks(RAW_DIR / "Area_km.csv", area_cols)
    lc_df = filter_jakarta_chunks(RAW_DIR / "LC_km.csv", lc_cols)
    lst_df = filter_jakarta_chunks(RAW_DIR / "LST_km.csv", lst_cols)
    pop_df = filter_jakarta_chunks(RAW_DIR / "Pop_km.csv", pop_cols)
    evi_df = filter_jakarta_chunks(RAW_DIR / "EVI_km_global.csv", evi_cols)

    # 2. Validasi integritas kunci dan keselarasan baris
    index_cols = ["system:index", "eFUA_ID", "fid"]
    key_cols = ["eFUA_ID", "fid"]

    assert len(area_df) == len(lc_df) == len(lst_df) == len(pop_df) == len(evi_df), "Jumlah baris antartabel tidak sama!"
    assert lc_df[index_cols].equals(area_df[index_cols]), "Urutan system:index LC vs Area tidak cocok!"
    assert lc_df[index_cols].equals(lst_df[index_cols]), "Urutan system:index LC vs LST tidak cocok!"
    assert lc_df[index_cols].equals(pop_df[index_cols]), "Urutan system:index LC vs Pop tidak cocok!"
    assert np.array_equal(lc_df[key_cols].to_numpy(), evi_df[key_cols].to_numpy()), "Kunci eFUA_ID/fid tidak selaras dengan EVI!"
    assert not evi_df.duplicated(["Latitude", "Longitude"]).any(), "Terdapat koordinat (Latitude, Longitude) duplikat!"
    assert (area_df["Area"] > 0).all(), "Terdapat nilai Area <= 0!"

    # 3. Proyeksi koordinat WGS84 (EPSG:4326) -> UTM Zone 48S (EPSG:32748, satuan meter)
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:32748", always_xy=True)
    utm_x, utm_y = transformer.transform(
        evi_df["Longitude"].to_numpy(),
        evi_df["Latitude"].to_numpy(),
    )
    coords_utm = np.column_stack([utm_x, utm_y])

    # 4. Interpolasi Spasial IDW (k=8 tetangga terdekat, p=2) pada LST kosong
    lst_day_interp, lst_day_imputed = idw_interpolate(
        coords_utm, lst_df["LST_day_summer"].to_numpy(), k=IDW_K_NEIGHBORS, power=IDW_POWER
    )
    lst_night_interp, lst_night_imputed = idw_interpolate(
        coords_utm, lst_df["LST_night_summer"].to_numpy(), k=IDW_K_NEIGHBORS, power=IDW_POWER
    )

    # Simpan nilai bersih bebas NaN beserta penanda interpolasi di LST_km_jakarta.csv
    lst_clean = lst_df.copy()
    lst_clean["LST_day_summer"] = lst_day_interp
    lst_clean["lst_day_imputed"] = lst_day_imputed
    lst_clean["LST_night_summer"] = lst_night_interp
    lst_clean["lst_night_imputed"] = lst_night_imputed

    # Simpan ke-5 tabel individual yang sudah ringan & bersih ke data_preprocessing/
    area_df.to_csv(OUT_DIR / "Area_km_jakarta.csv", index=False)
    lc_df.to_csv(OUT_DIR / "LC_km_jakarta.csv", index=False)
    lst_clean.to_csv(OUT_DIR / "LST_km_jakarta.csv", index=False)
    pop_df.to_csv(OUT_DIR / "Pop_km_jakarta.csv", index=False)
    evi_df.to_csv(OUT_DIR / "EVI_km_global_jakarta.csv", index=False)

    # 5. Bentuk dataset gabungan siap analisis (3 prediktor + target + koordinat UTM)
    merged = lc_df[["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid"]].copy()
    merged["OID_"] = evi_df["OID_"].astype(int)
    merged["Latitude"] = evi_df["Latitude"]
    merged["Longitude"] = evi_df["Longitude"]
    merged["utm_x"] = utm_x
    merged["utm_y"] = utm_y
    merged["Area"] = area_df["Area"]
    merged["ESATree"] = lc_df["ESATree"]
    merged["ESABuilt"] = lc_df["ESABuilt"]
    merged["ESAGrass"] = lc_df["ESAGrass"]

    # Tiga variabel prediktor sesuai kesepakatan tim:
    # X1: Persentase tutupan pohon (%)
    # X2: Persentase area terbangun (%)
    # X3: Jumlah penduduk per grid (Landscan_pop)
    merged["tree_pct"] = 100.0 * merged["ESATree"] / merged["Area"]
    merged["built_pct"] = 100.0 * merged["ESABuilt"] / merged["Area"]
    merged["Landscan_pop"] = pop_df["Landscan_pop"]
    merged["pop_density_km2"] = merged["Landscan_pop"] / (merged["Area"] / 1_000_000.0)

    # Variabel target Y (siang hari) bebas NaN beserta penanda interpolasi
    merged["LST_day_summer"] = lst_day_interp
    merged["lst_imputed"] = lst_day_imputed
    merged["LST_night_summer"] = lst_night_interp

    # Validasi akhir bebas NaN pada seluruh kolom
    assert merged.notna().all().all(), "Masih terdapat NaN pada dataset gabungan!"
    assert ((merged["tree_pct"] >= 0) & (merged["tree_pct"] <= 100)).all(), "tree_pct di luar [0, 100]!"
    assert ((merged["built_pct"] >= 0) & (merged["built_pct"] <= 100)).all(), "built_pct di luar [0, 100]!"
    assert (merged["Landscan_pop"] >= 0).all(), "Landscan_pop bernilai negatif!"

    master_path = OUT_DIR / "jakarta_lst_ready.csv"
    merged.to_csv(master_path, index=False)

    print(f"Total sel bersih          : {len(merged):,}")
    print(f"Sel LST siang diinterpolasi: {int(lst_day_imputed.sum()):,} ({100 * lst_day_imputed.mean():.2f}%)")
    print(f"Sel LST malam diinterpolasi: {int(lst_night_imputed.sum()):,} ({100 * lst_night_imputed.mean():.2f}%)")
    print("\nRingkasan statistik variabel pemodelan:")
    print(merged[["LST_day_summer", "tree_pct", "built_pct", "Landscan_pop"]].describe().T.round(4).to_string())
    print(f"\nSeluruh file berhasil disimpan di: {OUT_DIR}")


if __name__ == "__main__":
    main()
