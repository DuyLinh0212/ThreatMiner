import sys
from pathlib import Path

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
from app.repositories.evaluation_repository import list_kfold_validation_records
from app.repositories.mining_repository import list_mining_models
from app.schemas.mining_schemas import RunMiningRequest
from app.services.evaluation_service import evaluate_mining_model_on_test_split
from app.services.fpgrowth_mining_service import execute_mining_pipeline_for_dataset
from app.services.kfold_validation_service import (
    run_stratified_kfold_validation_for_model,
)


def run_apriori_and_kfold_benchmark() -> None:
    initialize_database_tables()
    session = SessionLocal()
    try:
        datasets = list_all_datasets(session)
        if not datasets:
            raise RuntimeError("No dataset found in PostgreSQL.")
        dataset = datasets[0]

        existing_names = {m.name for m in list_mining_models(session)}
        selectable = [f["name"] for f in dataset.feature_statistics.get("features", [])]
        chosen_features = [f for f in DEFAULT_RECOMMENDED_FEATURES if f in set(selectable)]

        experiments = [
            (
                "Apriori (Python) — Toàn cục (Đối chứng FP-Growth)",
                AlgorithmType.MLXTEND_APRIORI,
                False,
                0.015,
                0.65,
                1.2,
                4,
            ),
            (
                "Apriori (Python) — Cân bằng lớp hiếm (3 khoảng)",
                AlgorithmType.MLXTEND_APRIORI,
                True,
                0.015,
                0.60,
                1.2,
                4,
            ),
            (
                "FP-Growth (Python) — Cân bằng lớp hiếm (3 khoảng)",
                AlgorithmType.MLXTEND_FPGROWTH,
                True,
                0.015,
                0.60,
                1.2,
                4,
            ),
        ]

        created_by_name = {m.name: m for m in list_mining_models(session)}
        for name, algo, balanced, supp, conf, lift, max_len in experiments:
            if name in existing_names:
                print(f"[Experiment] '{name}' already exists, skipping mining.", flush=True)
                continue

            print(
                f"[Experiment] Mining '{name}' ({algo.value}, class_balanced={balanced})...",
                flush=True,
            )
            req = RunMiningRequest(
                dataset_id=dataset.id,
                model_name=name,
                algorithm=algo,
                preset=MiningPreset.BALANCED,
                selected_features=chosen_features,
                discretization_method=DiscretizationMethod.QUANTILE,
                bin_count=3,
                train_ratio=0.7,
                random_seed=42,
                min_support=supp,
                min_confidence=conf,
                min_lift=lift,
                max_rule_length=max_len,
                include_benign_rules=True,
                class_balanced_mining=balanced,
            )
            _, model = execute_mining_pipeline_for_dataset(session, dataset, req)
            created_by_name[name] = model
            print(
                f"   -> Model #{model.id}: {model.rule_count} rules, "
                f"max_lift={model.max_lift:.2f}x, duration={model.mining_duration_seconds}s",
                flush=True,
            )

            ev = evaluate_mining_model_on_test_split(
                session=session,
                model=model,
                conflict_strategy=ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT,
                include_baselines=True,
            )
            print(
                f"   -> Eval #{ev.id}: Acc={ev.accuracy:.2%}, Prec={ev.precision:.2%}, "
                f"Rec={ev.recall:.2%}, AttackF1={ev.f1_score:.2%}, "
                f"MacroF1={ev.macro_f1:.2%}, FPR={ev.false_positive_rate:.2%}, Cov={ev.coverage:.2%}",
                flush=True,
            )

        existing_kf_models = {k.mining_model_id for k in list_kfold_validation_records(session)}
        for target_name in [
            "FP-Growth (Spark) — Cân bằng (Mặc định)",
            "Apriori (Python) — Cân bằng lớp hiếm (3 khoảng)",
            "FP-Growth (Python) — Cân bằng lớp hiếm (3 khoảng)",
        ]:
            model = created_by_name.get(target_name)
            if not model or model.id in existing_kf_models:
                continue
            print(f"[K-Fold] Running Stratified 5-Fold CV for '{model.name}'...", flush=True)
            kf = run_stratified_kfold_validation_for_model(
                session=session,
                dataset=dataset,
                model=model,
                n_splits=5,
                conflict_strategy=ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT,
            )
            print(
                f"   -> 5-Fold #{kf.id}: Acc={kf.mean_accuracy:.2%}±{kf.std_accuracy:.2%}, "
                f"AttackF1={kf.mean_f1_score:.2%}±{kf.std_f1_score:.2%}, "
                f"MacroF1={kf.mean_macro_f1:.2%}±{kf.std_macro_f1:.2%}, "
                f"Cov={kf.mean_coverage:.2%}±{kf.std_coverage:.2%} ({kf.duration_seconds}s)",
                flush=True,
            )
    finally:
        session.close()


if __name__ == "__main__":
    run_apriori_and_kfold_benchmark()
