import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Mapping
from urllib.parse import urlsplit

from dotenv import load_dotenv
from sqlalchemy.engine import make_url


BACKEND_DIR = Path(__file__).resolve().parent
load_dotenv(BACKEND_DIR / ".env", override=False)


def _parse_bool(name: str, value: str, default: bool) -> bool:
    normalized = value.strip().lower()
    if normalized in {"1", "true", "yes", "on"}:
        return True
    if normalized in {"0", "false", "no", "off"}:
        return False
    raise ValueError(f"{name} must be a boolean value.")


def _parse_origins(value: str) -> tuple[str, ...]:
    try:
        parsed = json.loads(value) if value.lstrip().startswith("[") else value.split(",")
    except json.JSONDecodeError as exc:
        raise ValueError("CORS_ORIGINS must be a comma-separated list or JSON array.") from exc

    if not isinstance(parsed, list) or not parsed:
        raise ValueError("CORS_ORIGINS must contain at least one origin.")

    origins = []
    for item in parsed:
        if not isinstance(item, str):
            raise ValueError("Each CORS origin must be a string.")
        origin = item.strip().rstrip("/")
        parts = urlsplit(origin)
        if (
            not origin
            or origin == "*"
            or parts.scheme not in {"http", "https"}
            or not parts.netloc
            or not parts.hostname
            or "*" in parts.netloc
            or parts.path
            or parts.query
            or parts.fragment
            or parts.username
            or parts.password
        ):
            raise ValueError(f"Invalid CORS origin: {item!r}")
        try:
            parts.port
        except ValueError as exc:
            raise ValueError(f"Invalid CORS origin: {item!r}") from exc
        origins.append(origin)

    return tuple(dict.fromkeys(origins))


def normalize_database_url(database_url: str) -> str:
    url = make_url(database_url)
    if url.get_backend_name() != "sqlite" or not url.database:
        return database_url

    database = url.database
    if database == ":memory:" or database.startswith("file:"):
        return database_url

    database_path = Path(database)
    if not database_path.is_absolute():
        database_path = BACKEND_DIR / database_path

    return url.set(database=database_path.resolve().as_posix()).render_as_string(
        hide_password=False
    )


def _default_database_url() -> str:
    database_path = (BACKEND_DIR / "routerescue.db").resolve().as_posix()
    return f"sqlite:///{database_path}"


@dataclass(frozen=True)
class Settings:
    app_name: str
    app_env: str
    debug: bool
    database_url: str
    cors_origins: tuple[str, ...]
    enable_demo_seeding: bool

    @classmethod
    def from_environment(
        cls, environ: Mapping[str, str] | None = None
    ) -> "Settings":
        values = os.environ if environ is None else environ
        app_env = values.get("APP_ENV", "development").strip().lower()
        seed_default = app_env in {"development", "dev", "local"}
        seed_setting = values.get("ENABLE_DEMO_SEEDING")
        enable_demo_seeding = (
            seed_default
            if seed_setting is None
            else _parse_bool("ENABLE_DEMO_SEEDING", seed_setting, seed_default)
        )
        if app_env in {"production", "prod"} and enable_demo_seeding:
            raise ValueError("Demo seeding must be disabled in production.")

        return cls(
            app_name=values.get("APP_NAME", "RouteRescue API").strip(),
            app_env=app_env,
            debug=_parse_bool("DEBUG", values.get("DEBUG", "false"), False),
            database_url=normalize_database_url(
                values.get("DATABASE_URL") or _default_database_url()
            ),
            cors_origins=_parse_origins(
                values.get(
                    "CORS_ORIGINS",
                    "http://127.0.0.1:3000,http://localhost:3000",
                )
            ),
            enable_demo_seeding=enable_demo_seeding,
        )


def get_settings() -> Settings:
    return Settings.from_environment()


settings = get_settings()
