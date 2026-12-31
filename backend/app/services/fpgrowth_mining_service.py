from datetime import datetime, timezone
from pathlib import Path
import time
import pandas as pd
import polars as pl
from mlxtend.frequent_patterns import apriori as mlxtend_apriori
from mlxtend.frequent_patterns import association_rules as mlxtend_association_rules
from mlxtend.frequent_patterns import fpgrowth as mlxtend_fpgrowth
from mlxtend.preprocessing import TransactionEncoder
from pyspark.ml.fpm import FPGrowth as SparkFPGrowth
from pyspark.sql.types import ArrayType, StringType, StructField, StructType
from sqlalchemy.orm import Session

from app.core.config import settings
from app.core.enums import AlgorithmType, JobStatus
from app.core.feature_catalog import is_benign_label
from app.models.entities import DatasetRecord, MiningJobRecord, MiningModelRecord
from app.repositories.mining_repository import (
    count_models_by_dataset,
    create_mining_job_record,
    save_mining_model_with_rules,
    update_mining_job_record,
)
from app.schemas.mining_schemas import RunMiningRequest
from app.services.cba_pruner_service import prune_rules_with_cba_coverage
from app.services.class_balanced_miner import (
    mine_class_balanced_rules_from_transactions,
    mine_hierarchical_two_stage_rules,
)
from app.services.discretizer_service import (
    fit_discretization_thresholds_on_train,
    transform_dataframe_with_saved_thresholds,
)
from app.services.spark_session_manager import get_or_create_spark_session


def perform_stratified_train_test_split(
    df: pl.DataFrame,
    train_ratio: float,
    random_seed: int,
    label_column: str = "label",
) -> tuple[pl.DataFrame, pl.DataFrame]:
    train_parts: list[pl.DataFrame] = []
    test_parts: list[pl.DataFrame] = []

    cleaned = df.filter(pl.col(label_column).is_not_null())
    for _, group_df in cleaned.group_by(label_column, maintain_order=True):
        shuffled = group_df.sample(fraction=1.0, shuffle=True, seed=random_seed)
        n_rows = shuffled.height
        if n_rows <= 1:
            train_parts.append(shuffled)
            continue
        split_idx = max(1, min(n_rows - 1, int(round(n_rows * train_ratio))))
        train_parts.append(shuffled.slice(0, split_idx))
        test_parts.append(shuffled.slice(split_idx, n_rows - split_idx))

    train_df = pl.concat(train_parts, how="vertical_relaxed").sample(
        fraction=1.0, shuffle=True, seed=random_seed
    )
    test_df = pl.concat(test_parts, how="vertical_relaxed").sample(
        fraction=1.0, shuffle=True, seed=random_seed + 1
    )
    return train_df, test_df


def _extract_feature_names_from_items(
    antecedents: list[str], item_encoding_map: dict[str, dict]
) -> list[str]:
    features: list[str] = []
    seen: set[str] = set()
    for item in antecedents:
        meta = item_encoding_map.get(item)
        feat = meta["feature"] if meta else item.split("_", 1)[0]
        if feat not in seen:
            seen.add(feat)
            features.append(feat)
    return features


def _compute_conviction(consequent_support: float, confidence: float) -> float:
    if confidence >= 0.9999:
        return 99.99
    return round(min((1.0 - consequent_support) / max(1.0 - confidence, 1e-6), 99.99), 4)


def _mine_rules_with_spark_fpgrowth(
    transactions: list[list[str]],
    item_encoding_map: dict[str, dict],
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_rule_length: int,
    include_benign_rules: bool,
) -> list[dict]:
    spark = get_or_create_spark_session()
    total_tx = max(len(transactions), 1)
    schema = StructType([StructField("items", ArrayType(StringType()), False)])

    spark_tx_df = spark.createDataFrame([(tx,) for tx in transactions], schema=schema)
    fp = SparkFPGrowth(
        itemsCol="items",
        minSupport=min_support,
        minConfidence=min_confidence,
    )
    fp_model = fp.fit(spark_tx_df)

    label_support_map: dict[str, float] = {}
    for row in fp_model.freqItemsets.collect():
        items = row["items"]
        if len(items) == 1 and str(items[0]).startswith("Label_"):
            label_support_map[str(items[0])] = float(row["freq"]) / total_tx

    extracted: list[dict] = []
    for row in fp_model.associationRules.collect():
        consequent = list(row["consequent"])
        antecedent = sorted(list(row["antecedent"]))
        if len(consequent) != 1 or not str(consequent[0]).startswith("Label_"):
            continue
        if any(str(item).startswith("Label_") for item in antecedent):
            continue
        if len(antecedent) + 1 > max_rule_length:
            continue

        consequent_item = str(consequent[0])
        consequent_label = consequent_item.removeprefix("Label_")
        if not include_benign_rules and is_benign_label(consequent_label):
            continue

        lift = float(row["lift"])
        if lift < min_lift:
            continue

        support = float(row["support"])
        confidence = float(row["confidence"])
        cons_supp = label_support_map.get(consequent_item, min(support / max(confidence, 1e-6), 1.0))

        extracted.append(
            {
                "antecedents": antecedent,
                "antecedent_features": _extract_feature_names_from_items(
                    antecedent, item_encoding_map
                ),
                "consequent_item": consequent_item,
                "consequent_label": consequent_label,
                "is_attack_rule": not is_benign_label(consequent_label),
                "item_count": len(antecedent) + 1,
                "support": round(support, 5),
                "confidence": round(confidence, 5),
                "lift": round(lift, 4),
                "conviction": _compute_conviction(cons_supp, confidence),
                "match_count": int(round(support * total_tx)),
            }
        )

    return _assign_rule_codes_and_cap(extracted)


def _mine_rules_with_mlxtend_engine(
    transactions: list[list[str]],
    item_encoding_map: dict[str, dict],
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_rule_length: int,
    include_benign_rules: bool,
    use_apriori: bool = False,
) -> list[dict]:
    total_tx = max(len(transactions), 1)
    encoder = TransactionEncoder()
    encoded_bool = encoder.fit(transactions).transform(transactions)
    encoded_df = pd.DataFrame(encoded_bool, columns=encoder.columns_)

    if use_apriori:
        freq_sets = mlxtend_apriori(
            encoded_df,
            min_support=min_support,
            use_colnames=True,
            max_len=max_rule_length,
            low_memory=True,
        )
    else:
        freq_sets = mlxtend_fpgrowth(
            encoded_df,
            min_support=min_support,
            use_colnames=True,
            max_len=max_rule_length,
        )
    if freq_sets.empty:
        return []

    rules_df = mlxtend_association_rules(
        freq_sets, metric="confidence", min_threshold=min_confidence
    )
    if rules_df.empty:
        return []

    extracted: list[dict] = []
    for _, row in rules_df.iterrows():
        consequent = list(row["consequents"])
        antecedent = sorted(list(row["antecedents"]))
        if len(consequent) != 1 or not str(consequent[0]).startswith("Label_"):
            continue
        if any(str(item).startswith("Label_") for item in antecedent):
            continue
        if len(antecedent) + 1 > max_rule_length:
            continue

        consequent_item = str(consequent[0])
        consequent_label = consequent_item.removeprefix("Label_")
        if not include_benign_rules and is_benign_label(consequent_label):
            continue

        lift = float(row["lift"])
        if lift < min_lift:
            continue

        support = float(row["support"])
        confidence = float(row["confidence"])
        cons_supp = float(row["consequent support"])

        extracted.append(
            {
                "antecedents": antecedent,
                "antecedent_features": _extract_feature_names_from_items(
                    antecedent, item_encoding_map
                ),
                "consequent_item": consequent_item,
                "consequent_label": consequent_label,
                "is_attack_rule": not is_benign_label(consequent_label),
                "item_count": len(antecedent) + 1,
                "support": round(support, 5),
                "confidence": round(confidence, 5),
                "lift": round(lift, 4),
                "conviction": _compute_conviction(cons_supp, confidence),
                "match_count": int(round(support * total_tx)),
            }
        )

    return _assign_rule_codes_and_cap(extracted)


def _assign_rule_codes_and_cap(rules: list[dict], max_rules: int = 1500) -> list[dict]:
    rules.sort(key=lambda r: (r["lift"], r["confidence"], r["support"]), reverse=True)
    capped = rules[:max_rules]
    for idx, rule in enumerate(capped, start=1):
        rule["rule_code"] = f"R-{idx:04d}"
    return capped


def mine_rules_with_algorithm(
    algorithm: AlgorithmType,
    transactions: list[list[str]],
    item_encoding_map: dict[str, dict],
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_rule_length: int,
    include_benign_rules: bool,
    class_balanced_mining: bool = False,
    enable_cba_pruning: bool = False,
    hierarchical_two_stage: bool = False,
) -> list[dict]:
    if hierarchical_two_stage:
        mined = mine_hierarchical_two_stage_rules(
            transactions=transactions,
            item_encoding_map=item_encoding_map,
            algorithm=algorithm,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_rule_length=max_rule_length,
            include_benign_rules=include_benign_rules,
        )
    elif class_balanced_mining:
        mined = mine_class_balanced_rules_from_transactions(
            transactions=transactions,
            item_encoding_map=item_encoding_map,
            algorithm=algorithm,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_rule_length=max_rule_length,
            include_benign_rules=include_benign_rules,
        )
    elif algorithm == AlgorithmType.MLXTEND_APRIORI:
        mined = _mine_rules_with_mlxtend_engine(
            transactions=transactions,
            item_encoding_map=item_encoding_map,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_rule_length=max_rule_length,
            include_benign_rules=include_benign_rules,
            use_apriori=True,
        )
    elif algorithm == AlgorithmType.MLXTEND_FPGROWTH:
        mined = _mine_rules_with_mlxtend_engine(
            transactions=transactions,
            item_encoding_map=item_encoding_map,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_rule_length=max_rule_length,
            include_benign_rules=include_benign_rules,
            use_apriori=False,
        )
    else:
        mined = _mine_rules_with_spark_fpgrowth(
            transactions=transactions,
            item_encoding_map=item_encoding_map,
            min_support=min_support,
            min_confidence=min_confidence,
            min_lift=min_lift,
            max_rule_length=max_rule_length,
            include_benign_rules=include_benign_rules,
        )

    if enable_cba_pruning and mined:
        return prune_rules_with_cba_coverage(
            rules=mined,
            transactions=transactions,
            min_confidence=min_confidence,
        )
    return mined


def _run_selected_mining_engine(
    request: RunMiningRequest,
    transactions: list[list[str]],
    item_encoding_map: dict[str, dict],
) -> list[dict]:
    return mine_rules_with_algorithm(
        algorithm=request.algorithm,
        transactions=transactions,
        item_encoding_map=item_encoding_map,
        min_support=request.min_support,
        min_confidence=request.min_confidence,
        min_lift=request.min_lift,
        max_rule_length=request.max_rule_length,
        include_benign_rules=request.include_benign_rules,
        class_balanced_mining=request.class_balanced_mining,
        enable_cba_pruning=request.enable_cba_pruning,
        hierarchical_two_stage=request.hierarchical_two_stage,
    )


def _persist_split_parquets_for_job(
    job_id: int, train_df: pl.DataFrame, test_df: pl.DataFrame
) -> tuple[Path, Path]:
    model_dir = settings.resolve_storage_path(settings.data_models_dir) / f"job_{job_id}"
    model_dir.mkdir(parents=True, exist_ok=True)
    train_path = model_dir / "train_split.parquet"
    test_path = model_dir / "test_split.parquet"
    train_df.write_parquet(train_path, compression="snappy")
    test_df.write_parquet(test_path, compression="snappy")
    return train_path, test_path


def _build_model_persistence_payload(
    session: Session,
    dataset: DatasetRecord,
    job: MiningJobRecord,
    request: RunMiningRequest,
    train_df: pl.DataFrame,
    train_path: Path,
    test_path: Path,
    thresholds: dict,
    item_encoding_map: dict,
    rules_payload: list[dict],
    elapsed: float,
) -> dict:
    attack_rules = sum(1 for r in rules_payload if r["is_attack_rule"])
    avg_conf = (
        round(sum(r["confidence"] for r in rules_payload) / len(rules_payload), 4)
        if rules_payload
        else 0.0
    )
    input_schema = {
        feat: str(train_df[feat].dtype)
        for feat in request.selected_features
        if feat in train_df.columns
    }
    version_num = count_models_by_dataset(session, dataset.id) + 1
    return {
        "dataset_id": dataset.id,
        "mining_job_id": job.id,
        "name": request.model_name,
        "version": f"v{version_num}.0",
        "algorithm": request.algorithm.value,
        "preset": request.preset.value,
        "discretization_method": request.discretization_method.value,
        "bin_count": request.bin_count,
        "train_ratio": request.train_ratio,
        "random_seed": request.random_seed,
        "min_support": request.min_support,
        "min_confidence": request.min_confidence,
        "min_lift": request.min_lift,
        "max_rule_length": request.max_rule_length,
        "class_balanced_mining": request.class_balanced_mining,
        "enable_cba_pruning": request.enable_cba_pruning,
        "hierarchical_two_stage": request.hierarchical_two_stage,
        "selected_features": list(thresholds.keys()),
        "discretization_thresholds": thresholds,
        "item_encoding_map": item_encoding_map,
        "input_schema": input_schema,
        "train_split_path": str(train_path),
        "test_split_path": str(test_path),
        "rule_count": len(rules_payload),
        "attack_rule_count": attack_rules,
        "benign_rule_count": len(rules_payload) - attack_rules,
        "avg_confidence": avg_conf,
        "max_lift": round(max((r["lift"] for r in rules_payload), default=0.0), 4),
        "mining_duration_seconds": elapsed,
    }


def execute_mining_pipeline_for_dataset(
    session: Session,
    dataset: DatasetRecord,
    request: RunMiningRequest,
) -> tuple[MiningJobRecord, MiningModelRecord]:
    settings.ensure_storage_directories()
    started = time.perf_counter()
    job = create_mining_job_record(
        session,
        {
            "dataset_id": dataset.id,
            "model_name": request.model_name,
            "algorithm": request.algorithm.value,
            "preset": request.preset.value,
            "status": JobStatus.RUNNING.value,
            "parameters": request.model_dump(mode="json"),
        },
    )

    try:
        full_df = pl.read_parquet(Path(dataset.parquet_path))
        train_df, test_df = perform_stratified_train_test_split(
            full_df,
            train_ratio=request.train_ratio,
            random_seed=request.random_seed,
            label_column=dataset.label_column,
        )
        train_path, test_path = _persist_split_parquets_for_job(job.id, train_df, test_df)
        thresholds, item_encoding_map = fit_discretization_thresholds_on_train(
            train_df=train_df,
            selected_features=request.selected_features,
            method=request.discretization_method,
            bin_count=request.bin_count,
            label_column=dataset.label_column,
            random_seed=request.random_seed,
        )
        transactions = transform_dataframe_with_saved_thresholds(
            df=train_df,
            thresholds=thresholds,
            include_label=True,
            label_column=dataset.label_column,
        )
        rules_payload = _run_selected_mining_engine(request, transactions, item_encoding_map)
        elapsed = round(time.perf_counter() - started, 3)

        model_payload = _build_model_persistence_payload(
            session, dataset, job, request, train_df, train_path, test_path,
            thresholds, item_encoding_map, rules_payload, elapsed,
        )
        model_record = save_mining_model_with_rules(session, model_payload, rules_payload)
        updated_job = update_mining_job_record(
            session,
            job,
            {
                "status": JobStatus.COMPLETED.value,
                "train_record_count": train_df.height,
                "test_record_count": test_df.height,
                "rule_count": len(rules_payload),
                "duration_seconds": elapsed,
                "completed_at": datetime.now(timezone.utc),
            },
        )
        return updated_job, model_record
    except Exception as exc:
        update_mining_job_record(
            session,
            job,
            {
                "status": JobStatus.FAILED.value,
                "error_message": str(exc),
                "duration_seconds": round(time.perf_counter() - started, 3),
                "completed_at": datetime.now(timezone.utc),
            },
        )
        raise
