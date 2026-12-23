import os
from dataclasses import dataclass
from pathlib import Path

_BACKEND_DIR = Path(__file__).resolve().parent.parent
DEV_JWT_SECRET = "dev-only-insecure-default-change-me-0123456789abcdef"


def _load_env_file(path: Path) -> None:
    """Read KEY=VALUE lines from backend/.env. Variables already set in the environment win."""
    if not path.is_file():
        return
    for raw in path.read_text(encoding="utf-8").splitlines():
        line = raw.strip()
        if not line or line.startswith("#") or "=" not in line:
            continue
        key, value = line.split("=", 1)
        key, value = key.strip(), value.strip().strip('"').strip("'")
        if key and value and key not in os.environ:
            os.environ[key] = value


_load_env_file(_BACKEND_DIR / ".env")


@dataclass(frozen=True)
class Settings:
    database_url: str
    jwt_secret: str
    jwt_hours: int
    app_env: str
    frontend_dir: str


def load_settings() -> Settings:
    default_db = (_BACKEND_DIR / "briefready.db").as_posix()
    default_frontend = (_BACKEND_DIR.parent / "frontend" / "dist").as_posix()
    return Settings(
        database_url=os.environ.get("DATABASE_URL") or f"sqlite:///{default_db}",
        jwt_secret=os.environ.get("JWT_SECRET") or DEV_JWT_SECRET,
        jwt_hours=int(os.environ.get("JWT_HOURS") or "24"),
        app_env=os.environ.get("APP_ENV") or "development",
        frontend_dir=os.environ.get("FRONTEND_DIR") or default_frontend,
    )


settings = load_settings()
