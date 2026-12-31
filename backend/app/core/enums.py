from enum import Enum


class AlgorithmType(str, Enum):
    SPARK_FPGROWTH = "spark_fpgrowth"
    MLXTEND_FPGROWTH = "mlxtend_fpgrowth"
    MLXTEND_APRIORI = "mlxtend_apriori"


class DiscretizationMethod(str, Enum):
    QUANTILE = "quantile"
    EQUAL_WIDTH = "equal_width"
    SUPERVISED_TREE = "supervised_tree"


class MiningPreset(str, Enum):
    CONSERVATIVE = "conservative"
    BALANCED = "balanced"
    EXPLORATORY = "exploratory"
    CUSTOM = "custom"


class JobStatus(str, Enum):
    PENDING = "pending"
    RUNNING = "running"
    COMPLETED = "completed"
    FAILED = "failed"


class DetectionVerdict(str, Enum):
    PREDICTED_ATTACK = "predicted_attack"
    NO_ALERT = "no_alert"
    UNCOVERED = "uncovered"


class ConflictResolutionStrategy(str, Enum):
    CONFIDENCE_LIFT_SUPPORT = "confidence_lift_support"
    LIFT_CONFIDENCE_SUPPORT = "lift_confidence_support"
    SUPPORT_CONFIDENCE_LIFT = "support_confidence_lift"
    CMAR_WEIGHTED_VOTING = "cmar_weighted_voting"


class BaselineModelType(str, Enum):
    DECISION_TREE = "decision_tree"
    RANDOM_FOREST = "random_forest"


class ReportFormat(str, Enum):
    CSV = "csv"
    JSON = "json"
    PDF = "pdf"


class ReportEntityType(str, Enum):
    MINING_MODEL = "mining_model"
    EVALUATION = "evaluation"
    DETECTION = "detection"


class RuleSortField(str, Enum):
    LIFT = "lift"
    CONFIDENCE = "confidence"
    SUPPORT = "support"
    ITEM_COUNT = "item_count"
    MATCH_COUNT = "match_count"


class SortDirection(str, Enum):
    ASC = "asc"
    DESC = "desc"
