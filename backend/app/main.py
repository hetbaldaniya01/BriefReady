import os

from fastapi import FastAPI, HTTPException
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from fastapi.staticfiles import StaticFiles

from . import models  # noqa: F401  registers tables with SQLAlchemy
from .api import auth, dashboard, projects, shared
from .config import DEV_JWT_SECRET, settings
from .database import Base, engine


def create_app() -> FastAPI:
    if settings.app_env == "production" and settings.jwt_secret == "dev-only-change-me-use-a-long-random-secret-key":
        raise RuntimeError("Set JWT_SECRET before running BriefReady in production.")

    Base.metadata.create_all(bind=engine)

    app = FastAPI(
        title="BriefReady API",
        version="1.0.0",
        description="Requirement analysis and client collaboration API. Sign in via /api/auth/login, then use the Authorize button.",
    )
    origins = [o.strip() for o in os.environ.get("CORS_ORIGINS", "http://localhost:5173").split(",") if o.strip()]
    app.add_middleware(CORSMiddleware, allow_origins=origins, allow_methods=["*"], allow_headers=["*"])

    app.include_router(auth.router, prefix="/api/auth")
    app.include_router(projects.router, prefix="/api")
    app.include_router(dashboard.router, prefix="/api")
    app.include_router(shared.router, prefix="/api")

    @app.get("/api/health", tags=["system"])
    def health():
        return {"status": "ok", "ai_configured": bool(os.environ.get("LLM_API_KEY"))}

    dist = os.path.abspath(settings.frontend_dir)
    index_file = os.path.join(dist, "index.html")
    if os.path.isfile(index_file):
        assets_dir = os.path.join(dist, "assets")
        if os.path.isdir(assets_dir):
            app.mount("/assets", StaticFiles(directory=assets_dir), name="assets")

        @app.get("/{full_path:path}", include_in_schema=False)
        def single_page_app(full_path: str):
            if full_path.startswith("api/"):
                raise HTTPException(404, "Not found.")
            candidate = os.path.abspath(os.path.join(dist, full_path))
            if full_path and candidate.startswith(dist + os.sep) and os.path.isfile(candidate):
                return FileResponse(candidate)
            return FileResponse(index_file)

    return app


app = create_app()
