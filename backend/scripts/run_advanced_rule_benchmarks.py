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
from app.repositories.dataset_repository import list_all_datasets
from app.repositories.mining_repository import list_mining_models
from app.schemas.mining_schemas import RunMiningRequest
from app.services.csv_detection_service import detect_threats_in_uploaded_csv
from app.services.evaluation_service import evaluate_mining_model_on_test_split
from app.services.fpgrowth_mining_service import execute_mining_pipeline_for_dataset
from app.services.kfold_validation_service import (
    run_stratified_kfold_validation_for_model,
)

ENHANCED_SOC_FEATURES: list[str] = [
    "protocol",
    "dst_port",
    "duration",
    "packets_rate",
    "bytes_rate",
    "payload_bytes_mean",
    "fwd_init_win_bytes",
    "bwd_init_win_bytes",
    "bwd_packets_count",
    "fwd_avg_segment_size",
    "syn_flag_counts",
    "rst_flag_counts",
    "psh_flag_percentage_in_total",
    "packets_IAT_mean",
    "handshake_state",
]


def run_package1_and_package2_benchmarks() -> None:
    initialize_database_tables()
    session = SessionLocal()
    try:
        datasets = list_all_datasets(session)
        if not datasets:
            raise RuntimeError("No dataset found in PostgreSQL.")
        dataset = datasets[0]

        available = {f["name"] for f in dataset.feature_statistics.get("features", [])}
        chosen_features = [f for f in ENHANCED_SOC_FEATURES if f in available]
        existing = {m.name: m for m in list_mining_models(session)}

        # Package 1: Pure Association Rules (Supervised Tree + Class-Balanced + CBA Pruning + CMAR Voting)
        p1_name = "FP-Growth + CBA/CMAR — Thuần luật tối ưu (55 luật)"
        if p1_name not in existing:
            print(f"[Package 1] Mining '{p1_name}'...", flush=True)
            req_p1 = RunMiningRequest(
                dataset_id=dataset.id,
                model_name=p1_name,
                algorithm=AlgorithmType.MLXTEND_FPGROWTH,
                preset=MiningPreset.BALANCED,
                selected_features=chosen_features,
                discretization_method=DiscretizationMethod.SUPERVISED_TREE,
                bin_count=5,
                train_ratio=0.7,
                random_seed=42,
                min_support=0.015,
                min_confidence=0.55,
                min_lift=1.2,
                max_rule_length=4,
                include_benign_rules=True,
                class_balanced_mining=True,
                enable_cba_pruning=True,
                hierarchical_two_stage=False,
            )
            _, p1_model = execute_mining_pipeline_for_dataset(session, dataset, req_p1)
            print(
                f"   -> Model #{p1_model.id}: {p1_model.rule_count} pruned rules, "
                f"max_lift={p1_model.max_lift:.2f}x, duration={p1_model.mining_duration_seconds}s",
                flush=True,
            )

            ev_p1 = evaluate_mining_model_on_test_split(
                session=session,
                model=p1_model,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                include_baselines=True,
                enable_ml_fallback=False,
            )
            print(
                f"   -> Pure CMAR Eval #{ev_p1.id}: Acc={ev_p1.accuracy:.2%}, Prec={ev_p1.precision:.2%}, "
                f"Rec={ev_p1.recall:.2%}, AttackF1={ev_p1.f1_score:.2%}, "
                f"MacroF1={ev_p1.macro_f1:.2%}, FPR={ev_p1.false_positive_rate:.2%}, Cov={ev_p1.coverage:.2%}",
                flush=True,
            )

            kf_p1 = run_stratified_kfold_validation_for_model(
                session=session,
                dataset=dataset,
                model=p1_model,
                n_splits=5,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                enable_ml_fallback=False,
            )
            print(
                f"   -> Pure CMAR 5-Fold #{kf_p1.id}: Acc={kf_p1.mean_accuracy:.2%}±{kf_p1.std_accuracy:.2%}, "
                f"AttackF1={kf_p1.mean_f1_score:.2%}±{kf_p1.std_f1_score:.2%}, "
                f"MacroF1={kf_p1.mean_macro_f1:.2%}±{kf_p1.std_macro_f1:.2%}, Cov={kf_p1.mean_coverage:.2%}",
                flush=True,
            )
        else:
            p1_model = existing[p1_name]

        # Package 2: Two-Stage Hierarchical Mining + Hybrid SOC ML Fallback
        p2_name = "Hybrid SOC 2 tầng — Khuyên dùng (47 luật + ML Fallback)"
        if p2_name not in existing:
            print(f"[Package 2] Mining '{p2_name}'...", flush=True)
            req_p2 = RunMiningRequest(
                dataset_id=dataset.id,
                model_name=p2_name,
                algorithm=AlgorithmType.MLXTEND_FPGROWTH,
                preset=MiningPreset.BALANCED,
                selected_features=chosen_features,
                discretization_method=DiscretizationMethod.SUPERVISED_TREE,
                bin_count=5,
                train_ratio=0.7,
                random_seed=42,
                min_support=0.015,
                min_confidence=0.55,
                min_lift=1.2,
                max_rule_length=4,
                include_benign_rules=True,
                class_balanced_mining=False,
                enable_cba_pruning=True,
                hierarchical_two_stage=True,
            )
            _, p2_model = execute_mining_pipeline_for_dataset(session, dataset, req_p2)
            print(
                f"   -> Model #{p2_model.id}: {p2_model.rule_count} 2-stage rules, "
                f"max_lift={p2_model.max_lift:.2f}x, duration={p2_model.mining_duration_seconds}s",
                flush=True,
            )

            ev_p2_pure = evaluate_mining_model_on_test_split(
                session=session,
                model=p2_model,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                include_baselines=True,
                enable_ml_fallback=False,
            )
            print(
                f"   -> Two-Stage Pure Eval #{ev_p2_pure.id}: Acc={ev_p2_pure.accuracy:.2%}, "
                f"AttackF1={ev_p2_pure.f1_score:.2%}, MacroF1={ev_p2_pure.macro_f1:.2%}, "
                f"FPR={ev_p2_pure.false_positive_rate:.2%}, Cov={ev_p2_pure.coverage:.2%}",
                flush=True,
            )

            ev_p2_hybrid = evaluate_mining_model_on_test_split(
                session=session,
                model=p2_model,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                include_baselines=True,
                enable_ml_fallback=True,
            )
            vb = ev_p2_hybrid.verdict_breakdown
            print(
                f"   -> Hybrid SOC Eval #{ev_p2_hybrid.id}: Acc={ev_p2_hybrid.accuracy:.2%}, "
                f"Prec={ev_p2_hybrid.precision:.2%}, Rec={ev_p2_hybrid.recall:.2%}, "
                f"AttackF1={ev_p2_hybrid.f1_score:.2%}, MacroF1={ev_p2_hybrid.macro_f1:.2%}, "
                f"FPR={ev_p2_hybrid.false_positive_rate:.2%}, Cov={ev_p2_hybrid.coverage:.2%} "
                f"(rules={vb.get('rule_covered')}, ml_fallback={vb.get('ml_fallback')})",
                flush=True,
            )

            kf_p2 = run_stratified_kfold_validation_for_model(
                session=session,
                dataset=dataset,
                model=p2_model,
                n_splits=5,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                enable_ml_fallback=True,
            )
            print(
                f"   -> Hybrid SOC 5-Fold #{kf_p2.id}: Acc={kf_p2.mean_accuracy:.2%}±{kf_p2.std_accuracy:.2%}, "
                f"AttackF1={kf_p2.mean_f1_score:.2%}±{kf_p2.std_f1_score:.2%}, "
                f"MacroF1={kf_p2.mean_macro_f1:.2%}±{kf_p2.std_macro_f1:.2%}, "
                f"FPR={kf_p2.mean_fpr:.2%}, Cov={kf_p2.mean_coverage:.2%}",
                flush=True,
            )

            # Real unseen CSV detection using Hybrid SOC mode
            test_df = pl.read_parquet(Path(p2_model.test_split_path))
            sample_df = test_df.sample(n=min(1200, test_df.height), seed=77, shuffle=True)
            keep_cols = list(
                dict.fromkeys(
                    [
                        c
                        for c in ["flow_id", "timestamp", "src_ip", "dst_ip", *p2_model.selected_features]
                        if c in sample_df.columns
                    ]
                )
            )
            csv_bytes = sample_df.select(keep_cols).write_csv().encode("utf-8")
            det = detect_threats_in_uploaded_csv(
                session=session,
                model=p2_model,
                original_filename="ids2018_hybrid_soc_capture_1200.csv",
                file_bytes=csv_bytes,
                conflict_strategy=ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING,
                enable_ml_fallback=True,
            )
            print(
                f"   -> Hybrid CSV Detection #{det.id}: total={det.total_flows}, "
                f"suspicious={det.suspicious_flows}, normal={det.normal_flows}, uncovered={det.uncovered_flows}",
                flush=True,
            )
    finally:
        session.close()


if __name__ == "__main__":
    run_package1_and_package2_benchmarks()
