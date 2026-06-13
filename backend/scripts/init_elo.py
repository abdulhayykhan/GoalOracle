"""
init_elo.py — Seed the database with historical Elo ratings.

Reads dataset/results.csv (Kaggle international football results, 1872–2024),
processes every match chronologically, computes Elo ratings for all teams,
and writes everything to the SQLite (or PostgreSQL) database.

Usage (from the backend/ directory):
    .venv\\Scripts\\python scripts/init_elo.py

The script resolves paths relative to the project root
(one level above this script's parent directory).

Performance notes:
  - Rows are committed in batches of 1000 to avoid per-row overhead
  - All team lookups are done from an in-memory dict; no per-row DB reads
  - Progress is printed every 5000 rows
"""

from __future__ import annotations

import asyncio
import csv
import os
import sys
from datetime import datetime, timezone
from pathlib import Path

# ---------------------------------------------------------------------------
# Make sure `app` package is importable when run from backend/ or project root
# ---------------------------------------------------------------------------

# This file lives at: <project_root>/backend/scripts/init_elo.py
SCRIPT_DIR = Path(__file__).resolve().parent          # backend/scripts/
BACKEND_DIR = SCRIPT_DIR.parent                       # backend/
PROJECT_ROOT = BACKEND_DIR.parent                     # GoalOracle/

# Add backend/ to sys.path so `from app...` imports work
if str(BACKEND_DIR) not in sys.path:
    sys.path.insert(0, str(BACKEND_DIR))

# ---------------------------------------------------------------------------
# Now safe to import app modules (they need sys.path to include backend/)
# ---------------------------------------------------------------------------

from sqlalchemy import select
from sqlalchemy.ext.asyncio import AsyncSession

from app.engine.elo import update_match_elos
from app.models.db import AsyncSessionLocal, engine
from app.models.models import Match, Team

# ---------------------------------------------------------------------------
# Constants
# ---------------------------------------------------------------------------

RESULTS_CSV = PROJECT_ROOT / "dataset" / "results.csv"
COMMIT_BATCH_SIZE = 1000
PROGRESS_INTERVAL = 5000
DEFAULT_ELO = 1500.0


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------


def _team_code(name: str) -> str:
    """Derive a 3-char uppercase code from the team name."""
    # Strip accents/spaces: take first 3 alpha chars
    clean = "".join(c for c in name.upper() if c.isalpha())
    return clean[:3] if len(clean) >= 3 else clean.ljust(3, "X")


def _parse_date(date_str: str) -> datetime:
    """Parse YYYY-MM-DD into a timezone-aware UTC datetime."""
    d = datetime.strptime(date_str, "%Y-%m-%d")
    return d.replace(tzinfo=timezone.utc)


# ---------------------------------------------------------------------------
# Main seeding logic (async so we can use the async SQLAlchemy session)
# ---------------------------------------------------------------------------


async def seed() -> None:
    print(f"Reading {RESULTS_CSV} ...")
    if not RESULTS_CSV.exists():
        sys.exit(f"ERROR: {RESULTS_CSV} not found. Run from the project root.")

    # ------------------------------------------------------------------
    # Load all CSV rows and sort chronologically
    # ------------------------------------------------------------------
    with open(RESULTS_CSV, newline="", encoding="utf-8") as fh:
        reader = csv.DictReader(fh)
        rows = list(reader)

    rows.sort(key=lambda r: r["date"])
    print(f"Loaded {len(rows):,} rows from CSV. Processing ...")

    # ------------------------------------------------------------------
    # In-memory state — keyed by lowercase team name
    # ------------------------------------------------------------------
    # elo_map: name → current float rating
    # team_id_map: name → DB primary key (filled after first upsert)
    elo_map: dict[str, float] = {}
    team_id_map: dict[str, int] = {}

    teams_created = 0
    matches_inserted = 0

    # Pending DB objects for the current batch
    pending_matches: list[Match] = []

    async with AsyncSessionLocal() as session:

        async def _flush_batch(sess: AsyncSession) -> None:
            """Add pending matches to the session and commit."""
            nonlocal matches_inserted
            if pending_matches:
                sess.add_all(pending_matches)
                pending_matches.clear()
            await sess.commit()

        async def _get_or_create_team(sess: AsyncSession, name: str) -> int:
            """
            Return the team's DB id, creating it if it doesn't exist yet.
            Elo rating in the DB is kept in sync with elo_map after each match.
            """
            nonlocal teams_created
            if name in team_id_map:
                return team_id_map[name]

            # Not seen yet — try DB first (re-entrant runs)
            result = await sess.execute(select(Team).where(Team.name == name))
            team = result.scalar_one_or_none()

            if team is None:
                team = Team(
                    name=name,
                    code=_team_code(name),
                    elo_rating=DEFAULT_ELO,
                )
                sess.add(team)
                await sess.flush()  # get the auto-incremented id
                teams_created += 1

            elo_map.setdefault(name, team.elo_rating)
            team_id_map[name] = team.id  # type: ignore[assignment]
            return team.id  # type: ignore[return-value]

        # ------------------------------------------------------------------
        # Main loop
        # ------------------------------------------------------------------
        for i, row in enumerate(rows):
            home_name = row["home_team"].strip()
            away_name = row["away_team"].strip()

            try:
                home_score = int(row["home_score"])
                away_score = int(row["away_score"])
            except (ValueError, KeyError):
                # Skip rows with missing/invalid scores
                continue

            match_date = _parse_date(row["date"])
            tournament = row.get("tournament", "Friendly").strip() or "Friendly"

            # Upsert teams — ensures they exist and have IDs
            home_id = await _get_or_create_team(session, home_name)
            away_id = await _get_or_create_team(session, away_name)

            # Capture Elo before the match
            home_elo_before = elo_map.get(home_name, DEFAULT_ELO)
            away_elo_before = elo_map.get(away_name, DEFAULT_ELO)

            # Compute new ratings — stage="group_stage" for historical data
            # (we don't have stage metadata in the Kaggle dataset)
            new_home, new_away = update_match_elos(
                home_elo_before,
                away_elo_before,
                home_score,
                away_score,
                match_type=tournament,
                stage="group_stage",
            )

            # Update in-memory Elo map
            elo_map[home_name] = new_home
            elo_map[away_name] = new_away

            # Queue DB match record
            pending_matches.append(
                Match(
                    home_team_id=home_id,
                    away_team_id=away_id,
                    home_goals=home_score,
                    away_goals=away_score,
                    stage="group_stage",
                    match_date=match_date,
                    home_elo_before=home_elo_before,
                    away_elo_before=away_elo_before,
                    home_elo_after=new_home,
                    away_elo_after=new_away,
                    processed=True,
                )
            )
            matches_inserted += 1

            # Commit every COMMIT_BATCH_SIZE matches
            if matches_inserted % COMMIT_BATCH_SIZE == 0:
                await _flush_batch(session)

            # Progress log every PROGRESS_INTERVAL matches
            if matches_inserted % PROGRESS_INTERVAL == 0:
                print(f"  Processed {matches_inserted:,} matches ...")

        # Final batch commit
        await _flush_batch(session)

        # ------------------------------------------------------------------
        # Sync final Elo ratings back to the teams table
        # ------------------------------------------------------------------
        print("Syncing final Elo ratings to teams table ...")
        for name, final_elo in elo_map.items():
            tid = team_id_map.get(name)
            if tid is None:
                continue
            result = await session.execute(select(Team).where(Team.id == tid))
            team = result.scalar_one_or_none()
            if team is not None:
                team.elo_rating = final_elo
        await session.commit()

    print(f"\nSeeding complete. Teams: {len(team_id_map)}, Matches: {matches_inserted}")


# ---------------------------------------------------------------------------
# Entry point
# ---------------------------------------------------------------------------

if __name__ == "__main__":
    asyncio.run(seed())
