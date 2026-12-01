"""
Pipeline Data Cleaning & Preprocessing — Suhu Permukaan Daratan Siang Hari (LST) Jakarta
Cakupan Wilayah : Inti DKI Jakarta & Jabodetabek (eFUA_name == 'Jakarta', eFUA_ID == 4897)
Aturan Cleaning : Menghapus 220 sel permukaan perairan (LST kosong pada masking daratan GEE),
                  menyisakan 5.384 sel permukaan daratan murni dengan nilai observasi satelit asli
                  (tanpa interpolasi spasial maupun imputasi mean).
Prediktor       : X1 = tree_pct, X2 = built_pct, X3 = Landscan_pop
Target          : Y  = LST_day_summer (100% observasi asli, 0 NaN)
"""

from pathlib import Path
import numpy as np
import pandas as pd
from pyproj import Transformer

PROJECT_DIR = Path(__file__).resolve().parent.parent
RAW_DIR = PROJECT_DIR / "data"
OUT_DIR = PROJECT_DIR / "data_preprocessing"

TARGET_EFUA_ID = 4897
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


def main() -> None:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    print(f"Memulai data cleaning ulang untuk Jakarta (eFUA_ID = {TARGET_EFUA_ID})...")

    # 1. Ekstrak masing-masing tabel CSV dari folder mentah (buang kolom '.geo' kosong)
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
    evi_df["OID_"] = evi_df["OID_"].astype(int)

    # 2. Crosscheck keselarasan kunci awal sebelum penghapusan sel perairan
    index_cols = ["system:index", "eFUA_ID", "fid"]
    key_cols = ["eFUA_ID", "fid"]

    n_initial = len(lst_df)
    assert len(area_df) == len(lc_df) == len(lst_df) == len(pop_df) == len(evi_df), "Jumlah baris awal antartabel tidak sama!"
    assert lc_df[index_cols].equals(area_df[index_cols]), "Urutan system:index LC vs Area tidak cocok!"
    assert lc_df[index_cols].equals(lst_df[index_cols]), "Urutan system:index LC vs LST tidak cocok!"
    assert lc_df[index_cols].equals(pop_df[index_cols]), "Urutan system:index LC vs Pop tidak cocok!"
    assert np.array_equal(lc_df[key_cols].to_numpy(), evi_df[key_cols].to_numpy()), "Kunci eFUA_ID/fid tidak selaras dengan EVI!"

    # 3. Hapus 220 sel permukaan perairan (water surface yang ter-masking NaN pada LST_day_summer)
    land_mask = lst_df["LST_day_summer"].notna().to_numpy()
    n_water_removed = int((~land_mask).sum())

    area_df = area_df.loc[land_mask].reset_index(drop=True)
    lc_df = lc_df.loc[land_mask].reset_index(drop=True)
    lst_df = lst_df.loc[land_mask].reset_index(drop=True)
    pop_df = pop_df.loc[land_mask].reset_index(drop=True)
    evi_df = evi_df.loc[land_mask].reset_index(drop=True)

    # 4. Crosscheck menyeluruh kelima tabel setelah sel perairan dihapus (tanpa interpolasi / mean)
    for tbl_name, tbl in [
        ("Area_km_jakarta", area_df),
        ("LC_km_jakarta", lc_df),
        ("LST_km_jakarta", lst_df),
        ("Pop_km_jakarta", pop_df),
        ("EVI_km_global_jakarta", evi_df),
    ]:
        assert tbl.notna().all().all(), f"Masih ada nilai NaN pada {tbl_name}!"
        assert len(tbl) == n_initial - n_water_removed, f"Jumlah baris {tbl_name} tidak konsisten!"

    assert lc_df[index_cols].equals(area_df[index_cols]), "Kunci LC vs Area tidak selaras pasca-filter!"
    assert lc_df[index_cols].equals(lst_df[index_cols]), "Kunci LC vs LST tidak selaras pasca-filter!"
    assert lc_df[index_cols].equals(pop_df[index_cols]), "Kunci LC vs Pop tidak selaras pasca-filter!"
    assert not evi_df.duplicated(["Latitude", "Longitude"]).any(), "Terdapat koordinat (Latitude, Longitude) duplikat!"
    assert (area_df["Area"] > 0).all(), "Terdapat nilai Area <= 0!"

    # Simpan ke-5 tabel individual bersih (5.384 sel daratan murni) ke data_preprocessing/
    area_df.to_csv(OUT_DIR / "Area_km_jakarta.csv", index=False)
    lc_df.to_csv(OUT_DIR / "LC_km_jakarta.csv", index=False)
    lst_df.to_csv(OUT_DIR / "LST_km_jakarta.csv", index=False)
    pop_df.to_csv(OUT_DIR / "Pop_km_jakarta.csv", index=False)
    evi_df.to_csv(OUT_DIR / "EVI_km_global_jakarta.csv", index=False)

    # 5. Proyeksi koordinat WGS84 (EPSG:4326) -> UTM Zone 48S (EPSG:32748, satuan meter)
    transformer = Transformer.from_crs("EPSG:4326", "EPSG:32748", always_xy=True)
    utm_x, utm_y = transformer.transform(
        evi_df["Longitude"].to_numpy(),
        evi_df["Latitude"].to_numpy(),
    )

    # 6. Bentuk dataset gabungan siap pemodelan (3 prediktor + target observasi asli + koordinat UTM)
    merged = lc_df[["system:index", "Cntry_ISO", "Cntry_name", "eFUA_ID", "eFUA_name", "fid"]].copy()
    merged["OID_"] = evi_df["OID_"]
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

    # Variabel target Y murni dari observasi satelit (tanpa interpolasi / mean)
    merged["LST_day_summer"] = lst_df["LST_day_summer"]
    merged["LST_night_summer"] = lst_df["LST_night_summer"]

    # Validasi akhir rentang nilai dan ketiadaan sel berprediktor nol semua
    assert merged.notna().all().all(), "Terdapat nilai NaN pada dataset gabungan!"
    assert ((merged["tree_pct"] >= 0) & (merged["tree_pct"] <= 100)).all(), "tree_pct di luar [0, 100]!"
    assert ((merged["built_pct"] >= 0) & (merged["built_pct"] <= 100)).all(), "built_pct di luar [0, 100]!"
    assert ((merged["tree_pct"] + merged["built_pct"]) <= 100.0001).all(), "tree_pct + built_pct > 100%!"
    assert (merged["Landscan_pop"] >= 0).all(), "Landscan_pop bernilai negatif!"
    all_zero_count = int(
        ((merged["tree_pct"] == 0) & (merged["built_pct"] == 0) & (merged["Landscan_pop"] == 0)).sum()
    )
    assert all_zero_count == 0, f"Masih ada {all_zero_count} sel dengan X1=0, X2=0, X3=0!"

    master_path = OUT_DIR / "jakarta_lst_ready.csv"
    merged.to_csv(master_path, index=False)

    print(f"Total sel awal Jakarta (4897)      : {n_initial:,}")
    print(f"Sel permukaan perairan dihapus     : {n_water_removed:,}")
    print(f"Total sel permukaan daratan bersih : {len(merged):,}")
    print(f"Sel dengan X1=0, X2=0, dan X3=0    : {all_zero_count}")
    print("\nRingkasan statistik variabel pemodelan (observasi asli tanpa imputasi):")
    print(merged[["LST_day_summer", "tree_pct", "built_pct", "Landscan_pop"]].describe().T.round(4).to_string())
    print(f"\nSeluruh file bersih berhasil disimpan di: {OUT_DIR}")


if __name__ == "__main__":
    main()
