from sqlalchemy import create_engine, event
from sqlalchemy.ext.declarative import declarative_base
from sqlalchemy.orm import sessionmaker

from config import settings


def create_database_engine(database_url: str):
    connect_args = (
        {"check_same_thread": False}
        if database_url.startswith("sqlite")
        else {}
    )
    database_engine = create_engine(database_url, connect_args=connect_args)

    if database_engine.dialect.name == "sqlite":
        @event.listens_for(database_engine, "connect")
        def enable_sqlite_foreign_keys(connection, _connection_record):
            cursor = connection.cursor()
            try:
                violations = cursor.execute("PRAGMA foreign_key_check").fetchall()
                if violations:
                    raise RuntimeError(
                        "SQLite foreign-key integrity violations found: "
                        f"{[tuple(row) for row in violations]}"
                    )
                cursor.execute("PRAGMA foreign_keys=ON")
            finally:
                cursor.close()

    return database_engine


SQLALCHEMY_DATABASE_URL = settings.database_url
engine = create_database_engine(SQLALCHEMY_DATABASE_URL)

SessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=engine)

Base = declarative_base()


def get_db():
    db = SessionLocal()
    try:
        yield db
    finally:
        db.close()


def init_db():
    import models  # noqa: F401 - ensures models are registered
    Base.metadata.create_all(bind=engine)
