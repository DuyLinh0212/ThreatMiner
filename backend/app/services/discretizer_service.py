import math
import numpy as np
import polars as pl
from sklearn.tree import DecisionTreeClassifier

from app.core.enums import DiscretizationMethod
from app.core.feature_catalog import (
    get_bin_labels_for_feature,
    get_feature_display_name,
    get_item_prefix_for_feature,
)

WELL_KNOWN_PORT_BUCKETS: dict[int, str] = {
    21: "FTP21",
    22: "SSH22",
    23: "Telnet23",
    25: "SMTP25",
    53: "DNS53",
    80: "HTTP80",
    123: "NTP123",
    443: "HTTPS443",
    445: "SMB445",
    3306: "MySQL3306",
    3389: "RDP3389",
    8080: "HTTP8080",
}


def _map_single_port_value(raw_val: float) -> str:
    if not np.isfinite(raw_val):
        return "Other"
    port = int(round(raw_val))
    if port in WELL_KNOWN_PORT_BUCKETS:
        return WELL_KNOWN_PORT_BUCKETS[port]
    if 0 <= port < 1024:
        return "WellKnown"
    if 1024 <= port < 49152:
        return "Registered"
    return "Ephemeral"


def _clean_numeric_array(series: pl.Series) -> tuple[np.ndarray, float]:
    numeric = series.cast(pl.Float64, strict=False)
    arr = numeric.to_numpy().astype(np.float64, copy=True)
    invalid_mask = ~np.isfinite(arr)
    valid_vals = arr[~invalid_mask]
    median_val = float(np.median(valid_vals)) if valid_vals.size > 0 else 0.0
    arr[invalid_mask] = median_val
    return arr, median_val


def _compute_numeric_edges(
    arr: np.ndarray,
    method: DiscretizationMethod,
    bin_count: int,
) -> tuple[list[float], list[str], str]:
    min_val = float(np.min(arr))
    max_val = float(np.max(arr))
    if math.isclose(min_val, max_val):
        return [], ["Constant"], "constant"

    if method == DiscretizationMethod.EQUAL_WIDTH:
        raw_edges = np.linspace(min_val, max_val, bin_count + 1)[1:-1]
        unique_edges = sorted({round(float(x), 6) for x in raw_edges})
        return unique_edges, [], "numeric"

    # Quantile binning with graceful handling for zero-inflated cybersecurity metrics
    zero_ratio = float(np.mean(arr == 0.0))
    if zero_ratio >= 0.45 and np.any(arr > 0.0):
        pos_vals = arr[arr > 0.0]
        inner_bins = max(bin_count - 1, 1)
        if inner_bins == 1 or math.isclose(float(pos_vals.min()), float(pos_vals.max())):
            return [0.0], ["Zero", "Active"], "zero_split"
        quantiles = np.linspace(0, 100, inner_bins + 1)[1:-1]
        pos_edges = [round(float(np.percentile(pos_vals, q)), 6) for q in quantiles]
        unique_pos = sorted({edge for edge in pos_edges if edge > 0.0})
        return [0.0, *unique_pos], [], "zero_split"

    quantiles = np.linspace(0, 100, bin_count + 1)[1:-1]
    raw_edges = [round(float(np.percentile(arr, q)), 6) for q in quantiles]
    unique_edges = sorted(set(raw_edges))
    if not unique_edges:
        mid = round((min_val + max_val) / 2.0, 6)
        unique_edges = [mid]
    return unique_edges, [], "numeric"


def _assign_labels_for_edges(
    feature_name: str,
    edges: list[float],
    override_labels: list[str],
    split_mode: str,
) -> list[str]:
    if override_labels:
        return override_labels
    total_bins = len(edges) + 1
    if split_mode == "zero_split":
        if total_bins == 2:
            return ["Zero", "High"]
        if total_bins == 3:
            return ["Zero", "Low", "High"]
        tail_labels = get_bin_labels_for_feature(feature_name, total_bins - 1)
        return ["Zero", *tail_labels]
    return get_bin_labels_for_feature(feature_name, total_bins)


def _compute_supervised_tree_edges(
    arr: np.ndarray,
    labels: np.ndarray,
    bin_count: int,
    random_seed: int = 42,
) -> tuple[list[float], list[str], str]:
    min_val = float(np.min(arr))
    max_val = float(np.max(arr))
    if math.isclose(min_val, max_val):
        return [], ["Constant"], "constant"

    sample_cap = 45000
    if arr.size > sample_cap:
        rng = np.random.default_rng(random_seed)
        idx = rng.choice(arr.size, size=sample_cap, replace=False)
        x_fit = arr[idx].reshape(-1, 1)
        y_fit = labels[idx]
    else:
        x_fit = arr.reshape(-1, 1)
        y_fit = labels

    min_leaf = max(25, int(len(y_fit) * 0.0015))
    tree = DecisionTreeClassifier(
        criterion="entropy",
        max_leaf_nodes=max(bin_count, 2),
        min_samples_leaf=min_leaf,
        class_weight="balanced",
        random_state=random_seed,
    )
    tree.fit(x_fit, y_fit)
    raw_thresholds = tree.tree_.threshold[tree.tree_.threshold != -2.0]
    unique_edges = sorted({round(float(t), 6) for t in raw_thresholds})
    if not unique_edges:
        return _compute_numeric_edges(arr, DiscretizationMethod.QUANTILE, bin_count)
    return unique_edges, [], "numeric"


def fit_discretization_thresholds_on_train(
    train_df: pl.DataFrame,
    selected_features: list[str],
    method: DiscretizationMethod,
    bin_count: int,
    label_column: str = "label",
    random_seed: int = 42,
) -> tuple[dict, dict]:
    thresholds: dict[str, dict] = {}
    item_encoding_map: dict[str, dict] = {}
    train_labels = (
        train_df[label_column].cast(pl.Utf8).fill_null("Unknown").to_numpy()
        if label_column in train_df.columns
        else None
    )

    for feature_name in selected_features:
        if feature_name not in train_df.columns:
            continue
        series = train_df[feature_name]
        prefix = get_item_prefix_for_feature(feature_name)
        display_name = get_feature_display_name(feature_name)

        if feature_name == "dst_port":
            port_categories = [*WELL_KNOWN_PORT_BUCKETS.values(), "WellKnown", "Registered", "Ephemeral", "Other"]
            thresholds[feature_name] = {
                "feature": feature_name,
                "display_name": display_name,
                "item_prefix": prefix,
                "is_numeric": True,
                "method": "semantic_port",
                "categories": port_categories,
                "median_impute": 80.0,
            }
            for cat in port_categories:
                item_token = f"{prefix}_{cat}"
                item_encoding_map[item_token] = {
                    "feature": feature_name,
                    "display_name": display_name,
                    "bucket": cat,
                    "range": cat,
                }
        elif series.dtype.is_numeric() and feature_name != "handshake_state":
            arr, median_val = _clean_numeric_array(series)
            if method == DiscretizationMethod.SUPERVISED_TREE and train_labels is not None:
                edges, override_labels, split_mode = _compute_supervised_tree_edges(
                    arr, train_labels, bin_count, random_seed
                )
            else:
                edges, override_labels, split_mode = _compute_numeric_edges(arr, method, bin_count)
            labels = _assign_labels_for_edges(feature_name, edges, override_labels, split_mode)
            thresholds[feature_name] = {
                "feature": feature_name,
                "display_name": display_name,
                "item_prefix": prefix,
                "is_numeric": True,
                "method": method.value,
                "split_mode": split_mode,
                "edges": edges,
                "labels": labels,
                "median_impute": round(median_val, 6),
                "train_min": round(float(np.min(arr)), 6),
                "train_max": round(float(np.max(arr)), 6),
            }
            for idx, bin_label in enumerate(labels):
                item_token = f"{prefix}_{bin_label}"
                low_bound = "-inf" if idx == 0 else str(edges[idx - 1])
                high_bound = "+inf" if idx == len(labels) - 1 else str(edges[idx])
                item_encoding_map[item_token] = {
                    "feature": feature_name,
                    "display_name": display_name,
                    "bucket": bin_label,
                    "range": f"({low_bound}, {high_bound}]",
                }
        else:
            cleaned = series.cast(pl.Utf8).fill_null("Unknown").str.strip_chars()
            top_cats = (
                cleaned.value_counts(sort=True)
                .head(12)[cleaned.name]
                .to_list()
            )
            categories = [str(cat) for cat in top_cats if str(cat)]
            thresholds[feature_name] = {
                "feature": feature_name,
                "display_name": display_name,
                "item_prefix": prefix,
                "is_numeric": False,
                "method": "categorical",
                "categories": categories,
            }
            for cat in [*categories, "Other"]:
                sanitized = cat.replace(" ", "_").replace("/", "_")
                item_token = f"{prefix}_{sanitized}"
                item_encoding_map[item_token] = {
                    "feature": feature_name,
                    "display_name": display_name,
                    "bucket": cat,
                    "range": cat,
                }

    return thresholds, item_encoding_map


def _transform_single_numeric_column(series: pl.Series, config: dict) -> list[str]:
    prefix = config["item_prefix"]
    labels: list[str] = config["labels"]
    edges: list[float] = config["edges"]
    impute_val = float(config.get("median_impute", 0.0))

    numeric = series.cast(pl.Float64, strict=False)
    arr = numeric.to_numpy().astype(np.float64, copy=True)
    arr[~np.isfinite(arr)] = impute_val

    if not edges:
        token = f"{prefix}_{labels[0]}"
        return [token] * len(arr)

    bin_indices = np.searchsorted(edges, arr, side="left")
    if config.get("split_mode") == "zero_split":
        bin_indices = np.where(arr <= 0.0, 0, np.searchsorted(edges[1:], arr, side="right") + 1)
    bin_indices = np.clip(bin_indices, 0, len(labels) - 1)
    tokens = [f"{prefix}_{lbl}" for lbl in labels]
    return [tokens[int(idx)] for idx in bin_indices]


def _transform_single_categorical_column(series: pl.Series, config: dict) -> list[str]:
    prefix = config["item_prefix"]
    allowed = set(config.get("categories", []))
    values = series.cast(pl.Utf8).fill_null("Unknown").str.strip_chars().to_list()
    result: list[str] = []
    for val in values:
        chosen = val if val in allowed else "Other"
        sanitized = chosen.replace(" ", "_").replace("/", "_")
        result.append(f"{prefix}_{sanitized}")
    return result


def transform_dataframe_with_saved_thresholds(
    df: pl.DataFrame,
    thresholds: dict[str, dict],
    include_label: bool = False,
    label_column: str = "label",
) -> list[list[str]]:
    row_count = df.height
    if row_count == 0:
        return []

    encoded_columns: list[list[str]] = []
    for feature_name, config in thresholds.items():
        if feature_name not in df.columns:
            continue
        if config.get("method") == "semantic_port":
            prefix = config["item_prefix"]
            numeric = df[feature_name].cast(pl.Float64, strict=False).to_numpy().astype(np.float64, copy=True)
            encoded_columns.append([f"{prefix}_{_map_single_port_value(float(v))}" for v in numeric])
        elif config.get("is_numeric"):
            encoded_columns.append(_transform_single_numeric_column(df[feature_name], config))
        else:
            encoded_columns.append(_transform_single_categorical_column(df[feature_name], config))

    if include_label and label_column in df.columns:
        labels = df[label_column].cast(pl.Utf8).fill_null("Unknown").str.strip_chars().to_list()
        encoded_columns.append([f"Label_{lbl}" for lbl in labels])

    transactions: list[list[str]] = []
    for row_idx in range(row_count):
        seen: set[str] = set()
        row_items: list[str] = []
        for col_tokens in encoded_columns:
            token = col_tokens[row_idx]
            if token not in seen:
                seen.add(token)
                row_items.append(token)
        transactions.append(row_items)

    return transactions
