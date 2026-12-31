from pathlib import Path
from pydantic_settings import BaseSettings, SettingsConfigDict


BASE_PROJECT_DIR = Path(__file__).resolve().parents[3]


class AppSettings(BaseSettings):
    model_config = SettingsConfigDict(
        env_file=str(BASE_PROJECT_DIR / "backend" / ".env"),
        env_file_encoding="utf-8",
        extra="ignore",
    )

    app_env: str = "development"
    api_host: str = "127.0.0.1"
    api_port: int = 8000
    cors_origins: str = "http://localhost:3000,http://127.0.0.1:3000"
    database_url: str = ""

    data_raw_dir: str = "data/raw"
    data_processed_dir: str = "data/processed"
    data_models_dir: str = "data/models"
    data_uploads_dir: str = "data/uploads"
    data_exports_dir: str = "data/exports"

    hf_dataset_repo: str = "init5iv3/BCCC-CSE-CIC-IDS2018"
    hf_parquet_api_url: str = (
        "https://huggingface.co/api/datasets/init5iv3/BCCC-CSE-CIC-IDS2018/parquet/default/train"
    )

    java_home: str = ""
    spark_driver_memory: str = "4g"
    spark_shuffle_partitions: int = 8
    spark_app_name: str = "ThreatMiner-PySpark"

    def resolve_storage_path(self, relative_or_absolute: str) -> Path:
        candidate = Path(relative_or_absolute)
        if candidate.is_absolute():
            return candidate
        return (BASE_PROJECT_DIR / candidate).resolve()

    def get_cors_origin_list(self) -> list[str]:
        return [origin.strip() for origin in self.cors_origins.split(",") if origin.strip()]

    def ensure_storage_directories(self) -> None:
        for path_attr in (
            self.data_raw_dir,
            self.data_processed_dir,
            self.data_models_dir,
            self.data_uploads_dir,
            self.data_exports_dir,
        ):
            self.resolve_storage_path(path_attr).mkdir(parents=True, exist_ok=True)


settings = AppSettings()
