"""Run all steps (1 through 6) of the Jakarta LST GWR/DT/KNN pipeline sequentially."""

from pathlib import Path
import sys
import time

if __package__ in (None, ""):
    sys.path.insert(0, str(Path(__file__).resolve().parent))
    import step1_data_preparation
    import step2_eda
    import step3_spatial_blocks
    import step4_model_training
    import step5_evaluation
    import step6_gwr_local_vs_global
else:
    from . import (
        step1_data_preparation,
        step2_eda,
        step3_spatial_blocks,
        step4_model_training,
        step5_evaluation,
        step6_gwr_local_vs_global,
    )


def main() -> None:
    """Execute steps 1 to 6 in order."""
    steps = [
        ("Step 1: Data Preparation & Cleaning", step1_data_preparation.main),
        ("Step 2: Exploratory Data Analysis (EDA)", step2_eda.main),
        ("Step 3: Spatial Blocks (Spatial CV)", step3_spatial_blocks.main),
        ("Step 4: Model Training & Tuning", step4_model_training.main),
        ("Step 5: Evaluation & Comparison", step5_evaluation.main),
        ("Step 6: GWR Local vs. Global Analysis", step6_gwr_local_vs_global.main),
    ]

    total_start = time.time()
    for title, fn in steps:
        print("\n" + "=" * 72)
        print(title)
        print("=" * 72)
        step_start = time.time()
        fn()
        print(f"--- Finished {title} in {time.time() - step_start:.2f}s ---")

    print("\n" + "=" * 72)
    print(f"Pipeline selesai dalam {time.time() - total_start:.2f}s")
    print("=" * 72)


if __name__ == "__main__":
    main()
