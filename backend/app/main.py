from contextlib import asynccontextmanager
from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.api.routes_datasets import router as datasets_router
from app.api.routes_detection import router as detection_router
from app.api.routes_evaluation import router as evaluation_router
from app.api.routes_knowledge import router as knowledge_router
from app.api.routes_mining import router as mining_router
from app.api.routes_overview import router as overview_router
from app.api.routes_reports import router as reports_router
from app.core.config import settings
from app.core.database import initialize_database_tables
from app.services.spark_session_manager import stop_active_spark_session


@asynccontextmanager
async def manage_application_lifespan(_: FastAPI):
    settings.ensure_storage_directories()
    initialize_database_tables()
    yield
    stop_active_spark_session()


def create_threatminer_application() -> FastAPI:
    app = FastAPI(
        title="ThreatMiner Cybersecurity Pattern Mining API",
        version="1.0.0",
        lifespan=manage_application_lifespan,
    )
    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.get_cors_origin_list(),
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    app.include_router(overview_router)
    app.include_router(datasets_router)
    app.include_router(knowledge_router)
    app.include_router(mining_router)
    app.include_router(evaluation_router)
    app.include_router(detection_router)
    app.include_router(reports_router)

    @app.get("/api/health", tags=["Health"])
    def check_api_health_status() -> dict:
        return {"status": "operational", "service": "threatminer-api"}

    return app


app = create_threatminer_application()
