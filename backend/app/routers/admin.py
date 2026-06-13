from fastapi import APIRouter, Depends, HTTPException, Request
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.models.db import get_db
from app.services.pipeline import run_pipeline

router = APIRouter()

@router.post("/admin/trigger-update")
async def trigger_update(request: Request, db: AsyncSession = Depends(get_db)):
    auth = request.headers.get("Authorization", "")
    if auth != f"Bearer {settings.ADMIN_SECRET}":
        raise HTTPException(status_code=401, detail="Unauthorized")

    result = await run_pipeline(db)
    return {"status": "ok", "result": result}
