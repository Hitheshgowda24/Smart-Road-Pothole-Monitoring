"""FastAPI application factory and local application instance."""

from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles
from sqlalchemy import text

from ai_service.maintenance import MaintenancePredictor
from ai_service.vision import UltralyticsRDDAdapter

from .config import Settings
from .database import Base, make_engine, make_session_factory
from .routers import auth, detections, inventory, maintenance, operations, repairs, telemetry
from .seed import seed_development


def create_app(settings: Settings | None = None) -> FastAPI:
    settings = settings or Settings.from_env()
    engine = make_engine(settings.database_url)
    session_factory = make_session_factory(engine)

    @asynccontextmanager
    async def lifespan(application: FastAPI):
        settings.upload_dir.joinpath("original").mkdir(parents=True, exist_ok=True)
        settings.upload_dir.joinpath("annotated").mkdir(parents=True, exist_ok=True)
        Base.metadata.create_all(engine)
        if settings.seed_development_data:
            with session_factory() as db:
                seed_development(db, settings.api_key_pepper)
        yield
        engine.dispose()

    app = FastAPI(title="Smart Road Monitoring API", version="1.0.0", lifespan=lifespan)
    app.add_middleware(
        CORSMiddleware,
        allow_origins=list(settings.cors_origins),
        allow_credentials=True,
        allow_methods=["GET", "POST", "PATCH", "OPTIONS"],
        allow_headers=["Authorization", "Content-Type", "X-API-Key"],
        expose_headers=["Content-Disposition"],
    )
    app.state.settings = settings
    app.state.engine = engine
    app.state.session_factory = session_factory
    app.state.vision_adapter = UltralyticsRDDAdapter(settings.rdd_weights_path)
    app.state.maintenance_predictor = MaintenancePredictor(settings.maintenance_model_path)
    app.mount("/media", StaticFiles(directory=str(settings.upload_dir), check_dir=False), name="media")

    prefix = "/api/v1"
    for router in (auth.router, inventory.devices, inventory.segments, telemetry.router, detections.router, maintenance.router, repairs.router, operations.alerts, operations.analytics, operations.reports):
        app.include_router(router, prefix=prefix)

    @app.get("/health", tags=["health"])
    def health():
        database = "ok"
        try:
            with engine.connect() as connection:
                connection.execute(text("SELECT 1"))
        except Exception:
            database = "unavailable"
        return {
            "status": "ok" if database == "ok" else "degraded",
            "database": database,
            "vision_model": "available" if app.state.vision_adapter.available else "model_unavailable",
            "maintenance_model": "configured" if settings.maintenance_model_path and Path(settings.maintenance_model_path).is_file() else "rule_baseline",
        }

    return app


app = create_app()
