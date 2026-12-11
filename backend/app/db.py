"""数据库引擎与会话。"""

from __future__ import annotations

from collections.abc import Iterator
from datetime import datetime

from sqlalchemy import create_engine
from sqlalchemy.engine import Engine
from sqlalchemy.orm import Session, sessionmaker

from app import config

_engine: Engine | None = None
SessionLocal = sessionmaker(autocommit=False, autoflush=False, expire_on_commit=False)


def get_engine() -> Engine:
    global _engine
    if _engine is None:
        url = config.DATABASE_URL
        if not url:
            raise RuntimeError("数据库连接未配置")
        _engine = create_engine(url, pool_pre_ping=True, pool_recycle=1800)
        SessionLocal.configure(bind=_engine)
    return _engine


def configure_engine(engine: Engine) -> None:
    global _engine
    _engine = engine
    SessionLocal.configure(bind=engine)


def init_db() -> None:
    from app.models import Base

    Base.metadata.create_all(get_engine())
    migrate_schema()


def migrate_schema() -> None:
    from sqlalchemy import inspect, text

    engine = get_engine()
    inspector = inspect(engine)
    tables = set(inspector.get_table_names())
    additions = [
        ("commit", "authored_at", "ALTER TABLE `commit` ADD COLUMN authored_at DATETIME NULL"),
        ("dataset_commit", "authored_at", "ALTER TABLE `dataset_commit` ADD COLUMN authored_at DATETIME NULL"),
        ("dataset_commit", "patch_id", "ALTER TABLE `dataset_commit` ADD COLUMN patch_id CHAR(64) NULL"),
        ("prediction", "feature_json", "ALTER TABLE `prediction` ADD COLUMN feature_json JSON NULL"),
    ]
    with engine.begin() as connection:
        for table, column, ddl in additions:
            if table in tables and column not in {item["name"] for item in inspector.get_columns(table)}:
                connection.execute(text(ddl))
        if "commit" in tables:
            indexes = {item["name"] for item in inspector.get_indexes("commit")}
            if "ix_commit_authored_at" not in indexes:
                connection.execute(text("CREATE INDEX ix_commit_authored_at ON `commit` (authored_at)"))
        for table in ("commit", "dataset_commit"):
            if table not in tables:
                continue
            column = next((item for item in inspector.get_columns(table) if item["name"] == "author_name"), None)
            coltype = column["type"] if column is not None else None
            size = getattr(coltype, "length", None)
            if size is not None and size < 512:
                nullable = "" if table == "commit" else " NULL"
                not_null = " NOT NULL" if table == "commit" else nullable
                connection.execute(text(f"ALTER TABLE `{table}` MODIFY author_name VARCHAR(512){not_null}"))


def get_db() -> Iterator[Session]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def naive(value: datetime | None) -> datetime | None:
    if value is None:
        return None
    return value.replace(tzinfo=None) if value.tzinfo else value
