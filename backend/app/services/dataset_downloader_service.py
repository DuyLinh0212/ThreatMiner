from pathlib import Path
import time
import httpx
import polars as pl

from app.core.config import settings
from app.core.feature_catalog import CURATED_DATASET_COLUMNS

KNOWN_CHUNKS_COUNT = 12


def fetch_huggingface_parquet_urls() -> list[str]:
    try:
        with httpx.Client(timeout=20.0, follow_redirects=True) as client:
            response = client.get(settings.hf_parquet_api_url)
            if response.status_code == 200:
                urls = response.json()
                if isinstance(urls, list) and urls:
                    return [
                        f"https://huggingface.co/datasets/{settings.hf_dataset_repo}/resolve/main/chunk_{idx + 1:02d}.parquet"
                        for idx in range(len(urls))
                    ]
    except Exception:
        pass
    return [
        f"https://huggingface.co/datasets/{settings.hf_dataset_repo}/resolve/main/chunk_{idx + 1:02d}.parquet"
        for idx in range(KNOWN_CHUNKS_COUNT)
    ]


def resolve_direct_cdn_url(url: str) -> str:
    with httpx.Client(timeout=30.0, follow_redirects=True) as client:
        response = client.head(url)
        response.raise_for_status()
        return str(response.url)


def download_raw_parquet_shard(url: str, destination: Path) -> Path:
    destination.parent.mkdir(parents=True, exist_ok=True)
    if destination.exists() and destination.stat().st_size > 0:
        return destination

    with httpx.Client(timeout=300.0, follow_redirects=True) as client:
        with client.stream("GET", url) as response:
            response.raise_for_status()
            with destination.open("wb") as handle:
                for chunk in response.iter_bytes(chunk_size=1024 * 1024):
                    handle.write(chunk)
    return destination


def _extract_single_shard_sample(
    shard_index: int,
    shard_url: str,
    cache_dir: Path,
    max_benign_per_shard: int,
    max_attack_per_class_per_shard: int,
) -> pl.DataFrame | None:
    cache_file = cache_dir / f"extracted_chunk_{shard_index + 1:02d}.parquet"
    if cache_file.exists() and cache_file.stat().st_size > 0:
        print(f"[Dataset] Loaded cached chunk {shard_index + 1:02d} from disk.", flush=True)
        return pl.read_parquet(cache_file)

    cdn_url = resolve_direct_cdn_url(shard_url)
    lazy_frame = pl.scan_parquet(cdn_url)
    available_cols = lazy_frame.collect_schema().names()
    select_cols = [col for col in CURATED_DATASET_COLUMNS if col in available_cols]

    label_counts_df = (
        lazy_frame.select("label")
        .filter(pl.col("label").is_not_null())
        .group_by("label")
        .len()
        .collect()
    )
    label_counts = {
        str(row["label"]): int(row["len"]) for row in label_counts_df.iter_rows(named=True)
    }
    print(f"[Dataset] Chunk {shard_index + 1:02d} classes: {label_counts}", flush=True)

    parts: list[pl.DataFrame] = []
    for label_name, avail in label_counts.items():
        cap = (
            max_benign_per_shard
            if label_name.strip().lower() == "benign"
            else max_attack_per_class_per_shard
        )
        take = min(avail, cap)
        if take <= 0:
            continue

        part = (
            lazy_frame.select(select_cols)
            .filter(pl.col("label") == label_name)
            .head(take)
            .collect()
        )
        if part.height > 0:
            parts.append(part)
            print(f"   + chunk {shard_index + 1:02d} [{label_name}]: +{part.height:,} rows", flush=True)

    if not parts:
        return None

    combined = pl.concat(parts, how="vertical_relaxed")
    combined.write_parquet(cache_file, compression="snappy")
    return combined


def build_local_ids2018_parquet(
    max_benign_rows: int = 60000,
    max_attack_rows_per_class: int = 18000,
    download_small_raw_shards: bool = True,
) -> dict:
    settings.ensure_storage_directories()
    raw_dir = settings.resolve_storage_path(settings.data_raw_dir)
    processed_dir = settings.resolve_storage_path(settings.data_processed_dir)
    output_parquet = processed_dir / "bccc_cse_cic_ids2018.parquet"

    shard_urls = fetch_huggingface_parquet_urls()
    downloaded_raw: list[str] = []

    if download_small_raw_shards:
        for idx in (3, 6):
            if idx < len(shard_urls):
                target = raw_dir / f"shard_{idx:02d}.parquet"
                download_raw_parquet_shard(shard_urls[idx], target)
                downloaded_raw.append(str(target))

    max_benign_per_shard = max(max_benign_rows // 6, 8000)
    collected_frames: list[pl.DataFrame] = []

    for idx, url in enumerate(shard_urls):
        for attempt in range(3):
            try:
                chunk_df = _extract_single_shard_sample(
                    shard_index=idx,
                    shard_url=url,
                    cache_dir=raw_dir,
                    max_benign_per_shard=max_benign_per_shard,
                    max_attack_per_class_per_shard=max_attack_rows_per_class,
                )
                if chunk_df is not None and chunk_df.height > 0:
                    collected_frames.append(chunk_df)
                break
            except Exception as exc:
                print(
                    f"[Dataset] Chunk {idx + 1:02d} attempt {attempt + 1} warning: {exc}",
                    flush=True,
                )
                time.sleep(2 * (attempt + 1))

    if not collected_frames:
        raise RuntimeError("Failed to collect any rows from HuggingFace dataset shards.")

    raw_merged = pl.concat(collected_frames, how="vertical_relaxed").filter(
        pl.col("label").is_not_null()
    )

    balanced_parts: list[pl.DataFrame] = []
    for (label_name,), grp in raw_merged.group_by("label", maintain_order=True):
        cap = (
            max_benign_rows
            if str(label_name).strip().lower() == "benign"
            else max_attack_rows_per_class
        )
        if grp.height > cap:
            grp = grp.sample(n=cap, seed=42, shuffle=True)
        balanced_parts.append(grp)

    final_df = pl.concat(balanced_parts, how="vertical_relaxed").sample(
        fraction=1.0, shuffle=True, seed=42
    )
    final_df.write_parquet(output_parquet, compression="snappy")

    return {
        "parquet_path": str(output_parquet),
        "raw_shard_count": len(shard_urls),
        "downloaded_raw_shards": downloaded_raw,
        "collected_rows": final_df.height,
        "collected_columns": final_df.width,
    }
