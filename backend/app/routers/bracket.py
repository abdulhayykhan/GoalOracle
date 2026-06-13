from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.db import get_db
from app.models.models import Match

router = APIRouter()

@router.get("")
async def get_bracket(db: AsyncSession = Depends(get_db)):
    """Returns the current knockout bracket."""
    stmt = (
        select(Match)
        .options(selectinload(Match.home_team), selectinload(Match.away_team))
        .where(Match.stage != "group_stage")
        .order_by(Match.match_date.asc())
    )
    result = await db.execute(stmt)
    matches = result.scalars().all()
    
    return [
        {
            "id": m.id,
            "home_team_id": m.home_team_id,
            "home_team_name": m.home_team.name if m.home_team else None,
            "away_team_id": m.away_team_id,
            "away_team_name": m.away_team.name if m.away_team else None,
            "home_goals": m.home_goals,
            "away_goals": m.away_goals,
            "stage": m.stage,
            "match_date": m.match_date
        }
        for m in matches
    ]

from sqlalchemy import func
from app.models.models import Team

@router.get("/dashboard")
async def get_dashboard(db: AsyncSession = Depends(get_db)):
    # 1. Top team
    stmt_top_team = select(Team).order_by(Team.elo_rating.desc()).limit(1)
    top_team = (await db.execute(stmt_top_team)).scalars().first()

    # 2. Latest match
    stmt_latest_match = (
        select(Match)
        .options(selectinload(Match.home_team), selectinload(Match.away_team))
        .where(Match.processed == True)
        .order_by(Match.match_date.desc().nulls_last())
        .limit(1)
    )
    latest_match = (await db.execute(stmt_latest_match)).scalars().first()

    # 3. Total counts
    total_matches = (await db.execute(select(func.count()).select_from(Match).where(Match.processed == True))).scalar_one()
    total_teams = (await db.execute(select(func.count()).select_from(Team))).scalar_one()

    # 4. Top 5 by elo
    stmt_top_5 = select(Team).order_by(Team.elo_rating.desc()).limit(5)
    top_5_teams = (await db.execute(stmt_top_5)).scalars().all()

    # 5. Recent elo changes
    stmt_recent_matches = (
        select(Match)
        .options(selectinload(Match.home_team), selectinload(Match.away_team))
        .where(Match.processed == True)
        .order_by(Match.match_date.desc().nulls_last())
        .limit(5)
    )
    recent_matches = (await db.execute(stmt_recent_matches)).scalars().all()

    return {
        "top_team": {"name": top_team.name, "elo_rating": top_team.elo_rating} if top_team else None,
        "latest_match": {
            "home_team": latest_match.home_team.name if latest_match and latest_match.home_team else None,
            "away_team": latest_match.away_team.name if latest_match and latest_match.away_team else None,
            "home_goals": latest_match.home_goals if latest_match else None,
            "away_goals": latest_match.away_goals if latest_match else None,
            "match_date": latest_match.match_date if latest_match else None,
            "stage": latest_match.stage if latest_match else None,
        } if latest_match else None,
        "total_matches_processed": total_matches,
        "total_teams_tracked": total_teams,
        "wc_teams_count": 48,
        "top_5_by_elo": [
            {"rank": i + 1, "name": t.name, "elo_rating": t.elo_rating}
            for i, t in enumerate(top_5_teams)
        ],
        "recent_elo_changes": [
            {
                "home_team": m.home_team.name if m.home_team else None,
                "away_team": m.away_team.name if m.away_team else None,
                "home_elo_change": m.home_elo_after - m.home_elo_before if (m.home_elo_after is not None and m.home_elo_before is not None) else 0,
                "away_elo_change": m.away_elo_after - m.away_elo_before if (m.away_elo_after is not None and m.away_elo_before is not None) else 0
            }
            for m in recent_matches
        ]
    }
