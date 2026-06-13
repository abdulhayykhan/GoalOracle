from fastapi import APIRouter, Depends, HTTPException
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select

from app.models.db import get_db
from app.models.models import Team, PredictionSnapshot

router = APIRouter()

import json
import os
from typing import Optional

@router.get("")
async def get_teams(wc_only: bool = False, db: AsyncSession = Depends(get_db)):
    """Returns all teams from DB ordered by elo_rating descending"""
    stmt = select(Team).order_by(Team.elo_rating.desc())
    
    if wc_only:
        # Load the wc2026 teams JSON
        file_path = os.path.join(os.path.dirname(__file__), "..", "..", "data", "wc2026_teams.json")
        with open(file_path, "r", encoding="utf-8") as f:
            wc_teams = json.load(f)
        stmt = stmt.where(Team.name.in_(wc_teams))

    result = await db.execute(stmt)
    teams = result.scalars().all()
    
    return [
        {
            "id": t.id,
            "name": t.name,
            "code": t.code,
            "group_name": t.group_name,
            "elo_rating": t.elo_rating,
            "is_eliminated": t.is_eliminated,
            "is_third_place_qualifier": t.is_third_place_qualifier
        }
        for t in teams
    ]

@router.get("/{team_id}")
async def get_team(team_id: int, db: AsyncSession = Depends(get_db)):
    """Returns single team + latest prediction snapshot"""
    stmt = select(Team).where(Team.id == team_id)
    result = await db.execute(stmt)
    team = result.scalars().first()
    
    if not team:
        raise HTTPException(status_code=404, detail="Team not found")
        
    stmt_pred = (
        select(PredictionSnapshot)
        .where(PredictionSnapshot.team_id == team_id)
        .order_by(PredictionSnapshot.snapshot_at.desc())
        .limit(1)
    )
    result_pred = await db.execute(stmt_pred)
    latest_pred = result_pred.scalars().first()
    
    return {
        "id": team.id,
        "name": team.name,
        "code": team.code,
        "group_name": team.group_name,
        "elo_rating": team.elo_rating,
        "is_eliminated": team.is_eliminated,
        "win_probability": latest_pred.win_probability if latest_pred else None,
        "final_probability": latest_pred.final_probability if latest_pred else None,
        "sf_probability": latest_pred.sf_probability if latest_pred else None,
        "qf_probability": latest_pred.qf_probability if latest_pred else None,
        "r16_probability": latest_pred.r16_probability if latest_pred else None,
        "r32_probability": latest_pred.r32_probability if latest_pred else None,
    }
