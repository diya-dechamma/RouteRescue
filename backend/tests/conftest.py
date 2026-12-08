import os
import sys
import tempfile
from pathlib import Path

import pytest


BACKEND_DIR = Path(__file__).resolve().parents[1]
_test_database_directory = tempfile.TemporaryDirectory(prefix="routerescue-tests-")
_test_database_path = Path(_test_database_directory.name) / "application-startup.db"

os.environ["APP_ENV"] = "test"
os.environ["APP_NAME"] = "RouteRescue API"
os.environ["DEBUG"] = "false"
os.environ["CORS_ORIGINS"] = "http://127.0.0.1:3000,http://localhost:3000"
os.environ["ENABLE_DEMO_SEEDING"] = "false"
os.environ["DATABASE_URL"] = f"sqlite:///{_test_database_path.as_posix()}"
sys.path.insert(0, str(BACKEND_DIR))


@pytest.fixture
def api_client(tmp_path):
    from fastapi.testclient import TestClient
    from sqlalchemy.orm import sessionmaker

    from database import Base, create_database_engine, get_db
    from main import app

    test_database = tmp_path / "api-test.db"
    test_engine = create_database_engine(
        f"sqlite:///{test_database.as_posix()}"
    )
    Base.metadata.create_all(bind=test_engine)
    test_session_local = sessionmaker(
        autocommit=False,
        autoflush=False,
        bind=test_engine,
    )

    def override_get_db():
        db = test_session_local()
        try:
            yield db
        finally:
            db.close()

    app.dependency_overrides[get_db] = override_get_db
    try:
        with TestClient(app) as client:
            yield client
    finally:
        app.dependency_overrides.pop(get_db, None)
        test_engine.dispose()


def pytest_sessionfinish(session, exitstatus):
    from database import engine

    engine.dispose()
    _test_database_directory.cleanup()
