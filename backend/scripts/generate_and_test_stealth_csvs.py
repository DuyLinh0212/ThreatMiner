import sys
from pathlib import Path
import httpx
import polars as pl

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.config import settings
from app.core.database import SessionLocal
from app.models.entities import MiningModelRecord


def sample_class_rows(df: pl.DataFrame, label_name: str, count: int, seed: int) -> pl.DataFrame:
    subset = df.filter(pl.col("label") == label_name)
    if subset.height == 0:
        return subset
    return subset.sample(n=min(count, subset.height), seed=seed, shuffle=True)


def build_stealth_attack_scenarios(test_df: pl.DataFrame) -> list[tuple[str, pl.DataFrame]]:
    return [
        (
            "01_stealth_1pct_needle_in_haystack.csv",
            pl.concat(
                [
                    sample_class_rows(test_df, "Benign", 1980, 11),
                    sample_class_rows(test_df, "Infiltration", 1, 11),
                    sample_class_rows(test_df, "SQL_Injection", 4, 11),
                    sample_class_rows(test_df, "Brute_Force_XSS", 4, 11),
                    sample_class_rows(test_df, "Brute_Force_Web", 4, 11),
                    sample_class_rows(test_df, "DoS_Slowloris", 4, 11),
                    sample_class_rows(test_df, "Bot", 3, 11),
                ],
                how="vertical_relaxed",
            ).sample(fraction=1.0, shuffle=True, seed=11),
        ),
        (
            "02_low_and_slow_stealth_dos.csv",
            pl.concat(
                [
                    sample_class_rows(test_df, "Benign", 600, 22),
                    sample_class_rows(test_df, "DoS_Slowloris", 250, 22),
                    sample_class_rows(test_df, "DoS_Golden_Eye", 150, 22),
                ],
                how="vertical_relaxed",
            ).sample(fraction=1.0, shuffle=True, seed=22),
        ),
        (
            "03_layer7_rare_web_attacks_port80.csv",
            pl.concat(
                [
                    sample_class_rows(test_df, "Benign", 336, 33),
                    sample_class_rows(test_df, "Brute_Force_Web", 161, 33),
                    sample_class_rows(test_df, "Brute_Force_XSS", 70, 33),
                    sample_class_rows(test_df, "SQL_Injection", 32, 33),
                    sample_class_rows(test_df, "Infiltration", 1, 33),
                ],
                how="vertical_relaxed",
            ).sample(fraction=1.0, shuffle=True, seed=33),
        ),
        (
            "04_ambiguous_port21_and_c2_botnet.csv",
            pl.concat(
                [
                    sample_class_rows(test_df, "Benign", 400, 44),
                    sample_class_rows(test_df, "DoS_SlowHTTP", 250, 44),
                    sample_class_rows(test_df, "Brute_Force_FTP", 250, 44),
                    sample_class_rows(test_df, "Bot", 150, 44),
                    sample_class_rows(test_df, "Brute_Force_SSH", 150, 44),
                ],
                how="vertical_relaxed",
            ).sample(fraction=1.0, shuffle=True, seed=44),
        ),
    ]


def audit_uploaded_detection_against_truth(
    client: httpx.Client, job_id: int, actual_labels: list[str]
) -> dict:
    flows: list[dict] = []
    page = 1
    while True:
        resp = client.get(f"/api/detection/{job_id}/flows?page={page}&page_size=100").json()
        flows.extend(resp["flows"])
        if len(flows) >= resp["total"] or not resp["flows"]:
            break
        page += 1

    tp_atk = fp_atk = fn_atk = uncov_atk = exact_atk = ml_fb = 0
    per_class: dict[str, list[int]] = {}
    for flow, actual in zip(flows, actual_labels):
        is_atk = actual.lower() != "benign"
        verdict = flow["verdict"]
        pred = flow["predicted_label"]
        if flow["matched_rule_code"] == "ML-FALLBACK":
            ml_fb += 1
        if is_atk:
            per_class.setdefault(actual, [0, 0, 0])
            per_class[actual][0] += 1
            if verdict == "predicted_attack":
                tp_atk += 1
                per_class[actual][1] += 1
                if pred == actual:
                    exact_atk += 1
                    per_class[actual][2] += 1
            elif verdict == "uncovered":
                uncov_atk += 1
            else:
                fn_atk += 1
        elif verdict == "predicted_attack":
            fp_atk += 1

    tot_atk = sum(1 for lbl in actual_labels if lbl.lower() != "benign")
    tot_ben = len(actual_labels) - tot_atk
    return {
        "tot_atk": tot_atk,
        "tp": tp_atk,
        "exact": exact_atk,
        "fp": fp_atk,
        "fn": fn_atk,
        "uncov_atk": uncov_atk,
        "ml_fb": ml_fb,
        "det_rate": (tp_atk / max(tot_atk, 1)) * 100.0,
        "exact_rate": (exact_atk / max(tot_atk, 1)) * 100.0,
        "fpr": (fp_atk / max(tot_ben, 1)) * 100.0,
        "prec": (tp_atk / max(tp_atk + fp_atk, 1)) * 100.0,
        "per_class": per_class,
    }


def run_stealth_csv_stress_suite() -> None:
    session = SessionLocal()
    try:
        pure_model = (
            session.query(MiningModelRecord)
            .filter(MiningModelRecord.name == "FP-Growth + CBA/CMAR — Thuần luật tối ưu (55 luật)")
            .first()
        )
        hybrid_model = (
            session.query(MiningModelRecord)
            .filter(
                MiningModelRecord.name == "Hybrid SOC 2 tầng — Khuyên dùng (47 luật + ML Fallback)"
            )
            .first()
        )
    finally:
        session.close()

    if not pure_model or not hybrid_model:
        raise RuntimeError("Required Package 1 & Package 2 models not found in PostgreSQL.")

    test_df = pl.read_parquet(Path(hybrid_model.test_split_path))
    keep_cols = list(
        dict.fromkeys(
            [
                c
                for c in ["flow_id", "timestamp", "src_ip", "dst_ip", *hybrid_model.selected_features]
                if c in test_df.columns
            ]
        )
    )
    out_dir = settings.resolve_storage_path(settings.data_exports_dir) / "stress_test_csvs"
    out_dir.mkdir(parents=True, exist_ok=True)

    scenarios = build_stealth_attack_scenarios(test_df)
    client = httpx.Client(base_url=f"http://{settings.api_host}:{settings.api_port}", timeout=120.0)

    for fname, df_sc in scenarios:
        csv_path = out_dir / fname
        csv_bytes = df_sc.select(keep_cols).write_csv().encode("utf-8")
        csv_path.write_bytes(csv_bytes)
        actuals = df_sc["label"].to_list()
        atk_cnt = sum(1 for lbl in actuals if lbl.lower() != "benign")
        print("=" * 64, flush=True)
        print(f"SCENARIO: {fname} ({df_sc.height} flows, {atk_cnt} real attacks)", flush=True)
        print(f"Saved CSV: {csv_path}", flush=True)

        for tag, model_id, fallback_flag in [
            ("PURE_CBA_CMAR", pure_model.id, "false"),
            ("HYBRID_SOC", hybrid_model.id, "true"),
        ]:
            resp = client.post(
                "/api/detection/upload",
                data={
                    "mining_model_id": str(model_id),
                    "conflict_strategy": "cmar_weighted_voting",
                    "enable_ml_fallback": fallback_flag,
                },
                files={"file": (f"{tag.lower()}_{fname}", csv_bytes, "text/csv")},
            )
            resp.raise_for_status()
            job = resp.json()
            res = audit_uploaded_detection_against_truth(client, job["id"], actuals)
            print(
                f"  [{tag}] job=#{job['id']} | Detected={res['tp']}/{res['tot_atk']} ({res['det_rate']:.1f}%) "
                f"| ExactClass={res['exact']}/{res['tot_atk']} ({res['exact_rate']:.1f}%) "
                f"| Prec={res['prec']:.1f}% | FalseAlarms={res['fp']} (FPR={res['fpr']:.2f}%) "
                f"| UncovAtk={res['uncov_atk']} | ML_Fallback={res['ml_fb']}",
                flush=True,
            )
            for cls_name, (tot_c, det_c, ex_c) in res["per_class"].items():
                print(
                    f"     -> {cls_name:18s}: detected={det_c}/{tot_c}, exact_label={ex_c}/{tot_c}",
                    flush=True,
                )


if __name__ == "__main__":
    run_stealth_csv_stress_suite()
