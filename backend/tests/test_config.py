import sqlite3
from pathlib import Path

import pytest
from sqlalchemy.engine import make_url

from config import BACKEND_DIR, Settings, normalize_database_url
from database import create_database_engine


def test_default_database_url_is_anchored_to_backend_directory():
    settings = Settings.from_environment({})
    database_path = Path(make_url(settings.database_url).database)

    assert database_path == (BACKEND_DIR / "routerescue.db").resolve()


def test_relative_sqlite_url_is_resolved_from_backend_directory():
    database_url = normalize_database_url("sqlite:///./isolated-test.db")

    assert Path(make_url(database_url).database) == (
        BACKEND_DIR / "isolated-test.db"
    ).resolve()


def test_cors_origins_are_explicit_and_wildcards_are_rejected():
    settings = Settings.from_environment(
        {"CORS_ORIGINS": "http://localhost:3000, https://example.test"}
    )

    assert settings.cors_origins == (
        "http://localhost:3000",
        "https://example.test",
    )
    with pytest.raises(ValueError, match="Invalid CORS origin"):
        Settings.from_environment({"CORS_ORIGINS": "*"})


def test_production_disables_demo_seeding_by_default():
    settings = Settings.from_environment({"APP_ENV": "production"})

    assert settings.enable_demo_seeding is False


def test_production_rejects_enabled_demo_seeding():
    with pytest.raises(ValueError, match="disabled in production"):
        Settings.from_environment(
            {
                "APP_ENV": "production",
                "ENABLE_DEMO_SEEDING": "true",
            }
        )


def test_sqlite_database_engine_enables_foreign_key_checks():
    engine = create_database_engine("sqlite:///:memory:")
    try:
        with engine.connect() as connection:
            assert connection.exec_driver_sql(
                "PRAGMA foreign_keys"
            ).scalar_one() == 1
    finally:
        engine.dispose()


def test_sqlite_database_engine_reports_existing_foreign_key_violations(
    tmp_path,
):
    database_path = tmp_path / "invalid-integrity.db"
    connection = sqlite3.connect(database_path)
    connection.executescript(
        "CREATE TABLE parent (id INTEGER PRIMARY KEY);"
        "CREATE TABLE child (parent_id INTEGER REFERENCES parent(id));"
        "INSERT INTO child (parent_id) VALUES (42);"
    )
    connection.close()

    engine = create_database_engine(f"sqlite:///{database_path.as_posix()}")
    try:
        with pytest.raises(RuntimeError, match="foreign-key integrity violations"):
            engine.connect()
    finally:
        engine.dispose()

    connection = sqlite3.connect(f"file:{database_path.as_posix()}?mode=ro", uri=True)
    try:
        assert list(connection.execute("PRAGMA foreign_key_check")) == [
            ("child", 1, "parent", 0)
        ]
    finally:
        connection.close()
