import os
import sys
from threading import Lock
from pyspark.sql import SparkSession

from app.core.config import settings

_spark_lock = Lock()
_spark_session: SparkSession | None = None


def configure_spark_environment() -> None:
    if settings.java_home and os.path.isdir(settings.java_home):
        os.environ["JAVA_HOME"] = settings.java_home
        java_bin = os.path.join(settings.java_home, "bin")
        current_path = os.environ.get("PATH", "")
        if java_bin not in current_path:
            os.environ["PATH"] = f"{java_bin}{os.pathsep}{current_path}"

    os.environ["PYSPARK_PYTHON"] = sys.executable
    os.environ["PYSPARK_DRIVER_PYTHON"] = sys.executable


def get_or_create_spark_session() -> SparkSession:
    global _spark_session
    with _spark_lock:
        if _spark_session is not None:
            try:
                _ = _spark_session.sparkContext.applicationId
                return _spark_session
            except Exception:
                _spark_session = None

        configure_spark_environment()
        _spark_session = (
            SparkSession.builder.appName(settings.spark_app_name)
            .master("local[*]")
            .config("spark.driver.memory", settings.spark_driver_memory)
            .config("spark.sql.shuffle.partitions", str(settings.spark_shuffle_partitions))
            .config("spark.sql.execution.arrow.pyspark.enabled", "true")
            .config("spark.ui.enabled", "false")
            .config("spark.sql.parquet.enableVectorizedReader", "true")
            .getOrCreate()
        )
        _spark_session.sparkContext.setLogLevel("ERROR")
        return _spark_session


def stop_active_spark_session() -> None:
    global _spark_session
    with _spark_lock:
        if _spark_session is not None:
            try:
                _spark_session.stop()
            finally:
                _spark_session = None
