import argparse
import sys
from pathlib import Path

BACKEND_ROOT = Path(__file__).resolve().parents[1]
if str(BACKEND_ROOT) not in sys.path:
    sys.path.insert(0, str(BACKEND_ROOT))

from app.core.database import SessionLocal, initialize_database_tables
from app.services.dataset_downloader_service import build_local_ids2018_parquet
from app.services.dataset_profiler_service import profile_parquet_dataset_with_spark
from app.services.spark_session_manager import stop_active_spark_session


def run_download_and_profile_cli() -> None:
    parser = argparse.ArgumentParser(description="Download and profile BCCC-CSE-CIC-IDS2018")
    parser.add_argument("--max-benign", type=int, default=60000)
    parser.add_argument("--max-attack-per-class", type=int, default=20000)
    parser.add_argument("--skip-download", action="store_true")
    args = parser.parse_args()

    initialize_database_tables()
    if args.skip_download:
        from app.core.config import settings

        parquet_path = (
            settings.resolve_storage_path(settings.data_processed_dir)
            / "bccc_cse_cic_ids2018.parquet"
        )
        shard_count = 12
    else:
        summary = build_local_ids2018_parquet(
            max_benign_rows=args.max_benign,
            max_attack_rows_per_class=args.max_attack_per_class,
        )
        parquet_path = Path(summary["parquet_path"])
        shard_count = int(summary["raw_shard_count"])
        print(
            f"[Dataset] Built local parquet: {parquet_path} "
            f"({summary['collected_rows']:,} rows, {summary['collected_columns']} cols)",
            flush=True,
        )

    session = SessionLocal()
    try:
        record = profile_parquet_dataset_with_spark(
            session=session,
            parquet_path=parquet_path,
            raw_shard_count=shard_count,
        )
        print(
            f"[Profiler] Saved dataset '{record.name}' (id={record.id}) -> "
            f"{record.total_records:,} records, {record.total_features} features, "
            f"{len(record.label_distribution.get('classes', []))} classes.",
            flush=True,
        )
    finally:
        session.close()
        stop_active_spark_session()


if __name__ == "__main__":
    run_download_and_profile_cli()
