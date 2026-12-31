from collections import Counter, defaultdict
from dataclasses import dataclass
import math

from app.core.enums import ConflictResolutionStrategy, DetectionVerdict
from app.core.feature_catalog import is_benign_label
from app.models.entities import AssociationRuleRecord


@dataclass(frozen=True)
class CompiledRule:
    rule_code: str
    antecedent_set: frozenset[str]
    antecedents: list[str]
    consequent_label: str
    is_attack_rule: bool
    support: float
    confidence: float
    lift: float
    item_count: int


def compute_cmar_rule_weight(rule: CompiledRule) -> float:
    specificity_bonus = 1.0 + 0.15 * max(rule.item_count - 2, 0)
    return rule.confidence * math.log1p(max(rule.lift, 0.0)) * specificity_bonus


def compile_sorted_rules_for_matching(
    rules: list[AssociationRuleRecord],
    strategy: ConflictResolutionStrategy,
) -> list[CompiledRule]:
    compiled = [
        CompiledRule(
            rule_code=rule.rule_code,
            antecedent_set=frozenset(rule.antecedents),
            antecedents=list(rule.antecedents),
            consequent_label=rule.consequent_label,
            is_attack_rule=bool(rule.is_attack_rule),
            support=float(rule.support),
            confidence=float(rule.confidence),
            lift=float(rule.lift),
            item_count=int(rule.item_count),
        )
        for rule in rules
        if rule.antecedents
    ]

    if strategy == ConflictResolutionStrategy.LIFT_CONFIDENCE_SUPPORT:
        compiled.sort(
            key=lambda r: (r.lift, r.confidence, r.support, r.item_count), reverse=True
        )
    elif strategy == ConflictResolutionStrategy.SUPPORT_CONFIDENCE_LIFT:
        compiled.sort(
            key=lambda r: (r.support, r.confidence, r.lift, r.item_count), reverse=True
        )
    elif strategy == ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING:
        compiled.sort(key=compute_cmar_rule_weight, reverse=True)
    else:
        compiled.sort(
            key=lambda r: (r.confidence, r.lift, r.support, r.item_count), reverse=True
        )
    return compiled


def _resolve_cmar_weighted_winner(
    matched: list[CompiledRule],
) -> tuple[CompiledRule, list[CompiledRule]]:
    class_scores: dict[str, float] = defaultdict(float)
    class_rules: dict[str, list[CompiledRule]] = defaultdict(list)

    for rule in matched:
        weight = compute_cmar_rule_weight(rule)
        class_scores[rule.consequent_label] += weight
        class_rules[rule.consequent_label].append(rule)

    winning_label = max(
        class_scores.keys(),
        key=lambda lbl: (class_scores[lbl], max(r.confidence for r in class_rules[lbl])),
    )
    winning_group = sorted(
        class_rules[winning_label], key=compute_cmar_rule_weight, reverse=True
    )
    winner = winning_group[0]
    ordered_triggers = [winner] + [r for r in matched if r.rule_code != winner.rule_code]
    return winner, ordered_triggers[:5]


def match_single_transaction_against_rules(
    transaction_items: list[str],
    compiled_rules: list[CompiledRule],
    strategy: ConflictResolutionStrategy = ConflictResolutionStrategy.CONFIDENCE_LIFT_SUPPORT,
    max_recorded_triggers: int = 5,
) -> dict:
    item_set = frozenset(transaction_items)
    scan_limit = 15 if strategy == ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING else max_recorded_triggers
    matched: list[CompiledRule] = []

    for rule in compiled_rules:
        if rule.antecedent_set.issubset(item_set):
            matched.append(rule)
            if len(matched) >= scan_limit:
                break

    if not matched:
        return {
            "verdict": DetectionVerdict.UNCOVERED,
            "predicted_label": "Uncovered",
            "winning_rule": None,
            "triggered_rules": [],
            "decision_source": "uncovered",
        }

    if strategy == ConflictResolutionStrategy.CMAR_WEIGHTED_VOTING:
        winner, ordered_triggers = _resolve_cmar_weighted_winner(matched)
    else:
        winner = matched[0]
        ordered_triggers = matched[:max_recorded_triggers]

    verdict = (
        DetectionVerdict.NO_ALERT
        if is_benign_label(winner.consequent_label)
        else DetectionVerdict.PREDICTED_ATTACK
    )
    triggered_payload = [
        {
            "rule_code": r.rule_code,
            "consequent_label": r.consequent_label,
            "antecedents": r.antecedents,
            "support": r.support,
            "confidence": r.confidence,
            "lift": r.lift,
        }
        for r in ordered_triggers
    ]
    return {
        "verdict": verdict,
        "predicted_label": winner.consequent_label,
        "winning_rule": winner,
        "triggered_rules": triggered_payload,
        "decision_source": "association_rule",
    }


def match_transactions_batch_against_rules(
    transactions: list[list[str]],
    rules: list[AssociationRuleRecord],
    strategy: ConflictResolutionStrategy,
) -> tuple[list[dict], list[dict]]:
    compiled_rules = compile_sorted_rules_for_matching(rules, strategy)
    rule_lookup = {r.rule_code: r for r in compiled_rules}

    matches: list[dict] = []
    winner_counts: Counter[str] = Counter()

    for items in transactions:
        outcome = match_single_transaction_against_rules(items, compiled_rules, strategy)
        winner: CompiledRule | None = outcome["winning_rule"]
        if winner is not None:
            winner_counts[winner.rule_code] += 1
        matches.append(outcome)

    triggered_summary: list[dict] = []
    for rule_code, count in winner_counts.most_common(25):
        rule = rule_lookup[rule_code]
        triggered_summary.append(
            {
                "rule_code": rule.rule_code,
                "consequent_label": rule.consequent_label,
                "antecedents": rule.antecedents,
                "support": rule.support,
                "confidence": rule.confidence,
                "lift": rule.lift,
                "matched_records": int(count),
            }
        )

    return matches, triggered_summary
