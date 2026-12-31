from collections import defaultdict
import numpy as np


def prune_rules_with_cba_coverage(
    rules: list[dict],
    transactions: list[list[str]],
    min_confidence: float,
    max_rules_after_pruning: int = 350,
) -> list[dict]:
    if not rules or not transactions:
        return rules

    item_to_rows: dict[str, np.ndarray] = {}
    all_items: set[str] = set()
    for rule in rules:
        all_items.update(rule["antecedents"])

    n_rows = len(transactions)
    row_labels: list[str] = []
    item_lists: dict[str, list[int]] = defaultdict(list)

    for idx, tx in enumerate(transactions):
        lbl = ""
        for token in tx:
            if token.startswith("Label_"):
                lbl = token.removeprefix("Label_")
            elif token in all_items:
                item_lists[token].append(idx)
        row_labels.append(lbl)

    labels_arr = np.array(row_labels, dtype=object)
    for token in all_items:
        mask = np.zeros(n_rows, dtype=bool)
        if item_lists[token]:
            mask[item_lists[token]] = True
        item_to_rows[token] = mask

    ordered = sorted(
        rules,
        key=lambda r: (
            r["confidence"],
            r["lift"],
            r["support"],
            -r["item_count"],
        ),
        reverse=True,
    )

    uncovered = np.ones(n_rows, dtype=bool)
    kept: list[dict] = []
    kept_signatures: set[tuple[str, tuple[str, ...]]] = set()
    class_kept_counts: dict[str, int] = defaultdict(int)

    for rule in ordered:
        antecedents = rule["antecedents"]
        if not antecedents:
            continue
        sig = (rule["consequent_label"], tuple(antecedents))
        if sig in kept_signatures:
            continue

        match_mask = np.ones(n_rows, dtype=bool)
        for token in antecedents:
            match_mask &= item_to_rows.get(token, np.zeros(n_rows, dtype=bool))

        active_matches = match_mask & uncovered
        matched_cnt = int(active_matches.sum())
        if matched_cnt == 0:
            # Keep up to 3 backup high-lift rules per class for CMAR multi-rule voting
            if class_kept_counts[rule["consequent_label"]] < 3 and rule["lift"] >= 2.0:
                kept.append(rule)
                kept_signatures.add(sig)
                class_kept_counts[rule["consequent_label"]] += 1
            continue

        correct_cnt = int((labels_arr[active_matches] == rule["consequent_label"]).sum())
        local_prec = correct_cnt / max(matched_cnt, 1)
        if correct_cnt > 0 and local_prec >= max(min_confidence * 0.65, 0.35):
            kept.append(rule)
            kept_signatures.add(sig)
            class_kept_counts[rule["consequent_label"]] += 1
            uncovered[active_matches] = False
            if len(kept) >= max_rules_after_pruning:
                break

    if not kept:
        kept = ordered[: min(len(ordered), max_rules_after_pruning)]

    kept.sort(key=lambda r: (r["lift"], r["confidence"], r["support"]), reverse=True)
    for idx, rule in enumerate(kept, start=1):
        rule["rule_code"] = f"R-{idx:04d}"
    return kept
