from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware

from app.routers import admin, teams, predictions, matches, bracket, third_place

app = FastAPI(title="GoalOracle API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

@app.get("/api/health")
async def health():
    return {"status": "ok"}

app.include_router(admin.router, prefix="/api")
app.include_router(teams.router, prefix="/api/teams")
app.include_router(predictions.router, prefix="/api/predictions")
app.include_router(matches.router, prefix="/api/matches")
app.include_router(bracket.router, prefix="/api/bracket")
app.include_router(third_place.router, prefix="/api/third-place")
