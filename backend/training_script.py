"""CLI: Train the suicides prediction model and persist artifacts.

The DEFAULT pipeline reproduces the notebook's exact machine-learning steps
(global label-encoding, global IQR outlier removal, 80/20 split, RandomForest
with the notebook hyperparameters) and persists the trained model + fitted
preprocessor to ``backend/artifacts/``.

Run from the project root:

    python -m backend.training_script                # notebook-exact + save
    python -m backend.training_script --dry-run      # compute metrics, no save
    python -m backend.training_script --leakage-free # corrected variant (no save)
    python -m backend.training_script --parity       # parity run, no save
"""

from __future__ import annotations

import argparse
import json
import sys
from datetime import datetime, timezone
from pathlib import Path

from .src.config import get_settings
from .src.ml_services import (
    run_notebook_parity_pipeline,
    run_notebook_pipeline_and_save,
    run_production_pipeline,
)


def _print_result(name: str, result, save_path: Path | None) -> None:
    cleaned_rows = getattr(result, "cleaned_rows", getattr(result, "dataset_rows", None))
    post_iqr_rows = getattr(result, "post_iqr_rows", None)
    print("\n" + "=" * 68)
    print(f"  {name}")
    print("=" * 68)
    if cleaned_rows is not None:
        print(f"  cleaned rows : {int(cleaned_rows):>8d}")
    if post_iqr_rows is not None:
        print(f"  post-IQR rows: {post_iqr_rows:>8d}")
    print(f"  train rows   : {result.train_rows:>8d}")
    print(f"  test rows    : {result.test_rows:>8d}")
    print("-" * 40)
    print("  Train metrics:")
    for k, v in result.train_metrics.to_dict().items():
        print(f"    {k:<20s}: {v}")
    print("-" * 40)
    print("  Test metrics:")
    for k, v in result.test_metrics.to_dict().items():
        print(f"    {k:<20s}: {v}")
    print("-" * 40)
    print("  Feature importance (top 5):")
    top5 = result.importances.head(5)
    for f, imp in top5.items():
        print(f"    {f:<20s}: {imp:.4f}")
    if save_path:
        print(f"\n  Artifacts saved under : {save_path}")
    else:
        print("\n  (dry-run: nothing persisted)")
    print("=" * 68)


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(
        description="Train the India-suicides RandomForest and save artifacts."
    )
    parser.add_argument(
        "--parity",
        action="store_true",
        help="Run the notebook-parity (leaking) pipeline and compare metrics.",
    )
    parser.add_argument(
        "--leakage-free",
        action="store_true",
        help="Train the corrected, leakage-free variant (no artifacts saved).",
    )
    parser.add_argument(
        "--dry-run",
        action="store_true",
        help="Compute and print metrics, but do NOT save artifacts.",
    )
    parser.add_argument(
        "--metrics-json",
        type=Path,
        default=None,
        help="Optional path to write JSON summary of metrics + importances.",
    )
    parser.add_argument(
        "--causes",
        action="store_true",
        help="Build the extended causes dataset and train the causes RF model.",
    )
    args = parser.parse_args(argv)

    settings = get_settings()

    if args.causes:
        from .src.ml_services.causes_data import build_causes_dataset
        from .src.ml_services.causes_model import train_causes_model

        print(f"[{datetime.now(timezone.utc).isoformat()}] Building causes dataset.")
        build_res = build_causes_dataset(settings=settings, persist=True)
        print(
            f"  merged rows  : {len(build_res.dataframe):>8d} "
            f"(legacy {build_res.legacy_rows} + NCRB {build_res.ncrb_rows})"
        )
        print(
            f"  years        : {build_res.legacy_years} & {build_res.ncrb_years} "
            f"(gap 2013-2017) | states: {len(build_res.states)} | causes: {len(build_res.causes)}"
        )
        print("  saved to     :", settings.causes_extended_csv_path)

        print(f"[{datetime.now(timezone.utc).isoformat()}] Training causes RF.")
        tr = train_causes_model(settings=settings, persist=True)
        _print_result("EXTENDED CAUSES RF (artifacts persisted)", tr, save_path=settings.artifacts_dir)
        if args.metrics_json:
            args.metrics_json.write_text(
                json.dumps(
                    {
                        "mode": "causes",
                        "train_metrics": tr.train_metrics.to_dict(),
                        "test_metrics": tr.test_metrics.to_dict(),
                        "importances": {
                            str(k): round(float(v), 6) for k, v in tr.importances.items()
                        },
                        "row_counts": {
                            "dataset": tr.dataset_rows,
                            "train": tr.train_rows,
                            "test": tr.test_rows,
                        },
                        "years": list(tr.years),
                    },
                    indent=2,
                )
            )
        return 0

    print(f"[{datetime.now(timezone.utc).isoformat()}] Starting training run.")
    print(f"  CSV     : {settings.suicides_raw_csv_path}")
    print(f"  Artifact: {settings.model_artifact_path}")

    try:
        if args.parity:
            res = run_notebook_parity_pipeline(settings=settings)
            _print_result(
                "NOTEBOOK-PARITY PIPELINE (no save — for regression tests only)",
                res,
                save_path=None,
            )
            # Still allow save_json
            if args.metrics_json:
                args.metrics_json.write_text(
                    json.dumps(
                        {
                            "mode": "parity",
                            "train_metrics": res.train_metrics.to_dict(),
                            "test_metrics": res.test_metrics.to_dict(),
                            "importances": {
                                str(k): round(float(v), 6)
                                for k, v in res.importances.items()
                            },
                            "row_counts": {
                                "cleaned": res.cleaned_rows,
                                "post_iqr": res.post_iqr_rows,
                                "train": res.train_rows,
                                "test": res.test_rows,
                            },
                        },
                        indent=2,
                    )
                )
            return 0

        if args.leakage_free:
            res = run_production_pipeline(settings=settings, save_artifacts=False)
            _print_result(
                "LEAKAGE-FREE PIPELINE (no save)",
                res,
                save_path=None,
            )
            if args.metrics_json:
                args.metrics_json.write_text(
                    json.dumps(
                        {
                            "mode": "leakage_free",
                            "train_metrics": res.train_metrics.to_dict(),
                            "test_metrics": res.test_metrics.to_dict(),
                            "importances": {
                                str(k): round(float(v), 6)
                                for k, v in res.importances.items()
                            },
                            "row_counts": {
                                "cleaned": res.cleaned_rows,
                                "post_iqr": res.post_iqr_rows,
                                "train": res.train_rows,
                                "test": res.test_rows,
                            },
                        },
                        indent=2,
                    )
                )
            return 0

        if args.dry_run:
            res = run_notebook_parity_pipeline(settings=settings)
            _print_result(
                "NOTEBOOK-EXACT PIPELINE (dry-run — nothing persisted)",
                res,
                save_path=None,
            )
            if args.metrics_json:
                args.metrics_json.write_text(
                    json.dumps(
                        {
                            "mode": "notebook_exact_dry_run",
                            "train_metrics": res.train_metrics.to_dict(),
                            "test_metrics": res.test_metrics.to_dict(),
                            "importances": {
                                str(k): round(float(v), 6)
                                for k, v in res.importances.items()
                            },
                            "row_counts": {
                                "cleaned": res.cleaned_rows,
                                "post_iqr": res.post_iqr_rows,
                                "train": res.train_rows,
                                "test": res.test_rows,
                            },
                        },
                        indent=2,
                    )
                )
            return 0

        res = run_notebook_pipeline_and_save(settings=settings)
        _print_result(
            "NOTEBOOK-EXACT PIPELINE (artifacts persisted)",
            res,
            save_path=settings.artifacts_dir,
        )
        if args.metrics_json:
            args.metrics_json.write_text(
                json.dumps(
                    {
                        "mode": "notebook_exact",
                        "train_metrics": res.train_metrics.to_dict(),
                        "test_metrics": res.test_metrics.to_dict(),
                        "importances": {
                            str(k): round(float(v), 6)
                            for k, v in res.importances.items()
                        },
                        "hyperparameters": {
                            "n_estimators": settings.rf_n_estimators,
                            "max_depth": settings.rf_max_depth,
                            "min_samples_split": settings.rf_min_samples_split,
                            "min_samples_leaf": settings.rf_min_samples_leaf,
                            "random_state": settings.rf_random_state,
                        },
                        "row_counts": {
                            "cleaned": res.cleaned_rows,
                            "post_iqr": res.post_iqr_rows,
                            "train": res.train_rows,
                            "test": res.test_rows,
                        },
                    },
                    indent=2,
                )
            )
        return 0
    except FileNotFoundError as e:
        print(f"[ERROR] {e}", file=sys.stderr)
        print(
            f"Place the raw CSV at {settings.suicides_raw_csv_path} or set "
            "SUICIDES_CSV_NAME in backend/.env",
            file=sys.stderr,
        )
        return 2


if __name__ == "__main__":
    raise SystemExit(main())
