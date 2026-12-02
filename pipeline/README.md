# Pipeline Modular LST Jakarta (`eFUA_ID = 4897`)

Direktori `pipeline/` menjalankan eksperimen pemodelan **GWR**, **Decision Tree**, dan **KNN** langsung dari satu sumber data bersih hasil preprocessing: [`data_preprocessing/jakarta_lst_ready.csv`](../data_preprocessing/jakarta_lst_ready.csv) (**5.384 sel daratan murni**, 100% observasi satelit asli tanpa imputasi).

- **Target ($Y$):** `LST_day_summer` (°C)
- **Prediktor ($X$):** `tree_pct` ($X_1$, %), `built_pct` ($X_2$, %), `pop_density_km2` ($X_3$, jiwa/km²)

## Fungsi per File `.py`

1. **`__init__.py`** — Penanda *Python package*.
2. **`config.py`** — Konstanta global (`EFUA_ID = 4897`, `EXPECTED_CELLS = 5384`, `READY_DATA_PATH`, `TARGET_COL`, `FEATURE_COLS`, `N_BLOCKS = 5`, `RANDOM_STATE = 42`, `UTM_CRS = EPSG:32748`) serta utilitas I/O dan validasi `load_ready_gdf()`.
3. **`step2_eda.py`** — Peta spasial $Y, X_1, X_2, X_3$, statistik deskriptif, histogram + KDE, korelasi global Pearson & Spearman (6 pasangan), dan kolinearitas lokal 50-NN untuk 3 pasangan prediktor.
   - **Output:** `pipeline_outputs/data/jakarta_eda.csv`, 3 tabel CSV, 3 gambar PNG.
4. **`step3_spatial_blocks.py`** — Membagi 5.384 sel menjadi 5 blok geografis menggunakan `KMeans` pada koordinat UTM `(utm_x, utm_y)`.
   - **Output:** `pipeline_outputs/data/jakarta_spatial_blocks.csv`, `step3_block_summary.csv`, `step3_spatial_blocks.png`.
5. **`step4_model_training.py`** — *Nested Spatial CV* (`GroupKFold(5)` outer, `GroupKFold(4)` inner) untuk melatih dan men-tuning GWR (*adaptive bisquare* + `AICc`, standardisasi $X$ per fold), Decision Tree (`GridSearchCV`), dan KNN (`StandardScaler` + `GridSearchCV`).
   - **Output:** `pipeline_outputs/data/oof_predictions.csv`, `step4_fold_logs.csv`.
6. **`step5_evaluation.py`** — Menghitung MAE & RMSE per blok uji, rata-rata/simpangan baku antarblok, MAE/RMSE *pooled*, dan grafik perbandingan model.
   - **Output:** `step5_block_metrics.csv`, `step5_model_summary.csv`, `step5_model_comparison.png`.
7. **`step6_gwr_local_vs_global.py`** — Kalibrasi GWR full data pada $X$ terstandardisasi (*z-score*, Opsi A), peta koefisien lokal ($\beta_1, \beta_2, \beta_3$) & $R^2$ lokal, uji variasi spasial Monte Carlo (`99` iterasi), serta diagnostik Local VIF untuk tiap prediktor dan Local Condition Number.
   - **Output:** `pipeline_outputs/data/jakarta_gwr_full_results.csv`, 3 tabel CSV, 2 gambar PNG.
8. **`run_all.py`** — Menjalankan `step2` sampai `step6` berurutan.

## Cara Menjalankan

```bash
python pipeline/run_all.py
```

Atau per tahap:

```bash
python pipeline/step2_eda.py
python pipeline/step3_spatial_blocks.py
python pipeline/step4_model_training.py
python pipeline/step5_evaluation.py
python pipeline/step6_gwr_local_vs_global.py
```
