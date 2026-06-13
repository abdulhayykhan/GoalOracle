import asyncio
from fastapi.testclient import TestClient
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from app.main import app
from app.models.db import get_db, Base
from app.models.models import Team, PredictionSnapshot

DATABASE_URL = "sqlite+aiosqlite:///:memory:"

engine = create_async_engine(DATABASE_URL, connect_args={"check_same_thread": False})
AsyncSessionLocal = async_sessionmaker(
    bind=engine,
    class_=AsyncSession,
    expire_on_commit=False,
)

async def init_db():
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)
        
    async with AsyncSessionLocal() as session:
        team = Team(name="Team_0", code="T00", group_name="A", elo_rating=1500.0)
        session.add(team)
        await session.commit()
        await session.refresh(team)
        
        snap = PredictionSnapshot(
            team_id=team.id,
            win_probability=0.5,
            final_probability=0.6,
            sf_probability=0.7,
            qf_probability=0.8,
            r16_probability=0.9,
            r32_probability=1.0
        )
        session.add(snap)
        await session.commit()

asyncio.run(init_db())

async def override_get_db():
    async with AsyncSessionLocal() as session:
        yield session

app.dependency_overrides[get_db] = override_get_db

client = TestClient(app)

def test_health():
    response = client.get("/api/health")
    assert response.status_code == 200
    assert response.json() == {"status": "ok"}

def test_get_teams():
    response = client.get("/api/teams")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["name"] == "Team_0"

def test_get_team_by_id():
    response = client.get("/api/teams/1")
    assert response.status_code == 200
    data = response.json()
    assert data["name"] == "Team_0"
    assert data["win_probability"] == 0.5

def test_get_current_predictions():
    response = client.get("/api/predictions/current")
    assert response.status_code == 200
    data = response.json()
    assert len(data) == 1
    assert data[0]["team_name"] == "Team_0"
    assert data[0]["win_probability"] == 0.5
