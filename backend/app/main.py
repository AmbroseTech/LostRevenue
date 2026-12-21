from __future__ import annotations

from contextlib import asynccontextmanager

from fastapi import FastAPI, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from sqlalchemy import inspect, text
from sqlalchemy.exc import OperationalError, ProgrammingError

from app.api.v1 import audits, auth, billing, modules, reports, revenue, websites
from app.core.config import get_settings
from app.core.database import Base, SessionLocal, engine
from app.seed import seed_initial_data


def _ensure_schema_columns() -> None:
    inspector = inspect(engine)
    if "users" not in inspector.get_table_names():
        return
    user_cols = {col["name"] for col in inspector.get_columns("users")}
    if "google_sub" not in user_cols:
        try:
            with engine.begin() as conn:
                if engine.dialect.name == "postgresql":
                    conn.execute(text("ALTER TABLE users ADD COLUMN IF NOT EXISTS google_sub VARCHAR(255)"))
                else:
                    conn.execute(text("ALTER TABLE users ADD COLUMN google_sub VARCHAR(255)"))
        except (OperationalError, ProgrammingError):
            refreshed_cols = {col["name"] for col in inspect(engine).get_columns("users")}
            if "google_sub" not in refreshed_cols:
                raise
        with engine.begin() as conn:
            conn.execute(text("CREATE UNIQUE INDEX IF NOT EXISTS ix_users_google_sub ON users (google_sub)"))


@asynccontextmanager
async def lifespan(_app: FastAPI):
    Base.metadata.create_all(bind=engine)
    _ensure_schema_columns()
    db = SessionLocal()
    try:
        seed_initial_data(db)
    finally:
        db.close()
    yield


def create_app() -> FastAPI:
    settings = get_settings()
    app = FastAPI(
        title="LostRevenue API",
        description="Website Conversion Intelligence & Revenue Optimization Platform API",
        version="1.0.0",
        lifespan=lifespan,
    )

    app.add_middleware(
        CORSMiddleware,
        allow_origins=settings.cors_origin_list,
        allow_credentials=True,
        allow_methods=["*"],
        allow_headers=["*"],
    )

    @app.middleware("http")
    async def add_security_headers(request: Request, call_next):
        response: Response = await call_next(request)
        response.headers["X-Content-Type-Options"] = "nosniff"
        response.headers["X-Frame-Options"] = "DENY"
        response.headers["Referrer-Policy"] = "strict-origin-when-cross-origin"
        response.headers["Permissions-Policy"] = "geolocation=(), microphone=(), camera=()"
        return response

    @app.get("/health", tags=["Health"])
    def health():
        return {"status": "ok", "service": "lostrevenue-backend"}

    api_prefix = "/api/v1"
    app.include_router(auth.router, prefix=api_prefix)
    app.include_router(websites.router, prefix=api_prefix)
    app.include_router(audits.router, prefix=api_prefix)
    app.include_router(revenue.router, prefix=api_prefix)
    app.include_router(reports.router, prefix=api_prefix)
    app.include_router(billing.router, prefix=api_prefix)
    app.include_router(modules.router, prefix=api_prefix)

    return app


app = create_app()
