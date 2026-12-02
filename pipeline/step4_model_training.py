"""Step 4: Pelatihan Model & Hyperparameter Tuning (GWR, Decision Tree, KNN)."""

from pathlib import Path
import sys

import numpy as np
import pandas as pd
from mgwr.gwr import GWR
from mgwr.sel_bw import Sel_BW
from sklearn.model_selection import GridSearchCV, GroupKFold
from sklearn.neighbors import KNeighborsRegressor
from sklearn.pipeline import Pipeline
from sklearn.preprocessing import StandardScaler
from sklearn.tree import DecisionTreeRegressor

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def main() -> pd.DataFrame:
    config.ensure_output_dirs()
    np.random.seed(config.RANDOM_STATE)

    blocks_path = config.DATA_OUT_DIR / "jakarta_spatial_blocks.csv"
    gdf = config.load_gdf_from_csv(blocks_path)

    coords = gdf[["utm_x", "utm_y"]].to_numpy()
    X_feat = gdf[config.FEATURE_COLS].to_numpy()
    y_vec = gdf[config.TARGET_COL].to_numpy()
    groups = gdf["spatial_block"].to_numpy()

    gkf = GroupKFold(n_splits=config.N_BLOCKS)
    inner_cv = GroupKFold(n_splits=config.N_BLOCKS - 1)

    preds = pd.DataFrame(
        {
            "system:index": gdf["system:index"],
            "fid": gdf["fid"],
            "spatial_block": groups,
            "y_true": y_vec,
            "y_pred_gwr": np.nan,
            "y_pred_dt": np.nan,
            "y_pred_knn": np.nan,
        },
        index=gdf.index,
    )

    fold_logs = []

    for fold, (tr_idx, te_idx) in enumerate(gkf.split(X_feat, y_vec, groups=groups)):
        test_block = int(np.unique(groups[te_idx])[0])
        X_tr, X_te = X_feat[tr_idx], X_feat[te_idx]
        y_tr = y_vec[tr_idx]
        coords_tr, coords_te = coords[tr_idx], coords[te_idx]
        groups_tr = groups[tr_idx]

        # Standardize inside each fold so pop_density_km2 scale does not destabilize GWR
        gwr_scaler = StandardScaler()
        X_tr_gwr = gwr_scaler.fit_transform(X_tr)
        X_te_gwr = gwr_scaler.transform(X_te)

        bw_fold = Sel_BW(
            coords_tr,
            y_tr.reshape(-1, 1),
            X_tr_gwr,
            kernel="bisquare",
            fixed=False,
            constant=True,
            n_jobs=1,
        ).search(criterion="AICc")
        gwr_model = GWR(
            coords_tr,
            y_tr.reshape(-1, 1),
            X_tr_gwr,
            bw=bw_fold,
            kernel="bisquare",
            fixed=False,
            constant=True,
            n_jobs=1,
        )
        gwr_fit = gwr_model.fit()
        gwr_pred = gwr_model.predict(
            coords_te,
            X_te_gwr,
            exog_scale=gwr_fit.scale,
            exog_resid=gwr_fit.resid_response,
        ).predictions.ravel()

        dt_search = GridSearchCV(
            DecisionTreeRegressor(random_state=config.RANDOM_STATE),
            param_grid={
                "max_depth": [2, 3, 4, 5, 6, 8, 10, None],
                "min_samples_leaf": [5, 10, 20, 30, 50],
            },
            cv=inner_cv,
            scoring="neg_root_mean_squared_error",
            n_jobs=1,
        )
        dt_search.fit(X_tr, y_tr, groups=groups_tr)
        dt_pred = dt_search.predict(X_te)

        knn_pipe = Pipeline([
            ("scaler", StandardScaler()),
            ("knn", KNeighborsRegressor()),
        ])
        knn_search = GridSearchCV(
            knn_pipe,
            param_grid={
                "knn__n_neighbors": [5, 10, 15, 20, 30, 50, 75, 100],
                "knn__weights": ["uniform", "distance"],
            },
            cv=inner_cv,
            scoring="neg_root_mean_squared_error",
            n_jobs=1,
        )
        knn_search.fit(X_tr, y_tr, groups=groups_tr)
        knn_pred = knn_search.predict(X_te)

        preds.loc[preds.index[te_idx], "y_pred_gwr"] = gwr_pred
        preds.loc[preds.index[te_idx], "y_pred_dt"] = dt_pred
        preds.loc[preds.index[te_idx], "y_pred_knn"] = knn_pred

        fold_logs.append({
            "Fold": fold + 1,
            "Blok Uji": test_block,
            "N Latih": len(tr_idx),
            "N Uji": len(te_idx),
            "GWR BW": float(bw_fold),
            "DT Params": dt_search.best_params_,
            "KNN Params": knn_search.best_params_,
        })

    assert preds[["y_true", "y_pred_gwr", "y_pred_dt", "y_pred_knn"]].notna().all().all(), (
        "Found NaN in out-of-fold predictions"
    )

    fold_logs_df = pd.DataFrame(fold_logs)
    config.print_table("Log Pelatihan & Tuning per Fold", fold_logs_df, decimals=None)

    preds_path = config.DATA_OUT_DIR / "oof_predictions.csv"
    preds.to_csv(preds_path, index=False)
    fold_logs_df.to_csv(config.TABLES_DIR / "step4_fold_logs.csv", index=False)
    print(f"\nSaved OOF predictions: {preds_path}")
    return preds


if __name__ == "__main__":
    main()
