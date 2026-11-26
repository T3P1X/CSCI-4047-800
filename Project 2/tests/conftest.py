import pytest
from fastapi.testclient import TestClient
from sqlalchemy import create_engine
from sqlalchemy.orm import sessionmaker
from sqlalchemy.pool import StaticPool

from app.database import Base, get_db
from app.main import app
from app.models import Game
from app.scripts.populate_db import games_data

test_engine = create_engine(
    "sqlite:///:memory:",
    connect_args={"check_same_thread": False},
    poolclass=StaticPool,
)
TestingSessionLocal = sessionmaker(autocommit=False, autoflush=False, bind=test_engine)


def get_test_db():
    with TestingSessionLocal() as db:
        yield db


@pytest.fixture(scope="session")
def client():
    app.dependency_overrides[get_db] = get_test_db
    try:
        # No context manager: skip the production lifespan, which seeds games.db.
        with_client = TestClient(app)
        try:
            yield with_client
        finally:
            with_client.close()
    finally:
        app.dependency_overrides.clear()


@pytest.fixture(autouse=True)
def reset_db():
    Base.metadata.drop_all(bind=test_engine)
    Base.metadata.create_all(bind=test_engine)
    yield


@pytest.fixture
def seeded_db():
    with TestingSessionLocal() as db:
        db.add_all(Game(**game) for game in games_data)
        db.commit()
    return games_data


@pytest.fixture
def sample_game():
    return dict(title="Demo Game", setting="Test City", year=2020,
                developer="Demo Studio", platforms="PC", description="Sample entry.")


@pytest.fixture
def updated_game():
    return dict(title="Revised Game", setting="Test Coast", year=2021,
                developer="Demo Studio Two", platforms="Console", description="Revised entry.")


@pytest.fixture
def created_game(client, sample_game):
    response = client.post("/games/", json=sample_game)
    assert response.status_code == 201
    return response.json()
