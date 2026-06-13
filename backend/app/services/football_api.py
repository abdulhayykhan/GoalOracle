import httpx

TEAM_NAME_MAP = {
    "USA": "United States",
    "Korea Republic": "South Korea",
}

class FootballDataClient:
    def __init__(self, api_key: str, base_url: str = "https://api.football-data.org/v4"):
        self.api_key = api_key
        self.base_url = base_url

    async def get_wc2026_matches(self) -> list[dict]:
        url = f"{self.base_url}/competitions/WC/matches"
        headers = {"X-Auth-Token": self.api_key}
        async with httpx.AsyncClient(timeout=30) as client:
            response = await client.get(url, headers=headers)
            response.raise_for_status()
            return response.json()["matches"]

    def parse_match(self, raw: dict) -> dict | None:
        try:
            home_team_raw = raw["homeTeam"]["name"]
            away_team_raw = raw["awayTeam"]["name"]
        except (KeyError, TypeError):
            return None

        if not home_team_raw or not away_team_raw:
            return None

        home_team = TEAM_NAME_MAP.get(home_team_raw, home_team_raw)
        away_team = TEAM_NAME_MAP.get(away_team_raw, away_team_raw)

        score = raw.get("score") or {}
        full_time = score.get("fullTime") or {}
        home_goals = full_time.get("home")
        away_goals = full_time.get("away")

        # Map API stage names to DB stages
        stage_map = {
            "GROUP_STAGE": "group_stage",
            "LAST_32": "round_of_32",
            "LAST_16": "round_of_16",
            "QUARTER_FINALS": "quarter_final",
            "SEMI_FINALS": "semi_final",
            "THIRD_PLACE": "third_place_playoff",
            "FINAL": "final",
        }
        raw_stage = raw.get("stage")
        stage = stage_map.get(raw_stage, raw_stage)

        return {
            "api_match_id": str(raw["id"]),
            "home_team": home_team,
            "away_team": away_team,
            "home_goals": home_goals,
            "away_goals": away_goals,
            "stage": stage,
            "status": raw.get("status"),
            "match_date": raw.get("utcDate"),
        }
