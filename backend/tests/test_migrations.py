import sqlite3
from pathlib import Path

from alembic import command
from alembic.config import Config

from config import BACKEND_DIR


def test_baseline_migration_creates_existing_schema_on_fresh_database(
    tmp_path, monkeypatch
):
    database_path = tmp_path / "fresh-migration.db"
    monkeypatch.setenv(
        "DATABASE_URL",
        f"sqlite:///{database_path.as_posix()}",
    )

    alembic_config = Config(str(BACKEND_DIR / "alembic.ini"))
    alembic_config.set_main_option(
        "script_location",
        str(BACKEND_DIR / "alembic"),
    )
    command.upgrade(alembic_config, "head")
    command.check(alembic_config)

    connection = sqlite3.connect(database_path)
    try:
        tables = {
            row[0]
            for row in connection.execute(
                "SELECT name FROM sqlite_master "
                "WHERE type='table' AND name NOT LIKE 'sqlite_%'"
            )
        }
        assert tables == {
            "alembic_version",
            "assignments",
            "emergency_teams",
            "incidents",
            "resource_allocations",
            "roads",
        }
        assert list(connection.execute("PRAGMA foreign_key_list(assignments)"))
        assert list(connection.execute("PRAGMA foreign_key_list(resource_allocations)"))
        assert connection.execute(
            "SELECT version_num FROM alembic_version"
        ).fetchone() == ("0001_baseline",)
    finally:
        connection.close()
