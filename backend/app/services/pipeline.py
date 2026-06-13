import httpx
from datetime import datetime, timezone
from sqlalchemy import select, delete
from sqlalchemy.ext.asyncio import AsyncSession

from app.core.config import settings
from app.engine.elo import update_match_elos
from app.engine.monte_carlo import run_simulations
from app.models.models import Team, Match, ThirdPlaceStanding, PredictionSnapshot, ApiPollLog
from app.services.football_api import FootballDataClient

def parse_utc_date(date_str: str | None) -> datetime | None:
    if not date_str:
        return None
    try:
        if date_str.endswith("Z"):
            date_str = date_str[:-1] + "+00:00"
        return datetime.fromisoformat(date_str)
    except ValueError:
        return None

def _team_code(name: str) -> str:
    clean = "".join(c for c in name.upper() if c.isalpha())
    return clean[:3] if len(clean) >= 3 else clean.ljust(3, "X")

async def get_or_create_team(db: AsyncSession, name: str) -> Team:
    stmt = select(Team).where(Team.name == name)
    res = await db.execute(stmt)
    team = res.scalar_one_or_none()
    if not team:
        team = Team(
            name=name,
            code=_team_code(name),
            elo_rating=1500.0,
        )
        db.add(team)
        await db.flush()
    return team

async def update_third_place_standings(db: AsyncSession):
    # 1. Fetch all teams
    result = await db.execute(select(Team))
    all_teams = result.scalars().all()

    # Group teams by group_name
    teams_by_group = {}
    for t in all_teams:
        if t.group_name:
            teams_by_group.setdefault(t.group_name, []).append(t)

    if not teams_by_group:
        return

    # 2. Fetch all group stage matches that are finished
    result_matches = await db.execute(
        select(Match).where(
            Match.stage == "group_stage",
            Match.home_goals.isnot(None),
            Match.away_goals.isnot(None)
        )
    )
    all_group_matches = result_matches.scalars().all()

    third_place_candidates = []

    for group_name, group_teams in teams_by_group.items():
        group_team_ids = {t.id for t in group_teams}
        group_matches = [
            m for m in all_group_matches
            if m.home_team_id in group_team_ids and m.away_team_id in group_team_ids
        ]

        stats = {
            t.id: {
                "team_id": t.id,
                "points": 0,
                "gf": 0,
                "ga": 0,
                "elo": t.elo_rating,
                "team_obj": t
            }
            for t in group_teams
        }

        for m in group_matches:
            hid = m.home_team_id
            aid = m.away_team_id
            hg = m.home_goals
            ag = m.away_goals

            if hid in stats and aid in stats:
                stats[hid]["gf"] += hg
                stats[hid]["ga"] += ag
                stats[aid]["gf"] += ag
                stats[aid]["ga"] += hg

                if hg > ag:
                    stats[hid]["points"] += 3
                elif ag > hg:
                    stats[aid]["points"] += 3
                else:
                    stats[hid]["points"] += 1
                    stats[aid]["points"] += 1

        for s in stats.values():
            s["gd"] = s["gf"] - s["ga"]

        sorted_group = sorted(
            stats.values(),
            key=lambda s: (s["points"], s["gd"], s["gf"], s["elo"]),
            reverse=True
        )

        if len(sorted_group) >= 3:
            third_place_candidates.append(sorted_group[2])
        elif len(sorted_group) > 0:
            third_place_candidates.append(sorted_group[-1])

    # Delete existing third place standings
    await db.execute(delete(ThirdPlaceStanding))

    # Reset qualifies on teams
    for t in all_teams:
        t.is_third_place_qualifier = False

    if not third_place_candidates:
        return

    # Sort candidates globally by points -> GD -> GF -> Elo
    third_place_candidates.sort(
        key=lambda s: (s["points"], s["gd"], s["gf"], s["elo"]),
        reverse=True
    )

    for idx, cand in enumerate(third_place_candidates):
        qualifies = (idx < 8)
        standing = ThirdPlaceStanding(
            team_id=cand["team_id"],
            points=cand["points"],
            goals_for=cand["gf"],
            goals_against=cand["ga"],
            qualifies=qualifies
        )
        db.add(standing)
        cand["team_obj"].is_third_place_qualifier = qualifies

async def run_pipeline(db: AsyncSession) -> dict:
    client = FootballDataClient(api_key=settings.FOOTBALL_DATA_API_KEY)
    new_matches_processed = 0
    snapshot_written = False
    status_code = 200
    error_message = None

    try:
        raw_matches = await client.get_wc2026_matches()
    except httpx.HTTPStatusError as e:
        status_code = e.response.status_code
        error_message = str(e)
        log = ApiPollLog(status_code=status_code, new_matches_found=0, error_message=error_message)
        db.add(log)
        await db.commit()
        raise e
    except Exception as e:
        status_code = 500
        error_message = str(e)
        log = ApiPollLog(status_code=status_code, new_matches_found=0, error_message=error_message)
        db.add(log)
        await db.commit()
        raise e

    for raw in raw_matches:
        parsed = client.parse_match(raw)
        if not parsed:
            continue

        if parsed["status"] == "FINISHED":
            # Check if api_match_id already exists in db
            stmt = select(Match).where(Match.api_match_id == parsed["api_match_id"])
            res = await db.execute(stmt)
            existing = res.scalar_one_or_none()
            if existing:
                continue

            # Upsert teams
            home_team_obj = await get_or_create_team(db, parsed["home_team"])
            away_team_obj = await get_or_create_team(db, parsed["away_team"])

            # Capture current Elo
            home_elo_before = home_team_obj.elo_rating
            away_elo_before = away_team_obj.elo_rating

            # Update match Elo
            new_home_elo, new_away_elo = update_match_elos(
                home_elo_before,
                away_elo_before,
                parsed["home_goals"],
                parsed["away_goals"],
                match_type="FIFA World Cup",
                stage=parsed["stage"]
            )

            # Insert match
            match_record = Match(
                home_team_id=home_team_obj.id,
                away_team_id=away_team_obj.id,
                home_goals=parsed["home_goals"],
                away_goals=parsed["away_goals"],
                stage=parsed["stage"],
                match_date=parse_utc_date(parsed["match_date"]),
                home_elo_before=home_elo_before,
                away_elo_before=away_elo_before,
                home_elo_after=new_home_elo,
                away_elo_after=new_away_elo,
                processed=True,
                api_match_id=parsed["api_match_id"]
            )
            db.add(match_record)
            await db.flush()

            # Update teams Elo
            home_team_obj.elo_rating = new_home_elo
            away_team_obj.elo_rating = new_away_elo

            # Update third place standings if stage is group_stage
            if parsed["stage"] == "group_stage":
                await update_third_place_standings(db)

            new_matches_processed += 1

    if new_matches_processed > 0:
        # Fetch 48 WC2026 teams
        stmt = select(Team).where(Team.group_name.isnot(None))
        res = await db.execute(stmt)
        wc_teams = res.scalars().all()
        if not wc_teams:
            stmt = select(Team)
            res = await db.execute(stmt)
            wc_teams = res.scalars().all()

        teams_dict = {t.name: t.elo_rating for t in wc_teams}
        sim_results = run_simulations(teams_dict, n=1000)

        for t in wc_teams:
            probs = sim_results.get(t.name)
            if probs:
                snapshot = PredictionSnapshot(
                    team_id=t.id,
                    win_probability=probs["win_prob"],
                    final_probability=probs["final_prob"],
                    sf_probability=probs["sf_prob"],
                    qf_probability=probs["qf_prob"],
                    r16_probability=probs["r16_prob"],
                    r32_probability=probs["r32_prob"]
                )
                db.add(snapshot)
        snapshot_written = True

    # Log poll
    log = ApiPollLog(
        status_code=status_code,
        new_matches_found=new_matches_processed,
        error_message=None
    )
    db.add(log)
    await db.commit()

    return {"new_matches": new_matches_processed, "snapshot_written": snapshot_written}
