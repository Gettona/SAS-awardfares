from collections.abc import Generator

from sqlalchemy import text
from sqlmodel import SQLModel, Session, create_engine

from app.core.config import get_settings


settings = get_settings()
connect_args = {"check_same_thread": False} if settings.database_url.startswith("sqlite") else {}
engine = create_engine(settings.database_url, echo=False, connect_args=connect_args)


def create_db_and_tables() -> None:
    SQLModel.metadata.create_all(engine)
    ensure_sqlite_columns()


def ensure_sqlite_columns() -> None:
    if not settings.database_url.startswith("sqlite"):
        return

    expected = {
        "availabilityresult": {
            "notes": "TEXT",
            "eurobonus_status": "TEXT DEFAULT 'unknown'",
        },
        "providerrun": {
            "searches_attempted": "INTEGER DEFAULT 0",
            "searches_succeeded": "INTEGER DEFAULT 0",
            "searches_failed": "INTEGER DEFAULT 0",
            "manual_action_required": "BOOLEAN DEFAULT 0",
            "screenshot_path": "TEXT",
            "html_snapshot_path": "TEXT",
            "provider_errors_json": "TEXT DEFAULT '[]'",
        },
    }

    with engine.begin() as connection:
        for table_name, columns in expected.items():
            existing = {
                row[1]
                for row in connection.execute(text(f"PRAGMA table_info({table_name})")).fetchall()
            }
            for column_name, ddl in columns.items():
                if column_name not in existing:
                    connection.execute(text(f"ALTER TABLE {table_name} ADD COLUMN {column_name} {ddl}"))


def get_session() -> Generator[Session, None, None]:
    with Session(engine) as session:
        yield session
