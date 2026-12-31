from collections import defaultdict
import numpy as np
import pandas as pd
from mlxtend.frequent_patterns import apriori as mlxtend_apriori
from mlxtend.frequent_patterns import fpgrowth as mlxtend_fpgrowth
from mlxtend.preprocessing import TransactionEncoder

from app.core.enums import AlgorithmType
from app.core.feature_catalog import is_benign_label


def _extract_feature_names(antecedents: list[str], item_encoding_map: dict[str, dict]) -> list[str]:
    features: list[str] = []
    seen: set[str] = set()
    for item in antecedents:
        meta = item_encoding_map.get(item)
        feat = meta["feature"] if meta else item.split("_", 1)[0]
        if feat not in seen:
            seen.add(feat)
            features.append(feat)
    return features


def _compute_conviction_score(consequent_support: float, confidence: float) -> float:
    if confidence >= 0.9999:
        return 99.99
    return round(min((1.0 - consequent_support) / max(1.0 - confidence, 1e-6), 99.99), 4)


def _mine_frequent_itemsets_for_slice(
    encoded_slice: pd.DataFrame,
    algorithm: AlgorithmType,
    local_min_support: float,
    max_antecedent_len: int,
) -> list[tuple[str, ...]]:
    if encoded_slice.empty:
        return []
    if algorithm == AlgorithmType.MLXTEND_APRIORI:
        freq_df = mlxtend_apriori(
            encoded_slice,
            min_support=local_min_support,
            use_colnames=True,
            max_len=max_antecedent_len,
            low_memory=True,
        )
    else:
        freq_df = mlxtend_fpgrowth(
            encoded_slice,
            min_support=local_min_support,
            use_colnames=True,
            max_len=max_antecedent_len,
        )
    if freq_df.empty:
        return []
    return [tuple(sorted(str(x) for x in iset)) for iset in freq_df["itemsets"].tolist()]


def mine_class_balanced_rules_from_transactions(
    transactions: list[list[str]],
    item_encoding_map: dict[str, dict],
    algorithm: AlgorithmType,
    min_support: float,
    min_confidence: float,
    min_lift: float,
    max_rule_length: int,
    include_benign_rules: bool,
    max_rules_per_class: int = 120,
) -> list[dict]:
    total_tx = max(len(transactions), 1)
    feature_txs: list[list[str]] = []
    class_row_indices: dict[str, list[int]] = defaultdict(list)

    for idx, tx in enumerate(transactions):
        label_item = next((item for item in tx if item.startswith("Label_")), None)
        if label_item is None:
            continue
        clean_feats = [item for item in tx if not item.startswith("Label_")]
        feature_txs.append(clean_feats)
        class_row_indices[label_item].append(len(feature_txs) - 1)

    if not feature_txs:
        return []

    encoder = TransactionEncoder()
    bool_matrix = encoder.fit(feature_txs).transform(feature_txs)
    col_names = list(encoder.columns_)
    col_to_idx = {name: i for i, name in enumerate(col_names)}
    max_ant_len = max(1, min(max_rule_length - 1, 4))

    all_rules: list[dict] = []
    for label_item, row_indices in class_row_indices.items():
        consequent_label = label_item.removeprefix("Label_")
        if not include_benign_rules and is_benign_label(consequent_label):
            continue

        class_count = len(row_indices)
        if class_count == 0:
            continue

        class_mask = np.zeros(len(feature_txs), dtype=bool)
        class_mask[row_indices] = True
        consequent_support = class_count / total_tx

        slice_matrix = bool_matrix[row_indices]
        if class_count < 25:
            local_supp = 0.50
        elif class_count < 400:
            local_supp = 0.28
        else:
            local_supp = max(0.18, min(0.40, min_support * 12.0))

        # Keep only items that meet local_supp inside this class for fast Apriori/FP-Growth
        col_means = slice_matrix.mean(axis=0)
        keep_cols = np.where(col_means >= local_supp)[0]
        if keep_cols.size == 0:
            continue

        sub_df = pd.DataFrame(
            slice_matrix[:, keep_cols],
            columns=[col_names[c] for c in keep_cols],
        )
        candidate_itemsets = _mine_frequent_itemsets_for_slice(
            encoded_slice=sub_df,
            algorithm=algorithm,
            local_min_support=local_supp,
            max_antecedent_len=max_ant_len,
        )

        class_rules: list[dict] = []
        for antecedent_tuple in candidate_itemsets:
            col_ids = [col_to_idx[item] for item in antecedent_tuple]
            ant_mask = np.all(bool_matrix[:, col_ids], axis=1)
            ant_count = int(ant_mask.sum())
            if ant_count == 0:
                continue

            both_count = int(np.logical_and(ant_mask, class_mask).sum())
            if both_count == 0:
                continue

            confidence = both_count / ant_count
            if confidence < min_confidence:
                continue

            lift = confidence / max(consequent_support, 1e-9)
            if lift < min_lift:
                continue

            support = both_count / total_tx
            antecedent_list = list(antecedent_tuple)
            class_rules.append(
                {
                    "antecedents": antecedent_list,
                    "antecedent_features": _extract_feature_names(
                        antecedent_list, item_encoding_map
                    ),
                    "consequent_item": label_item,
                    "consequent_label": consequent_label,
                    "is_attack_rule": not is_benign_label(consequent_label),
                    "item_count": len(antecedent_list) + 1,
                    "support": round(support, 5),
                    "confidence": round(confidence, 5),
                    "lift": round(lift, 4),
                    "conviction": _compute_conviction_score(consequent_support, confidence),
                    "match_count": both_count,
                }
            )

        class_rules.sort(
            key=lambda r: (r["confidence"], r["lift"], r["support"], r["item_count"]),
            reverse=True,
        )
        all_rules.extend(class_rules[:max_rules_per_class])

    all_rules.sort(key=lambda r: (r["lift"], r["confidence"], r["support"]), reverse=True)
    for idx, rule in enumerate(all_rules, start=1):
        rule["rule_code"] = f"R-{idx:04d}"
    return all_rules
