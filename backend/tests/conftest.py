"""Pytest fixtures using an isolated SQLite database and temporary upload directory."""

from collections.abc import Generator
from pathlib import Path

from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.core.config import Settings, get_settings
from app.database.base import Base
from app.database.seed import seed_database
from app.database.session import get_db
from app.main import create_app
import app.models  # noqa: F401


@pytest.fixture()
def test_db_session() -> Generator[Session, None, None]:
    engine = create_engine(
        "sqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
        future=True,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(bind=engine, autoflush=False, autocommit=False, expire_on_commit=False)

    with TestingSession() as session:
        seed_database(session)
        yield session

    Base.metadata.drop_all(bind=engine)
    engine.dispose()


@pytest.fixture()
def client(test_db_session: Session, tmp_path: Path) -> Generator[TestClient, None, None]:
    app = create_app()
    test_settings = Settings(
        environment="test",
        database_url="sqlite:///:memory:",
        upload_dir=str(tmp_path / "uploads"),
        max_upload_size_mb=1,
        demo_mode_enabled=True,
        queue_backend="db",
        enable_live_play_search=False,
    )

    def override_get_db() -> Generator[Session, None, None]:
        yield test_db_session

    def override_get_settings() -> Settings:
        return test_settings

    app.dependency_overrides[get_db] = override_get_db
    app.dependency_overrides[get_settings] = override_get_settings

    with TestClient(app) as test_client:
        yield test_client
