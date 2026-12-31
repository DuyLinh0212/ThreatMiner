import sys
from pathlib import Path
import polars as pl

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import SessionLocal, initialize_database_tables
from app.core.enums import (
    AlgorithmType,
    ConflictResolutionStrategy,
    DiscretizationMethod,
    MiningPreset,
)
from app.core.feature_catalog import DEFAULT_RECOMMENDED_FEATURES
from app.repositories.dataset_repository import list_all_datasets
from app.repositories.mining_repository import list_mining_models
from app.schemas.mining_schemas import RunMiningRequest
from app.services.csv_detection_service import detect_threats_in_uploaded_csv
from app.services.evaluation_service import evaluate_mining_model_on_test_split
from app.services.fpgrowth_mining_service import execute_mining_pipeline_for_dataset
from app.services.spark_session_manager import stop_active_spark_session


def seed_real_models_and_evaluations() -> None:
    initialize_database_tables()
    session = SessionLocal()
    try:
        datasets = list_all_datasets(session)
        if not datasets:
            raise RuntimeError("No dataset profiled in PostgreSQL. Run download_dataset.py first.")
        dataset = datasets[0]

        existing_models = list_mining_models(session)
        if existing_models:
            print(f"[Seed] Found {len(existing_models)} existing models. Skipping duplicate seed.")
            return

        selectable = [f["name"] for f in dataset.feature_statistics.get("features", [])]
        chosen_features = [f for f in DEFAULT_RECOMMENDED_FEATURES if f in set(selectable)]

        preset_runs = [
            (
                "FP-Growth (Spark) — Cân bằng (Mặc định)",
                MiningPreset.BALANCED,
                AlgorithmType.SPARK_FPGROWTH,
                DiscretizationMethod.QUANTILE,
                0.015,
                0.65,
                1.2,
                4,
            ),
            (
                "FP-Growth (Spark) — Chặt chẽ (Ít luật phổ biến)",
                MiningPreset.CONSERVATIVE,
                AlgorithmType.SPARK_FPGROWTH,
                DiscretizationMethod.QUANTILE,
                0.03,
                0.80,
                1.5,
                3,
            ),
            (
                "FP-Growth (Spark) — Mở rộng (Chia đều Equal Width)",
                MiningPreset.EXPLORATORY,
                AlgorithmType.SPARK_FPGROWTH,
                DiscretizationMethod.EQUAL_WIDTH,
                0.008,
                0.55,
                1.1,
                4,
            ),
        ]

        created_models = []
        for name, preset, algo, disc, supp, conf, lift, max_len in preset_runs:
            print(f"[Seed] Mining model '{name}' via {algo.value}...", flush=True)
            req = RunMiningRequest(
                dataset_id=dataset.id,
                model_name=name,
                algorithm=algo,
                preset=preset,
                selected_features=chosen_features,
                discretization_method=disc,
                bin_count=3,
                train_ratio=0.7,
                random_seed=42,
                min_support=supp,
                min_confidence=conf,
                min_lift=lift,
                max_rule_length=max_len,
                include_benign_rules=True,
            )
            _, model = execute_mining_pipeline_for_dataset(session, dataset, req)
            created_models.append(model)
            print(
                f"   -> Saved model #{model.id}: {model.rule_count} rules "
                f"(max lift={model.max_lift:.2f}, duration={model.mining_duration_seconds}s)",
                flush=True,
            )

            print(f"[Seed] Evaluating model #{model.id} on held-out 30% test split...", flush=True)
            ev = evaluate_mining_model_on_test_split(
                session=session,
                model=model,
                conflict_strategy=ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT,
                include_baselines=True,
            )
            print(
                f"   -> Evaluation #{ev.id}: Acc={ev.accuracy:.2%}, F1={ev.f1_score:.2%}, "
                f"Macro-F1={ev.macro_f1:.2%}, Coverage={ev.coverage:.2%}, FPR={ev.false_positive_rate:.2%}",
                flush=True,
            )

        primary_model = created_models[0]
        test_df = pl.read_parquet(Path(primary_model.test_split_path))
        sample_df = test_df.sample(n=min(1200, test_df.height), seed=99, shuffle=True)
        keep_cols = list(
            dict.fromkeys(
                [
                    c
                    for c in ["flow_id", "timestamp", "src_ip", "dst_ip", *primary_model.selected_features]
                    if c in sample_df.columns
                ]
            )
        )
        unlabeled_csv_bytes = sample_df.select(keep_cols).write_csv().encode("utf-8")
        upload_job = detect_threats_in_uploaded_csv(
            session=session,
            model=primary_model,
            original_filename="ids2018_unseen_capture_1200.csv",
            file_bytes=unlabeled_csv_bytes,
            conflict_strategy=ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT,
        )
        print(
            f"[Seed] Sample CSV Detection #{upload_job.id}: total={upload_job.total_flows}, "
            f"suspicious={upload_job.suspicious_flows}, normal={upload_job.normal_flows}, "
            f"uncovered={upload_job.uncovered_flows}",
            flush=True,
        )
    finally:
        session.close()
        stop_active_spark_session()


if __name__ == "__main__":
    seed_real_models_and_evaluations()
