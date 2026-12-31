from collections.abc import Generator
from sqlalchemy import create_engine, text
from sqlalchemy.orm import DeclarativeBase, Session, sessionmaker

from app.core.config import settings


class Base(DeclarativeBase):
    pass


engine = create_engine(
    settings.database_url,
    pool_pre_ping=True,
    future=True,
)

SessionLocal = sessionmaker(
    autocommit=False,
    autoflush=False,
    bind=engine,
    class_=Session,
)


def get_database_session() -> Generator[Session, None, None]:
    session = SessionLocal()
    try:
        yield session
    finally:
        session.close()


def initialize_database_tables() -> None:
    from app.models import entities  # noqa: F401

    Base.metadata.create_all(bind=engine)
    with engine.begin() as conn:
        for ddl in (
            "ALTER TABLE mining_models ADD COLUMN IF NOT EXISTS class_balanced_mining BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE mining_models ADD COLUMN IF NOT EXISTS enable_cba_pruning BOOLEAN NOT NULL DEFAULT FALSE",
            "ALTER TABLE mining_models ADD COLUMN IF NOT EXISTS hierarchical_two_stage BOOLEAN NOT NULL DEFAULT FALSE",
        ):
            conn.execute(text(ddl))
