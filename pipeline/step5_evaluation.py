"""Step 5: Evaluasi & Perbandingan Kinerja Model pada Blok Uji Spasial."""

from pathlib import Path
import sys

import matplotlib.pyplot as plt
import pandas as pd
import seaborn as sns
from sklearn.metrics import mean_absolute_error, root_mean_squared_error

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import config
else:
    from . import config


def main() -> tuple[pd.DataFrame, pd.DataFrame]:
    config.ensure_output_dirs()
    config.setup_plotting()

    preds_path = config.DATA_OUT_DIR / "oof_predictions.csv"
    preds = pd.read_csv(preds_path, dtype={"system:index": str})

    model_cols = {
        "GWR": "y_pred_gwr",
        "Decision Tree": "y_pred_dt",
        "KNN": "y_pred_knn",
    }
    assert preds[["y_true", *model_cols.values()]].notna().all().all(), (
        "Found NaN in oof_predictions.csv"
    )

    block_metrics = []
    for block_id, df_b in preds.groupby("spatial_block"):
        row = {"Blok": int(block_id), "N": len(df_b)}
        for name, col in model_cols.items():
            row[f"MAE_{name}"] = mean_absolute_error(df_b["y_true"], df_b[col])
            row[f"RMSE_{name}"] = root_mean_squared_error(df_b["y_true"], df_b[col])
        block_metrics.append(row)

    metrics_df = pd.DataFrame(block_metrics).sort_values("Blok").reset_index(drop=True)
    config.print_table("Metrik Kinerja per Blok Spasial", metrics_df, decimals=4)
    metrics_df.to_csv(config.TABLES_DIR / "step5_block_metrics.csv", index=False)

    summary_rows = []
    mae_cols = [f"MAE_{m}" for m in model_cols]
    rmse_cols = [f"RMSE_{m}" for m in model_cols]
    best_mae_block = metrics_df[mae_cols].idxmin(axis=1).str.replace("MAE_", "")
    best_rmse_block = metrics_df[rmse_cols].idxmin(axis=1).str.replace("RMSE_", "")

    for name, col in model_cols.items():
        summary_rows.append({
            "Model": name,
            "Mean MAE (C)": metrics_df[f"MAE_{name}"].mean(),
            "Std MAE (C)": metrics_df[f"MAE_{name}"].std(ddof=1),
            "Mean RMSE (C)": metrics_df[f"RMSE_{name}"].mean(),
            "Std RMSE (C)": metrics_df[f"RMSE_{name}"].std(ddof=1),
            "Pooled MAE (C)": mean_absolute_error(preds["y_true"], preds[col]),
            "Pooled RMSE (C)": root_mean_squared_error(preds["y_true"], preds[col]),
            "Blok Terbaik (MAE)": int((best_mae_block == name).sum()),
            "Blok Terbaik (RMSE)": int((best_rmse_block == name).sum()),
        })

    summary_df = pd.DataFrame(summary_rows)
    config.print_table("Ringkasan Kinerja Keseluruhan", summary_df, decimals=4)
    summary_df.to_csv(config.TABLES_DIR / "step5_model_summary.csv", index=False)

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8), constrained_layout=True)
    mae_long = metrics_df.melt(
        id_vars="Blok", value_vars=mae_cols, var_name="Model", value_name="MAE (C)"
    )
    mae_long["Model"] = mae_long["Model"].str.replace("MAE_", "")
    rmse_long = metrics_df.melt(
        id_vars="Blok", value_vars=rmse_cols, var_name="Model", value_name="RMSE (C)"
    )
    rmse_long["Model"] = rmse_long["Model"].str.replace("RMSE_", "")

    sns.barplot(data=mae_long, x="Blok", y="MAE (C)", hue="Model", ax=axes[0])
    axes[0].set_title("Perbandingan MAE per Blok Spasial", fontweight="bold")
    sns.barplot(data=rmse_long, x="Blok", y="RMSE (C)", hue="Model", ax=axes[1])
    axes[1].set_title("Perbandingan RMSE per Blok Spasial", fontweight="bold")

    fig_path = config.FIGURES_DIR / "step5_model_comparison.png"
    plt.savefig(fig_path, bbox_inches="tight")
    plt.close(fig)
    print(f"\nSaved figure: {fig_path}")
    return metrics_df, summary_df


if __name__ == "__main__":
    main()
