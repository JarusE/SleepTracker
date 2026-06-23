"""
Pytest configuration and fixtures for Sleep Tracker tests.
"""
import pytest
from sqlalchemy.pool import StaticPool
from sqlmodel import Session, SQLModel, create_engine
from fastapi.testclient import TestClient
from app.main import app
from app.db import get_session
from app.domain.models import SleepGoal, SleepReminder, SleepSession, User
from app.core.auth import hash_password
from datetime import datetime, date, time

# Test database URL (use in-memory SQLite for tests)
TEST_DATABASE_URL = "sqlite:///:memory:"

@pytest.fixture(scope="function")
def test_engine():
    engine = create_engine(
        TEST_DATABASE_URL,
        echo=False,
        connect_args={"check_same_thread": False},
        poolclass=StaticPool,
    )
    SQLModel.metadata.create_all(engine)
    yield engine
    SQLModel.metadata.drop_all(engine)

@pytest.fixture(scope="function")
def test_session(test_engine):
    with Session(test_engine) as session:
        yield session

@pytest.fixture(scope="function")
def client(test_session):
    def override_get_session():
        yield test_session
    
    app.dependency_overrides[get_session] = override_get_session
    with TestClient(app) as test_client:
        yield test_client
    app.dependency_overrides.clear()

@pytest.fixture
def test_user(test_session):
    user = User(
        email="test@example.com",
        hashed_password=hash_password("testpassword123"),
        is_verified=True,
        is_admin=False,
        language="uk"
    )
    test_session.add(user)
    test_session.commit()
    test_session.refresh(user)
    return user

@pytest.fixture
def test_admin_user(test_session):
    """Create a test admin user."""
    admin = User(
        email="admin@example.com",
        hashed_password=hash_password("adminpassword123"),
        is_verified=True,
        is_admin=True,
        language="uk"
    )
    test_session.add(admin)
    test_session.commit()
    test_session.refresh(admin)
    return admin

@pytest.fixture
def test_sleep_session(test_session, test_user):
    """Create a test sleep session."""
    session = SleepSession(
        user_id=test_user.id,
        start=datetime(2025, 1, 1, 22, 0),
        end=datetime(2025, 1, 2, 7, 0),
        quality=4,
        duration_minutes=540,
        notes="Good sleep"
    )
    test_session.add(session)
    test_session.commit()
    test_session.refresh(session)
    return session

@pytest.fixture
def auth_headers(client, test_user):
    """Get authentication headers for test user."""
    from app.core.auth import create_access_token
    token = create_access_token({"sub": test_user.email})
    return {"Authorization": f"Bearer {token}"}

@pytest.fixture
def admin_headers(client, test_admin_user):
    """Get authentication headers for admin user."""
    from app.core.auth import create_access_token
    token = create_access_token({"sub": test_admin_user.email})
    return {"Authorization": f"Bearer {token}"}
