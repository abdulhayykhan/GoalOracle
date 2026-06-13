from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select
from sqlalchemy.orm import selectinload

from app.models.db import get_db
from app.models.models import ThirdPlaceStanding

router = APIRouter()

@router.get("")
async def get_third_place_standings(db: AsyncSession = Depends(get_db)):
    """Returns the live standings of 3rd place teams across all groups."""
    stmt = (
        select(ThirdPlaceStanding)
        .options(selectinload(ThirdPlaceStanding.team))
    )
    result = await db.execute(stmt)
    standings = result.scalars().all()
    
    # Python-side sort to match exactly what we need
    # tiebreaker: points, GD, GF, Elo
    def sort_key(s: ThirdPlaceStanding):
        return (s.points, s.goal_difference, s.goals_for, s.team.elo_rating)
    
    standings = sorted(standings, key=sort_key, reverse=True)

    return [
        {
            "id": s.team.id,
            "name": s.team.name,
            "code": s.team.code,
            "group_name": s.team.group_name,
            "elo_rating": s.team.elo_rating,
            "is_eliminated": s.team.is_eliminated,
            "is_third_place_qualifier": s.team.is_third_place_qualifier,
            "points": s.points,
            "goal_difference": s.goal_difference,
            "goals_for": s.goals_for,
            "goals_against": s.goals_against,
            "qualifies": s.qualifies
        }
        for s in standings
    ]
