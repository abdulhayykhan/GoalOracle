import pytest
import pytest_asyncio
from sqlalchemy.ext.asyncio import create_async_engine, async_sessionmaker, AsyncSession
from sqlalchemy import select
from unittest.mock import patch

from app.models.db import Base
from app.models.models import Team, Match, PredictionSnapshot, ApiPollLog
from app.services.football_api import FootballDataClient
from app.services.pipeline import run_pipeline

DATABASE_URL = "sqlite+aiosqlite:///:memory:"

@pytest_asyncio.fixture
async def test_db():
    engine = create_async_engine(DATABASE_URL, connect_args={"check_same_thread": False})
    async with engine.begin() as conn:
        await conn.run_sync(Base.metadata.create_all)

    AsyncSessionLocal = async_sessionmaker(
        bind=engine,
        class_=AsyncSession,
        expire_on_commit=False,
    )

    async with AsyncSessionLocal() as session:
        # Seed 48 teams
        for i in range(48):
            name = f"Team_{i}"
            group_letter = "ABCDEFGHIJKL"[i % 12]
            team = Team(
                name=name,
                code=f"T{i:02d}",
                group_name=group_letter,
                elo_rating=1500.0
            )
            session.add(team)
        await session.commit()

        yield session

    await engine.dispose()

class MockFootballDataClient(FootballDataClient):
    async def get_wc2026_matches(self) -> list[dict]:
        return [
            {
                "id": 101,
                "homeTeam": {"name": "Team_0"},
                "awayTeam": {"name": "Team_1"},
                "score": {
                    "fullTime": {"home": 2, "away": 1}
                },
                "stage": "GROUP_STAGE",
                "status": "FINISHED",
                "utcDate": "2026-06-11T20:00:00Z"
            },
            {
                "id": 102,
                "homeTeam": {"name": "Team_2"},
                "awayTeam": {"name": "Team_3"},
                "score": {
                    "fullTime": {"home": 0, "away": 3}
                },
                "stage": "GROUP_STAGE",
                "status": "FINISHED",
                "utcDate": "2026-06-12T20:00:00Z"
            },
            {
                "id": 103,
                "homeTeam": {"name": "Team_4"},
                "awayTeam": {"name": "Team_5"},
                "score": {
                    "fullTime": {"home": None, "away": None}
                },
                "stage": "GROUP_STAGE",
                "status": "SCHEDULED",
                "utcDate": "2026-06-13T20:00:00Z"
            }
        ]

@pytest.mark.asyncio
async def test_run_pipeline_success(test_db):
    with patch("app.services.pipeline.FootballDataClient", MockFootballDataClient):
        result = await run_pipeline(test_db)

        assert result["new_matches"] == 2
        assert result["snapshot_written"] is True

        # Verify matches table
        matches_res = await test_db.execute(select(Match).order_by(Match.id))
        matches = matches_res.scalars().all()
        assert len(matches) == 2

        m1 = matches[0]
        assert m1.api_match_id == "101"
        assert m1.home_goals == 2
        assert m1.away_goals == 1
        assert m1.stage == "group_stage"
        assert m1.processed is True

        m2 = matches[1]
        assert m2.api_match_id == "102"
        assert m2.home_goals == 0
        assert m2.away_goals == 3
        assert m2.stage == "group_stage"
        assert m2.processed is True

        # Verify Elo updates
        teams_res = await test_db.execute(select(Team).order_by(Team.id))
        teams = teams_res.scalars().all()
        teams_dict = {t.name: t.elo_rating for t in teams}

        # Team_0 should increase Elo (home win against Team_1)
        assert teams_dict["Team_0"] > 1500.0
        assert teams_dict["Team_1"] < 1500.0

        # Team_2 should decrease Elo (home loss against Team_3)
        assert teams_dict["Team_2"] < 1500.0
        assert teams_dict["Team_3"] > 1500.0

        # Team_4 & Team_5 should be unchanged (scheduled match)
        assert teams_dict["Team_4"] == 1500.0
        assert teams_dict["Team_5"] == 1500.0

        # Verify PredictionSnapshot is written
        snaps_res = await test_db.execute(select(PredictionSnapshot))
        snaps = snaps_res.scalars().all()
        assert len(snaps) == 48  # One for each of the 48 teams

        # Verify ApiPollLog records new_matches=2
        logs_res = await test_db.execute(select(ApiPollLog))
        logs = logs_res.scalars().all()
        assert len(logs) == 1
        assert logs[0].status_code == 200
        assert logs[0].new_matches_found == 2
        assert logs[0].error_message is None
