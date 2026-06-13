from fastapi import APIRouter, Depends
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, func

from app.models.db import get_db
from app.models.models import Team, PredictionSnapshot

router = APIRouter()

@router.get("/current")
async def get_current_predictions(db: AsyncSession = Depends(get_db)):
    """Returns the latest global tournament win probabilities for all teams."""
    subq = select(func.max(PredictionSnapshot.id).label("max_id")).group_by(PredictionSnapshot.team_id).subquery()
    
    stmt = (
        select(PredictionSnapshot, Team)
        .join(Team, PredictionSnapshot.team_id == Team.id)
        .join(subq, PredictionSnapshot.id == subq.c.max_id)
        .order_by(
            PredictionSnapshot.win_probability.desc(), 
            PredictionSnapshot.final_probability.desc()
        )
    )
    result = await db.execute(stmt)
    rows = result.all()
    
    return [
        {
            "team_id": team.id,
            "team_name": team.name,
            "team_code": team.code,
            "win_probability": pred.win_probability,
            "final_probability": pred.final_probability,
            "sf_probability": pred.sf_probability,
            "qf_probability": pred.qf_probability,
            "r16_probability": pred.r16_probability,
            "r32_probability": pred.r32_probability,
        }
        for pred, team in rows
    ]

@router.get("/history/{team_id}")
async def get_prediction_history(team_id: int, db: AsyncSession = Depends(get_db)):
    """Returns the historical progression of a team's win probability over time."""
    stmt = (
        select(PredictionSnapshot)
        .where(PredictionSnapshot.team_id == team_id)
        .order_by(PredictionSnapshot.snapshot_at.asc())
    )
    result = await db.execute(stmt)
    snapshots = result.scalars().all()
    
    return [
        {
            "timestamp": snap.snapshot_at,
            "win_probability": snap.win_probability
        }
        for snap in snapshots
    ]
