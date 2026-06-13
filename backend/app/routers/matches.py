from typing import Optional
from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func
from sqlalchemy.orm import joinedload

from app.models.db import get_db
from app.models.models import Match

router = APIRouter()

@router.get("")
async def get_matches(
    stage: Optional[str] = None,
    limit: int = 50,
    offset: int = 0,
    db: AsyncSession = Depends(get_db)
):
    """Returns all matches."""
    count_stmt = select(func.count()).select_from(Match)
    stmt = select(Match).options(
        joinedload(Match.home_team),
        joinedload(Match.away_team)
    ).order_by(Match.match_date.desc(), Match.id.desc())
    
    if stage:
        count_stmt = count_stmt.where(Match.stage == stage)
        stmt = stmt.where(Match.stage == stage)
        
    count_result = await db.execute(count_stmt)
    total_count = count_result.scalar_one()

    stmt = stmt.limit(limit).offset(offset)
    result = await db.execute(stmt)
    matches = result.scalars().all()
    
    return {
        "matches": [
            {
                "id": m.id,
                "home_team_id": m.home_team_id,
                "away_team_id": m.away_team_id,
                "home_team_name": m.home_team.name if m.home_team else None,
                "home_team_code": m.home_team.code if m.home_team else None,
                "away_team_name": m.away_team.name if m.away_team else None,
                "away_team_code": m.away_team.code if m.away_team else None,
                "home_goals": m.home_goals,
                "away_goals": m.away_goals,
                "stage": m.stage,
                "match_date": m.match_date,
                "home_elo_before": m.home_elo_before,
                "away_elo_before": m.away_elo_before,
                "home_elo_after": m.home_elo_after,
                "away_elo_after": m.away_elo_after
            }
            for m in matches
        ],
        "total": total_count,
        "limit": limit,
        "offset": offset
    }
