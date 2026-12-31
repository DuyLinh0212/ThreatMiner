from dataclasses import dataclass

from app.core.enums import DiscretizationMethod, MiningPreset


@dataclass(frozen=True)
class FeatureDescriptor:
    name: str
    display_name: str
    unit: str
    is_numeric: bool
    is_recommended: bool


CURATED_DATASET_COLUMNS: list[str] = [
    "flow_id",
    "timestamp",
    "src_ip",
    "src_port",
    "dst_ip",
    "dst_port",
    "protocol",
    "duration",
    "packets_count",
    "fwd_packets_count",
    "bwd_packets_count",
    "total_payload_bytes",
    "fwd_total_payload_bytes",
    "bwd_total_payload_bytes",
    "payload_bytes_max",
    "payload_bytes_mean",
    "payload_bytes_std",
    "total_header_bytes",
    "mean_header_bytes",
    "fwd_avg_segment_size",
    "bwd_avg_segment_size",
    "avg_segment_size",
    "fwd_init_win_bytes",
    "bwd_init_win_bytes",
    "bytes_rate",
    "fwd_bytes_rate",
    "bwd_bytes_rate",
    "packets_rate",
    "fwd_packets_rate",
    "bwd_packets_rate",
    "down_up_rate",
    "fin_flag_counts",
    "psh_flag_counts",
    "syn_flag_counts",
    "ack_flag_counts",
    "rst_flag_counts",
    "urg_flag_counts",
    "syn_flag_percentage_in_total",
    "ack_flag_percentage_in_total",
    "psh_flag_percentage_in_total",
    "rst_flag_percentage_in_total",
    "fin_flag_percentage_in_total",
    "packets_IAT_mean",
    "packet_IAT_std",
    "packet_IAT_max",
    "fwd_packets_IAT_mean",
    "bwd_packets_IAT_mean",
    "active_mean",
    "idle_mean",
    "subflow_fwd_packets",
    "subflow_bwd_packets",
    "handshake_state",
    "label",
]

IDENTIFIER_COLUMNS: frozenset[str] = frozenset(
    {"flow_id", "timestamp", "src_ip", "dst_ip", "label"}
)

FEATURE_DESCRIPTORS: dict[str, FeatureDescriptor] = {
    "protocol": FeatureDescriptor("protocol", "Protocol", "", False, True),
    "dst_port": FeatureDescriptor("dst_port", "Destination Port", "port", True, True),
    "duration": FeatureDescriptor("duration", "Flow Duration", "s", True, True),
    "packets_count": FeatureDescriptor("packets_count", "Total Packets", "pkts", True, True),
    "fwd_packets_count": FeatureDescriptor("fwd_packets_count", "Forward Packets", "pkts", True, False),
    "bwd_packets_count": FeatureDescriptor("bwd_packets_count", "Backward Packets", "pkts", True, False),
    "total_payload_bytes": FeatureDescriptor("total_payload_bytes", "Total Payload Bytes", "B", True, True),
    "fwd_total_payload_bytes": FeatureDescriptor("fwd_total_payload_bytes", "Forward Payload Bytes", "B", True, False),
    "bwd_total_payload_bytes": FeatureDescriptor("bwd_total_payload_bytes", "Backward Payload Bytes", "B", True, False),
    "payload_bytes_max": FeatureDescriptor("payload_bytes_max", "Max Payload Size", "B", True, False),
    "payload_bytes_mean": FeatureDescriptor("payload_bytes_mean", "Mean Payload Size", "B", True, True),
    "payload_bytes_std": FeatureDescriptor("payload_bytes_std", "Payload Size Std", "B", True, False),
    "total_header_bytes": FeatureDescriptor("total_header_bytes", "Total Header Bytes", "B", True, False),
    "mean_header_bytes": FeatureDescriptor("mean_header_bytes", "Mean Header Size", "B", True, False),
    "avg_segment_size": FeatureDescriptor("avg_segment_size", "Average Segment Size", "B", True, False),
    "fwd_avg_segment_size": FeatureDescriptor("fwd_avg_segment_size", "Fwd Avg Segment Size", "B", True, False),
    "bwd_avg_segment_size": FeatureDescriptor("bwd_avg_segment_size", "Bwd Avg Segment Size", "B", True, False),
    "fwd_init_win_bytes": FeatureDescriptor("fwd_init_win_bytes", "Fwd Init Window", "B", True, True),
    "bwd_init_win_bytes": FeatureDescriptor("bwd_init_win_bytes", "Bwd Init Window", "B", True, False),
    "bytes_rate": FeatureDescriptor("bytes_rate", "Flow Bytes/s", "B/s", True, True),
    "fwd_bytes_rate": FeatureDescriptor("fwd_bytes_rate", "Fwd Bytes/s", "B/s", True, False),
    "bwd_bytes_rate": FeatureDescriptor("bwd_bytes_rate", "Bwd Bytes/s", "B/s", True, False),
    "packets_rate": FeatureDescriptor("packets_rate", "Packet Rate", "pkt/s", True, True),
    "fwd_packets_rate": FeatureDescriptor("fwd_packets_rate", "Fwd Packet Rate", "pkt/s", True, False),
    "bwd_packets_rate": FeatureDescriptor("bwd_packets_rate", "Bwd Packet Rate", "pkt/s", True, False),
    "down_up_rate": FeatureDescriptor("down_up_rate", "Down/Up Ratio", "ratio", True, True),
    "fin_flag_counts": FeatureDescriptor("fin_flag_counts", "FIN Flag Count", "flags", True, False),
    "psh_flag_counts": FeatureDescriptor("psh_flag_counts", "PSH Flag Count", "flags", True, False),
    "syn_flag_counts": FeatureDescriptor("syn_flag_counts", "SYN Flag Count", "flags", True, True),
    "ack_flag_counts": FeatureDescriptor("ack_flag_counts", "ACK Flag Count", "flags", True, False),
    "rst_flag_counts": FeatureDescriptor("rst_flag_counts", "RST Flag Count", "flags", True, True),
    "urg_flag_counts": FeatureDescriptor("urg_flag_counts", "URG Flag Count", "flags", True, False),
    "syn_flag_percentage_in_total": FeatureDescriptor("syn_flag_percentage_in_total", "SYN Flag Ratio", "%", True, False),
    "ack_flag_percentage_in_total": FeatureDescriptor("ack_flag_percentage_in_total", "ACK Flag Ratio", "%", True, True),
    "psh_flag_percentage_in_total": FeatureDescriptor("psh_flag_percentage_in_total", "PSH Flag Ratio", "%", True, True),
    "rst_flag_percentage_in_total": FeatureDescriptor("rst_flag_percentage_in_total", "RST Flag Ratio", "%", True, False),
    "fin_flag_percentage_in_total": FeatureDescriptor("fin_flag_percentage_in_total", "FIN Flag Ratio", "%", True, False),
    "packets_IAT_mean": FeatureDescriptor("packets_IAT_mean", "Packet IAT Mean", "s", True, True),
    "packet_IAT_std": FeatureDescriptor("packet_IAT_std", "Packet IAT Std", "s", True, False),
    "packet_IAT_max": FeatureDescriptor("packet_IAT_max", "Packet IAT Max", "s", True, False),
    "fwd_packets_IAT_mean": FeatureDescriptor("fwd_packets_IAT_mean", "Fwd Packet IAT Mean", "s", True, False),
    "bwd_packets_IAT_mean": FeatureDescriptor("bwd_packets_IAT_mean", "Bwd Packet IAT Mean", "s", True, False),
    "active_mean": FeatureDescriptor("active_mean", "Active Time Mean", "s", True, False),
    "idle_mean": FeatureDescriptor("idle_mean", "Idle Time Mean", "s", True, False),
    "subflow_fwd_packets": FeatureDescriptor("subflow_fwd_packets", "Subflow Fwd Packets", "pkts", True, False),
    "subflow_bwd_packets": FeatureDescriptor("subflow_bwd_packets", "Subflow Bwd Packets", "pkts", True, False),
    "handshake_state": FeatureDescriptor("handshake_state", "TCP Handshake State", "state", True, True),
    "src_port": FeatureDescriptor("src_port", "Source Port", "port", True, False),
}

HISTOGRAM_FEATURES: list[str] = [
    "duration",
    "packets_rate",
    "bytes_rate",
    "payload_bytes_mean",
    "packets_IAT_mean",
    "packets_count",
]

BIN_LABELS_BY_COUNT: dict[int, list[str]] = {
    2: ["Low", "High"],
    3: ["Low", "Medium", "High"],
    4: ["VeryLow", "Low", "High", "VeryHigh"],
    5: ["VeryLow", "Low", "Medium", "High", "VeryHigh"],
}

DURATION_BIN_LABELS_BY_COUNT: dict[int, list[str]] = {
    2: ["Short", "Long"],
    3: ["Short", "Medium", "Long"],
    4: ["VeryShort", "Short", "Long", "VeryLong"],
    5: ["VeryShort", "Short", "Medium", "Long", "VeryLong"],
}

MINING_PRESET_CONFIGS: dict[MiningPreset, dict] = {
    MiningPreset.CONSERVATIVE: {
        "preset": MiningPreset.CONSERVATIVE,
        "min_support": 0.03,
        "min_confidence": 0.80,
        "min_lift": 1.5,
        "max_rule_length": 3,
        "bin_count": 3,
        "discretization_method": DiscretizationMethod.QUANTILE,
    },
    MiningPreset.BALANCED: {
        "preset": MiningPreset.BALANCED,
        "min_support": 0.015,
        "min_confidence": 0.65,
        "min_lift": 1.2,
        "max_rule_length": 4,
        "bin_count": 3,
        "discretization_method": DiscretizationMethod.QUANTILE,
    },
    MiningPreset.EXPLORATORY: {
        "preset": MiningPreset.EXPLORATORY,
        "min_support": 0.005,
        "min_confidence": 0.50,
        "min_lift": 1.05,
        "max_rule_length": 5,
        "bin_count": 3,
        "discretization_method": DiscretizationMethod.QUANTILE,
    },
}

DEFAULT_RECOMMENDED_FEATURES: list[str] = [
    "protocol",
    "dst_port",
    "duration",
    "packets_rate",
    "bytes_rate",
    "payload_bytes_mean",
    "fwd_init_win_bytes",
    "syn_flag_counts",
    "rst_flag_counts",
    "psh_flag_percentage_in_total",
    "packets_IAT_mean",
    "handshake_state",
]


def get_feature_display_name(feature_name: str) -> str:
    descriptor = FEATURE_DESCRIPTORS.get(feature_name)
    if descriptor:
        return descriptor.display_name
    return feature_name.replace("_", " ").title()


def get_feature_unit(feature_name: str) -> str:
    descriptor = FEATURE_DESCRIPTORS.get(feature_name)
    return descriptor.unit if descriptor else ""


def get_item_prefix_for_feature(feature_name: str) -> str:
    mapping = {
        "duration": "Duration",
        "bytes_rate": "BytesRate",
        "packets_rate": "PacketRate",
        "protocol": "Protocol",
        "dst_port": "DstPort",
        "packets_count": "Packets",
        "total_payload_bytes": "PayloadBytes",
        "payload_bytes_mean": "PayloadMean",
        "fwd_init_win_bytes": "FwdInitWin",
        "syn_flag_counts": "SynFlags",
        "rst_flag_counts": "RstFlags",
        "ack_flag_percentage_in_total": "AckRatio",
        "psh_flag_percentage_in_total": "PshRatio",
        "packets_IAT_mean": "PacketIAT",
        "down_up_rate": "DownUpRatio",
        "handshake_state": "Handshake",
    }
    if feature_name in mapping:
        return mapping[feature_name]
    return "".join(part.capitalize() for part in feature_name.split("_"))


def get_bin_labels_for_feature(feature_name: str, bin_count: int) -> list[str]:
    if feature_name == "duration":
        return DURATION_BIN_LABELS_BY_COUNT.get(bin_count, DURATION_BIN_LABELS_BY_COUNT[3])
    return BIN_LABELS_BY_COUNT.get(bin_count, BIN_LABELS_BY_COUNT[3])


def is_benign_label(label_value: str) -> bool:
    return label_value.strip().lower() in {"benign", "normal"}
