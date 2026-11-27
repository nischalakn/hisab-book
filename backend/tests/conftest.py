"""Pytest fixtures using an isolated in-memory SQLite database."""

from collections.abc import Generator
import uuid
from fastapi.testclient import TestClient
import pytest
from sqlalchemy import create_engine
from sqlalchemy.orm import Session, sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import get_db
from app.main import app
from app.models import Base
from app.models.finance import Category


@pytest.fixture()
def db_session() -> Generator[Session, None, None]:
    """Create a fresh in-memory SQLite database per test."""
    engine = create_engine(
        "sqlite+pysqlite:///:memory:",
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    Base.metadata.create_all(bind=engine)
    TestingSession = sessionmaker(autocommit=False, autoflush=False, bind=engine, class_=Session)
    session = TestingSession()

    # Seed system default categories
    defaults = [
        ("Food", "restaurant", "#ef4444"),
        ("Transport", "directions_car", "#3b82f6"),
        ("Entertainment", "movie", "#a855f7"),
        ("Bills", "receipt_long", "#f59e0b"),
        ("Shopping", "shopping_bag", "#ec4899"),
        ("Health", "medical_services", "#10b981"),
        ("Other", "category", "#64748b"),
    ]
    for idx, (name, icon, color) in enumerate(defaults, start=1):
        session.add(
            Category(
                id=uuid.UUID(f"a1111111-1111-1111-1111-11111111110{idx}"),
                user_id=None,
                name=name,
                icon=icon,
                color=color,
            )
        )
    session.commit()

    try:
        yield session
    finally:
        session.close()
        Base.metadata.drop_all(bind=engine)


@pytest.fixture()
def client(db_session: Session) -> Generator[TestClient, None, None]:
    """FastAPI TestClient wired to the isolated test DB session."""
    def _override_get_db() -> Generator[Session, None, None]:
        yield db_session

    app.dependency_overrides[get_db] = _override_get_db
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()


def register_and_auth(client: TestClient, username: str = "alice", password: str = "secret123") -> tuple[dict[str, str], dict]:
    """Helper to register a user and return (auth_headers, user_dict)."""
    resp = client.post(
        "/auth/register",
        json={
            "username": username,
            "password": password,
            "display_name": username.title(),
            "email": f"{username}@example.com",
        },
    )
    assert resp.status_code == 201, resp.text
    data = resp.json()
    return {"Authorization": f"Bearer {data['access_token']}"}, data["user"]
