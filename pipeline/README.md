# Pipeline Modular LST Jakarta (`eFUA_ID = 4897`)

Direktori `pipeline/` berisi pecahan modular dari notebook [`pipeline_gwr_dt_knn_lst_jakarta.ipynb`](../pipeline_gwr_dt_knn_lst_jakarta.ipynb), di mana setiap tahapan analisis dipecah menjadi satu file Python (`.py`) yang dapat dijalankan secara terpisah maupun berurutan.

## Fungsi per File `.py`

1. **`__init__.py`**  
   Penanda bahwa folder `pipeline/` adalah *Python package* agar setiap skrip bisa dijalankan baik secara langsung (`python pipeline/stepX_*.py`) maupun sebagai modul (`python -m pipeline.stepX_*`).

2. **`config.py`**  
   Konfigurasi dan utilitas bersama untuk seluruh tahap:
   - Mengatur konstanta global (`RANDOM_STATE = 42`, `N_BLOCKS = 5`, `EFUA_ID = 4897`, `EXPECTED_CELLS = 5604`, CRS `EPSG:4326` & `EPSG:32748`, serta direktori output `pipeline_outputs/`).
   - Mengatur *backend* Matplotlib (`Agg`) agar grafik langsung tersimpan ke file tanpa memblokir eksekusi terminal.
   - Menyediakan fungsi bantu: `resolve_data_dir()`, `ensure_output_dirs()`, `setup_plotting()`, `save_gdf_as_csv()`, `load_gdf_from_csv()`, dan `print_table()`.

3. **`step1_data_preparation.py`** *(Step 1 — Persiapan & Pembersihan Data)*  
   - **Proses**: Membaca `LC_km.csv`, `LST_km.csv`, `Area_km.csv`, dan `EVI_km_global.csv` secara bertahap (*chunked reading*) khusus untuk Jakarta (`eFUA_ID == 4897`), menggabungkan dan memvalidasi integritas 5.604 sel grid, memproyeksikan koordinat ke UTM Zone 48S (`EPSG:32748`), menghitung `tree_pct` ($X_1$) dan `built_pct` ($X_2$), mengimputasi 220 nilai kosong `LST_day_summer` dengan *mean*, serta memeriksa 130 sel dengan $X_1 = 0$ dan $X_2 = 0$.
   - **Input**: Dataset CSV di `Dataset/`, `Data/R/`, atau `Dataset/R/`.
   - **Output**:
     - `pipeline_outputs/data/jakarta_clean.csv`
     - `pipeline_outputs/tables/step1_cleaning_log.csv`
     - `pipeline_outputs/tables/step1_zero_cover_cells.csv`

4. **`step2_eda.py`** *(Step 2 — Exploratory Data Analysis)*  
   - **Proses**:
     - **2a**: Memetakan distribusi spasial $Y$ (`LST_day_summer`), $X_1$ (`tree_pct`), dan $X_2$ (`built_pct`).
     - **2b**: Menghitung statistik deskriptif, membuat histogram + KDE, serta menguji korelasi global Pearson & Spearman.
     - **2c**: Menghitung kolinearitas lokal antara $X_1$ dan $X_2$ pada 50 tetangga terdekat (`libpysal` + `cKDTree`) beserta peta sel dengan $|r| \ge 0.80$.
   - **Input**: `pipeline_outputs/data/jakarta_clean.csv`
   - **Output**:
     - `pipeline_outputs/data/jakarta_eda.csv`
     - `pipeline_outputs/tables/step2b_descriptive_stats.csv`, `step2b_global_correlations.csv`, `step2c_local_collinearity_summary.csv`
     - `pipeline_outputs/figures/step2a_spatial_distribution.png`, `step2b_distributions.png`, `step2c_local_collinearity_50nn.png`

5. **`step3_spatial_blocks.py`** *(Step 3 — Pembentukan Blok Spasial)*  
   - **Proses**: Mengelompokkan 5.604 sel grid menjadi 5 blok geografis menggunakan `KMeans` pada koordinat UTM `(utm_x, utm_y)` untuk *Spatial Cross-Validation*.
   - **Input**: `pipeline_outputs/data/jakarta_clean.csv`
   - **Output**:
     - `pipeline_outputs/data/jakarta_spatial_blocks.csv`
     - `pipeline_outputs/tables/step3_block_summary.csv`
     - `pipeline_outputs/figures/step3_spatial_blocks.png`

6. **`step4_model_training.py`** *(Step 4 — Pelatihan Model & Hyperparameter Tuning)*  
   - **Proses**: Menjalankan `GroupKFold(n_splits=5)` pada 5 blok spasial untuk melatih dan men-tuning 3 model hanya pada data latih:
     - **GWR** (*adaptive bisquare*, pemilihan *bandwidth* via `Sel_BW` dengan kriteria `AICc`).
     - **Decision Tree Regressor** (`GridSearchCV` dengan inner `GroupKFold(n_splits=4)`).
     - **KNN Regressor** (`Pipeline` dengan `StandardScaler` + `GridSearchCV` dengan inner `GroupKFold(n_splits=4)`).
   - **Input**: `pipeline_outputs/data/jakarta_spatial_blocks.csv`
   - **Output**:
     - `pipeline_outputs/data/oof_predictions.csv`
     - `pipeline_outputs/tables/step4_fold_logs.csv`

7. **`step5_evaluation.py`** *(Step 5 — Evaluasi & Perbandingan Kinerja)*  
   - **Proses**: Menghitung MAE dan RMSE per blok uji, rata-rata dan simpangan baku antarblok, MAE/RMSE gabungan (*pooled*), serta jumlah blok terbaik untuk setiap model dari prediksi *out-of-fold*.
   - **Input**: `pipeline_outputs/data/oof_predictions.csv`
   - **Output**:
     - `pipeline_outputs/tables/step5_block_metrics.csv`, `step5_model_summary.csv`
     - `pipeline_outputs/figures/step5_model_comparison.png`

8. **`step6_gwr_local_vs_global.py`** *(Step 6 — Analisis Koefisien Lokal vs. Global)*  
   - **Proses**: Mengkalibrasi ulang GWR pada seluruh 5.604 sel untuk memetakan koefisien lokal ($\beta_1$, $\beta_2$) dan $R^2$ lokal, menjalankan uji variasi spasial **Monte Carlo** (`99` iterasi), serta menghitung diagnostik kolinearitas lokal (*Local VIF* dan *Local Condition Number*).
   - **Input**: `pipeline_outputs/data/jakarta_clean.csv`
   - **Output**:
     - `pipeline_outputs/data/jakarta_gwr_full_results.csv`
     - `pipeline_outputs/tables/step6_gwr_coef_summary.csv`, `step6_monte_carlo.csv`, `step6_collinearity_diag.csv`
     - `pipeline_outputs/figures/step6_gwr_coefficients.png`, `step6_collinearity_diagnostics.png`

9. **`run_all.py`**  
   Skrip orkestrator untuk menjalankan Step 1 sampai Step 6 secara berurutan dalam satu perintah beserta catatan waktu eksekusi tiap tahap.

## Cara Menjalankan

Jalankan seluruh pipeline secara berurutan dari root repositori:

```bash
python pipeline/run_all.py
```

Atau jalankan per tahap secara terpisah (pastikan output dari tahap prasyarat sudah tersedia di `pipeline_outputs/data/`):

```bash
python pipeline/step1_data_preparation.py
python pipeline/step2_eda.py
python pipeline/step3_spatial_blocks.py
python pipeline/step4_model_training.py
python pipeline/step5_evaluation.py
python pipeline/step6_gwr_local_vs_global.py
```

## Struktur Folder Output (`pipeline_outputs/`)

Semua hasil eksekusi otomatis disimpan di folder `pipeline_outputs/` (diabaikan oleh Git melalui `.gitignore`):

```text
pipeline_outputs/
├── data/      # Dataset antara & prediksi (CSV)
├── tables/    # Tabel metrik, ringkasan, dan diagnostik (CSV)
└── figures/   # Grafik dan peta spasial (PNG)
```
