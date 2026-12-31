import csv
import io
import json
from reportlab.lib import colors
from reportlab.lib.pagesizes import A4
from reportlab.lib.styles import ParagraphStyle, getSampleStyleSheet
from reportlab.lib.units import cm
from reportlab.platypus import Paragraph, SimpleDocTemplate, Spacer, Table, TableStyle
from sqlalchemy.orm import Session

from app.core.enums import ReportEntityType, ReportFormat
from app.repositories.detection_repository import (
    get_upload_job_by_id,
    query_detection_flows_by_upload,
)
from app.repositories.evaluation_repository import get_evaluation_by_id
from app.repositories.mining_repository import (
    get_all_rules_for_model,
    get_mining_model_by_id,
)


def export_model_rules_payload(
    session: Session, model_id: int, fmt: ReportFormat
) -> tuple[bytes, str, str]:
    model = get_mining_model_by_id(session, model_id)
    if not model:
        raise ValueError(f"Mining model {model_id} not found.")
    rules = get_all_rules_for_model(session, model_id)

    if fmt == ReportFormat.JSON:
        payload = {
            "model": {
                "id": model.id,
                "name": model.name,
                "version": model.version,
                "algorithm": model.algorithm,
                "min_support": model.min_support,
                "min_confidence": model.min_confidence,
                "min_lift": model.min_lift,
                "selected_features": model.selected_features,
                "discretization_thresholds": model.discretization_thresholds,
            },
            "rules": [
                {
                    "rule_code": r.rule_code,
                    "antecedents": r.antecedents,
                    "consequent_label": r.consequent_label,
                    "item_count": r.item_count,
                    "support": r.support,
                    "confidence": r.confidence,
                    "lift": r.lift,
                    "conviction": r.conviction,
                    "match_count": r.match_count,
                }
                for r in rules
            ],
        }
        return (
            json.dumps(payload, indent=2).encode("utf-8"),
            "application/json",
            f"threatminer_model_{model.id}_rules.json",
        )

    if fmt == ReportFormat.CSV:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "rule_code",
                "antecedents",
                "consequent_label",
                "item_count",
                "support",
                "confidence",
                "lift",
                "conviction",
                "match_count",
            ]
        )
        for r in rules:
            writer.writerow(
                [
                    r.rule_code,
                    " + ".join(r.antecedents),
                    r.consequent_label,
                    r.item_count,
                    r.support,
                    r.confidence,
                    r.lift,
                    r.conviction,
                    r.match_count,
                ]
            )
        return (
            buf.getvalue().encode("utf-8"),
            "text/csv",
            f"threatminer_model_{model.id}_rules.csv",
        )

    pdf_bytes = _render_pdf_summary(
        title=f"ThreatMiner Association Rule Report — {model.name} ({model.version})",
        metadata_rows=[
            ["Algorithm", model.algorithm, "Discretization", f"{model.discretization_method} ({model.bin_count} bins)"],
            ["Min Support", f"{model.min_support:.4f}", "Min Confidence", f"{model.min_confidence:.2%}"],
            ["Total Rules", str(model.rule_count), "Max Lift", f"{model.max_lift:.3f}"],
        ],
        table_header=["Code", "Antecedents", "Target", "Supp", "Conf", "Lift"],
        table_rows=[
            [
                r.rule_code,
                " + ".join(r.antecedents)[:52],
                r.consequent_label,
                f"{r.support:.4f}",
                f"{r.confidence:.2%}",
                f"{r.lift:.2f}",
            ]
            for r in rules[:40]
        ],
    )
    return pdf_bytes, "application/pdf", f"threatminer_model_{model.id}_report.pdf"


def export_evaluation_report_payload(
    session: Session, evaluation_id: int, fmt: ReportFormat
) -> tuple[bytes, str, str]:
    ev = get_evaluation_by_id(session, evaluation_id)
    if not ev:
        raise ValueError(f"Evaluation {evaluation_id} not found.")
    per_class = ev.per_class_metrics.get("rows", [])

    if fmt == ReportFormat.JSON:
        payload = {
            "evaluation_id": ev.id,
            "model_name": ev.mining_model.name if ev.mining_model else "",
            "conflict_strategy": ev.conflict_strategy,
            "metrics": {
                "accuracy": ev.accuracy,
                "precision": ev.precision,
                "recall": ev.recall,
                "f1_score": ev.f1_score,
                "macro_f1": ev.macro_f1,
                "false_positive_rate": ev.false_positive_rate,
                "coverage": ev.coverage,
            },
            "per_class_metrics": per_class,
            "baseline_comparisons": ev.baseline_comparisons.get("models", []),
            "confusion_matrix": ev.confusion_matrix,
        }
        return (
            json.dumps(payload, indent=2).encode("utf-8"),
            "application/json",
            f"threatminer_evaluation_{ev.id}.json",
        )

    if fmt == ReportFormat.CSV:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(["label", "support_count", "precision", "recall", "f1_score"])
        for row in per_class:
            writer.writerow(
                [row["label"], row["support_count"], row["precision"], row["recall"], row["f1_score"]]
            )
        return (
            buf.getvalue().encode("utf-8"),
            "text/csv",
            f"threatminer_evaluation_{ev.id}.csv",
        )

    pdf_bytes = _render_pdf_summary(
        title=f"ThreatMiner Evaluation Report — #{ev.id}",
        metadata_rows=[
            ["Model", ev.mining_model.name if ev.mining_model else "-", "Test Flows", f"{ev.test_record_count:,}"],
            ["Accuracy", f"{ev.accuracy:.2%}", "Macro-F1", f"{ev.macro_f1:.2%}"],
            ["Precision / Recall", f"{ev.precision:.2%} / {ev.recall:.2%}", "FPR / Coverage", f"{ev.false_positive_rate:.2%} / {ev.coverage:.2%}"],
        ],
        table_header=["Traffic Class", "Support", "Precision", "Recall", "F1-Score"],
        table_rows=[
            [
                row["label"],
                str(row["support_count"]),
                f"{row['precision']:.2%}",
                f"{row['recall']:.2%}",
                f"{row['f1_score']:.2%}",
            ]
            for row in per_class
        ],
    )
    return pdf_bytes, "application/pdf", f"threatminer_evaluation_{ev.id}.pdf"


def export_detection_report_payload(
    session: Session, upload_id: int, fmt: ReportFormat
) -> tuple[bytes, str, str]:
    job = get_upload_job_by_id(session, upload_id)
    if not job:
        raise ValueError(f"Detection job {upload_id} not found.")
    flows, _, _ = query_detection_flows_by_upload(session, upload_id, page=1, page_size=5000)

    if fmt == ReportFormat.JSON:
        payload = {
            "upload_job_id": job.id,
            "filename": job.original_filename,
            "has_ground_truth_label": job.has_ground_truth_label,
            "summary": {
                "total_flows": job.total_flows,
                "suspicious_flows": job.suspicious_flows,
                "normal_flows": job.normal_flows,
                "uncovered_flows": job.uncovered_flows,
            },
            "triggered_rules_summary": job.triggered_rules_summary,
            "attack_distribution": job.attack_distribution,
            "labeled_metrics": job.labeled_metrics,
        }
        return (
            json.dumps(payload, indent=2).encode("utf-8"),
            "application/json",
            f"threatminer_detection_{job.id}.json",
        )

    if fmt == ReportFormat.CSV:
        buf = io.StringIO()
        writer = csv.writer(buf)
        writer.writerow(
            [
                "row_index",
                "flow_identifier",
                "src_ip",
                "dst_ip",
                "protocol",
                "verdict",
                "predicted_label",
                "matched_rule_code",
                "confidence",
                "lift",
                "matched_antecedents",
            ]
        )
        for f in flows:
            writer.writerow(
                [
                    f.row_index,
                    f.flow_identifier,
                    f.src_ip or "",
                    f.dst_ip or "",
                    f.protocol or "",
                    f.verdict,
                    f.predicted_label,
                    f.matched_rule_code or "",
                    f.matched_rule_confidence or "",
                    f.matched_rule_lift or "",
                    " + ".join(f.matched_antecedents or []),
                ]
            )
        return (
            buf.getvalue().encode("utf-8"),
            "text/csv",
            f"threatminer_detection_{job.id}.csv",
        )

    pdf_bytes = _render_pdf_summary(
        title=f"ThreatMiner CSV Detection Report — {job.original_filename}",
        metadata_rows=[
            ["Total Flows", f"{job.total_flows:,}", "Suspicious", f"{job.suspicious_flows:,}"],
            ["Normal / No Alert", f"{job.normal_flows:,}", "Uncovered", f"{job.uncovered_flows:,}"],
            ["Ground Truth Label", "Present" if job.has_ground_truth_label else "Unlabeled CSV", "Model", job.mining_model.name if job.mining_model else "-"],
        ],
        table_header=["Rule", "Target Attack", "Matched Flows", "Conf", "Lift"],
        table_rows=[
            [
                item["rule_code"],
                item["consequent_label"],
                str(item["matched_records"]),
                f"{item['confidence']:.2%}",
                f"{item['lift']:.2f}",
            ]
            for item in (job.triggered_rules_summary or [])[:25]
        ],
    )
    return pdf_bytes, "application/pdf", f"threatminer_detection_{job.id}.pdf"


def export_report_by_composite_id(
    session: Session, report_id: str, fmt: ReportFormat
) -> tuple[bytes, str, str]:
    parts = report_id.split("-", 1)
    if len(parts) != 2 or not parts[1].isdigit():
        raise ValueError("Invalid report identifier format.")
    prefix, raw_id = parts[0], int(parts[1])
    if prefix == ReportEntityType.MINING_MODEL.value or prefix == "model":
        return export_model_rules_payload(session, raw_id, fmt)
    if prefix == ReportEntityType.EVALUATION.value or prefix == "eval":
        return export_evaluation_report_payload(session, raw_id, fmt)
    if prefix == ReportEntityType.DETECTION.value or prefix == "detect":
        return export_detection_report_payload(session, raw_id, fmt)
    raise ValueError(f"Unsupported report type prefix: {prefix}")


def _render_pdf_summary(
    title: str,
    metadata_rows: list[list[str]],
    table_header: list[str],
    table_rows: list[list[str]],
) -> bytes:
    buffer = io.BytesIO()
    doc = SimpleDocTemplate(
        buffer,
        pagesize=A4,
        leftMargin=1.5 * cm,
        rightMargin=1.5 * cm,
        topMargin=1.5 * cm,
        bottomMargin=1.5 * cm,
    )
    styles = getSampleStyleSheet()
    title_style = ParagraphStyle(
        "ThreatMinerTitle",
        parent=styles["Heading1"],
        fontSize=15,
        textColor=colors.HexColor("#1E293B"),
        spaceAfter=12,
    )

    elements = [Paragraph(title, title_style), Spacer(1, 6)]
    meta_table = Table(metadata_rows, hAlign="LEFT")
    meta_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (0, -1), colors.HexColor("#EEF2FF")),
                ("BACKGROUND", (2, 0), (2, -1), colors.HexColor("#EEF2FF")),
                ("GRID", (0, 0), (-1, -1), 0.4, colors.HexColor("#CBD5E1")),
                ("FONTSIZE", (0, 0), (-1, -1), 8.5),
                ("PADDING", (0, 0), (-1, -1), 6),
            ]
        )
    )
    elements.extend([meta_table, Spacer(1, 14)])

    data_rows = [table_header] + (table_rows if table_rows else [["No data available"] + [""] * (len(table_header) - 1)])
    data_table = Table(data_rows, repeatRows=1, hAlign="LEFT")
    data_table.setStyle(
        TableStyle(
            [
                ("BACKGROUND", (0, 0), (-1, 0), colors.HexColor("#1E1B4B")),
                ("TEXTCOLOR", (0, 0), (-1, 0), colors.white),
                ("FONTSIZE", (0, 0), (-1, -1), 8),
                ("GRID", (0, 0), (-1, -1), 0.3, colors.HexColor("#CBD5E1")),
                ("ROWBACKGROUNDS", (0, 1), (-1, -1), [colors.white, colors.HexColor("#F8FAFC")]),
                ("PADDING", (0, 0), (-1, -1), 5),
            ]
        )
    )
    elements.append(data_table)
    doc.build(elements)
    return buffer.getvalue()
