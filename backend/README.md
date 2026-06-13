# 🔧 GoalOracle Backend

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![SQLAlchemy](https://img.shields.io/badge/SQLAlchemy-2.0%2B-red?style=for-the-badge)
![pytest](https://img.shields.io/badge/pytest-tested-0A9EDC?style=for-the-badge&logo=pytest&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

The GoalOracle backend is an **async Python FastAPI service** that powers every prediction, probability, and data feed on the GoalOracle platform. It combines an Elo rating engine, a 48-team Monte Carlo simulator, and a live football API polling pipeline into a single deployable container — running on Google Cloud Run with Supabase PostgreSQL and a Cloud Scheduler job that fires every 10 minutes.

---

## 🏗️ Backend Architecture

```
backend/
│
├── app/main.py                  FastAPI app init + CORS + router includes
│
├── app/engine/                  ← Prediction core (pure Python, no DB deps)
│   ├── elo.py                   Elo rating calculation (5 functions)
│   └── monte_carlo.py           48-team Monte Carlo simulator (6 functions)
│
├── app/services/                ← External integrations + pipeline orchestration
│   ├── football_api.py          FootballDataClient — async HTTP, parse_match()
│   └── pipeline.py              run_pipeline() — the full update sequence
│
├── app/routers/                 ← HTTP layer — 9 endpoints across 6 files
│   ├── admin.py                 POST /api/admin/trigger-update
│   ├── teams.py                 GET /api/teams, /api/teams/{id}
│   ├── predictions.py           GET /api/predictions/current + /history/{id}
│   ├── matches.py               GET /api/matches
│   ├── bracket.py               GET /api/bracket, /api/bracket/dashboard
│   └── third_place.py           GET /api/third-place
│
├── app/models/                  ← Database layer
│   ├── db.py                    Async SQLAlchemy engine + session factory
│   └── models.py                5 ORM models (Team, Match, etc.)
│
├── app/core/
│   └── config.py                Pydantic-settings: loads all env vars from .env
│
├── scripts/
│   ├── init_elo.py              One-time: seed 49,296 historical matches → DB
│   └── train_ml.py              One-time: train logistic regression → upload GCS
│
├── alembic/                     Database migrations
│   └── versions/9d2638db3740_initial_schema.py
│
├── tests/                       pytest test suite
├── data/wc2026_teams.json       48 WC 2026 team names (JSON array)
├── .env.example                 Environment variable template
├── requirements.txt             All Python dependencies
└── Dockerfile                   Cloud Run container definition

Internal call flow:
Cloud Scheduler → router/admin.py → services/pipeline.py
                                         ├─ services/football_api.py
                                         ├─ engine/elo.py
                                         └─ engine/monte_carlo.py
```

---

## 📂 Directory Structure — Every File Explained

| File | Purpose |
|------|---------|
| `app/main.py` | Creates the `FastAPI` app, adds `CORSMiddleware` (allow all origins), registers all 6 routers with `/api` prefix |
| `app/core/config.py` | `Settings` class using `pydantic-settings`. Reads from `.env` file automatically. Validates all 8 environment variables at startup |
| `app/models/db.py` | Creates async SQLAlchemy engine from `DATABASE_URL`. Exposes `AsyncSessionLocal`, `get_db()` dependency, and `Base` declarative base |
| `app/models/models.py` | Defines all 5 ORM models. Uses SQLAlchemy 2.0 `Mapped[]` type annotations throughout |
| `app/engine/elo.py` | Pure functions, zero DB dependency. The complete Elo calculation: K-factors, goal multiplier, expected score, new rating, full match update |
| `app/engine/monte_carlo.py` | Pure functions, zero DB dependency. Poisson group stage simulation, Elo knockout simulation, tiebreaker chain, 3rd-place selection, full 48-team bracket run |
| `app/services/football_api.py` | `FootballDataClient` class. Async `httpx` GET to `api.football-data.org/v4/competitions/WC/matches`. `parse_match()` normalizes API response to internal format |
| `app/services/pipeline.py` | `run_pipeline()` orchestrates the complete update: fetch API → deduplicate → update Elo → update 3rd-place standings → run Monte Carlo → write prediction snapshots → log poll |
| `app/routers/admin.py` | Single `POST /api/admin/trigger-update` route. Checks `Authorization: Bearer {ADMIN_SECRET}` header before calling `run_pipeline()` |
| `app/routers/teams.py` | `GET /api/teams` (with optional `?wc_only=true`) and `GET /api/teams/{id}` with latest prediction snapshot |
| `app/routers/predictions.py` | `GET /api/predictions/current` (latest snapshot per team) and `GET /api/predictions/history/{team_id}` (time-series) |
| `app/routers/matches.py` | `GET /api/matches` with pagination (`limit`, `offset`) and Elo delta data |
| `app/routers/bracket.py` | `GET /api/bracket` (team list with Elos) and `GET /api/bracket/dashboard` (top contender + stat summary) |
| `app/routers/third_place.py` | `GET /api/third-place` — returns all `ThirdPlaceStanding` rows ranked by points/GD/GF with `qualifies` boolean |
| `scripts/init_elo.py` | Reads `dataset/results.csv`, processes 49,296 matches chronologically, computes Elo for all 336 teams, writes Match records and final Elo ratings to DB. Uses 1,000-row commit batches for performance |
| `scripts/train_ml.py` | Loads historical match data, engineers 6 features per match pair, trains `LogisticRegression`, evaluates against Elo baseline, uploads `model.joblib` to GCS |
| `data/wc2026_teams.json` | JSON array of 48 official WC 2026 team names — used by `GET /api/teams?wc_only=true` to filter the full 336-team DB |
| `alembic/versions/9d2638db3740_initial_schema.py` | Initial migration creating all 5 tables |
| `tests/test_elo.py` | 20 unit tests covering K-factor (all 5 match types), GD multiplier (5 cases), expected score, new Elo, and full match update |
| `tests/test_monte_carlo.py` | Tests for group simulation, tiebreaker chain, 3rd-place selection, and full 48-team bracket |
| `tests/test_pipeline.py` | Integration tests for `run_pipeline()` happy path and error handling |
| `tests/test_api.py` | HTTP-level tests for all 9 endpoints — response schema, status codes, auth rejection |

---

## ⚙️ Engine Modules

### `elo.py` — 5 Public Functions

```python
from app.engine.elo import (
    k_factor,
    gd_multiplier,
    expected_score,
    new_elo,
    update_match_elos,
)
```

#### `k_factor(match_type: str, stage: str) → int`

Returns the K-factor weight for a match based on tournament type and stage.

```python
k_factor("FIFA World Cup", "final")       # → 60
k_factor("FIFA World Cup", "group_stage") # → 50
k_factor("Continental Championship", ...) # → 45
k_factor("World Cup Qualifier", ...)      # → 40
k_factor("Friendly", ...)                 # → 20
```

**Logic:** String match on `match_type`. World Cup Final/Semi-Final get 60; all other World Cup stages get 50. The `frozenset({"final", "semi_final"})` check makes the stage branching O(1).

#### `gd_multiplier(goal_diff: int) → float`

```python
gd_multiplier(1)  # → 1.0  (standard)
gd_multiplier(2)  # → 1.5  (dominant win)
gd_multiplier(4)  # → 1.75 (hammering)
```

Accepts absolute goal difference. Rewards dominant victories with more Elo movement.

#### `expected_score(rating_a: float, rating_b: float) → float`

```python
expected_score(1500, 1500)  # → 0.5 (equal teams)
expected_score(1600, 1500)  # → 0.640 (100-point favourite)
expected_score(2000, 1500)  # → 0.947 (massive favourite)
```

Formula: `E_A = 1 / (1 + 10^((R_B − R_A) / 400))`

#### `new_elo(rating, expected, actual, k, gdm) → float`

```python
new_elo(1500, 0.5, 1.0, 50, 1.0)   # → 1525.0 (expected win, K=50)
new_elo(1500, 0.5, 0.5, 50, 1.0)   # → 1500.0 (expected draw)
new_elo(1500, 0.5, 0.0, 50, 1.0)   # → 1475.0 (expected loss)
```

Formula: `R' = R + K × GDM × (S − E)`

#### `update_match_elos(home_rating, away_rating, home_goals, away_goals, match_type, stage) → tuple[float, float]`

The high-level function used by `pipeline.py`. Computes K-factor, GD multiplier, expected scores for both teams, and returns `(new_home_elo, new_away_elo)` in a single call.

```python
new_home, new_away = update_match_elos(
    home_rating=2156.4,
    away_rating=1756.2,
    home_goals=3,
    away_goals=0,
    match_type="FIFA World Cup",
    stage="group_stage",
)
# new_home → ~2160.7, new_away → ~1752.0
```

**Property:** Elo is always zero-sum — `new_home + new_away == home_rating + away_rating`.

---

### `monte_carlo.py` — 6 Public Functions

```python
from app.engine.monte_carlo import (
    simulate_group_match,
    simulate_knockout_match,
    compute_group_standings,
    select_best_third,
    simulate_tournament,
    run_simulations,
)
```

#### `simulate_group_match(elo_a, elo_b) → tuple[int, int]`

Generates a realistic scoreline using Poisson goal sampling:

```python
# Base rate: 1.3 goals per team per match
lambda_a = 1.3 × exp((elo_a - elo_b) / 400)
lambda_b = 1.3 × exp((elo_b - elo_a) / 400)
goals_a = np.random.poisson(lambda_a)
goals_b = np.random.poisson(lambda_b)
```

Two equal teams (both 1500 Elo): λ = 1.3 for each → expected 1.3 goals per side. A team 400 points ahead: λ_a = 1.3 × e ≈ 3.5, λ_b = 1.3 / e ≈ 0.48.

#### `simulate_knockout_match(elo_a, elo_b) → str`

Returns `'a'` or `'b'` — never a draw.

```python
p_a = 1 / (1 + 10^((elo_b - elo_a) / 400))
return 'a' if random.random() < p_a else 'b'
```

#### `compute_group_standings(results: list[dict]) → list[dict]`

Takes a list of match result dicts (`team_a`, `team_b`, `goals_a`, `goals_b`, `elo_a`, `elo_b`) and returns teams ranked by the full tiebreaker chain:

1. Points (3 for win, 1 for draw, 0 for loss)
2. Goal difference (GF − GA)
3. Goals scored (GF)
4. Elo rating (deterministic fallback — never crashes, never random)

#### `select_best_third(third_place_teams: list[dict]) → list[dict]`

Takes all 12 third-place teams and returns the top 8 by the same tiebreaker chain. These 8 advance to the Round of 32.

#### `simulate_tournament(teams: dict[str, float]) → dict[str, dict[str, bool]]`

Simulates one complete 48-team World Cup bracket. Requires exactly 48 teams. Returns a boolean progress dict per team:

```python
result = simulate_tournament({"Argentina": 2156.4, "France": 2089.3, ...})
# result["Argentina"] → {"made_r32": True, "made_r16": True, "made_qf": True,
#                         "made_sf": False, "made_final": False, "won": False}
```

Teams are assigned to groups A–L round-robin (first 4 → Group A, next 4 → Group B, etc.).

#### `run_simulations(teams: dict[str, float], n: int = 10000) → dict[str, dict[str, float]]`

Runs `n` complete tournament simulations and returns aggregate probability floats:

```python
probs = run_simulations(teams_dict, n=10000)
# probs["Argentina"] → {
#   "win_prob": 0.183,
#   "final_prob": 0.341,
#   "sf_prob": 0.512,
#   "qf_prob": 0.671,
#   "r16_prob": 0.824,
#   "r32_prob": 0.991
# }
```

All probabilities = `count / n`. The function called by `pipeline.py` after each new match batch.

---

## 🤖 ML Layer

### Training (`scripts/train_ml.py`)

**Features (6 per match pair):**

| Feature | Type | Description |
|---------|------|-------------|
| `elo_diff` | float | Rating difference — Team A minus Team B |
| `form_a` | float | Points from Team A's last 5 international matches (0–15) |
| `form_b` | float | Points from Team B's last 5 international matches (0–15) |
| `h2h_win_rate` | float | Team A win rate in last 10 head-to-head encounters (0.0–1.0) |
| `stage_weight` | float | Stage importance encoding: Group 0.2, R32 0.4, R16 0.5, QF 0.6, SF 0.8, Final 1.0 |
| `days_rest_diff` | int | Difference in days since each team's last match |

**Target:** `1` = Team A wins, `0` = Team B wins. Draws excluded from training (irrelevant for knockout simulation; handled separately in group stage).

**Train/Test split:** 80/20, stratified by tournament year.

**Validation gate:** If `accuracy(ml) < accuracy(elo_baseline)` on test set → `ELO_ML_BLEND_WEIGHT` forced to 0.0. This prevents the ML layer from degrading predictions.

### Blend formula

```python
# ELO_ML_BLEND_WEIGHT=0.4 (default)
p_final = 0.6 * p_elo + 0.4 * p_ml
```

Configurable via environment variable. Set to `0.0` to run pure Elo mode.

### Model Storage

```python
# train_ml.py uploads after training
from google.cloud import storage
client = storage.Client()
bucket = client.bucket("goaloracle-models")
blob = bucket.blob("models/lr_model.joblib")
blob.upload_from_filename("model.joblib")
```

The model is downloaded once at FastAPI startup and cached in memory. If GCS load fails, the backend falls back to Elo-only mode gracefully.

---

## 📡 API Endpoints — Full Reference

| Method | Path | Auth | Description |
|--------|------|------|-------------|
| `GET` | `/api/health` | None | Health check: `{"status": "ok"}` |
| `GET` | `/api/teams` | None | All teams, Elo desc. `?wc_only=true` filters to 48 WC teams |
| `GET` | `/api/teams/{id}` | None | Single team + latest prediction snapshot |
| `GET` | `/api/predictions/current` | None | Latest win probability snapshot all teams |
| `GET` | `/api/predictions/history/{team_id}` | None | Win probability time-series for one team |
| `GET` | `/api/bracket` | None | All teams with current Elo ratings |
| `GET` | `/api/bracket/dashboard` | None | Top contender, stats, top 10 win probabilities |
| `GET` | `/api/third-place` | None | Third-place standings ranked, qualifying cutoff |
| `GET` | `/api/matches` | None | Match history with Elo deltas. Params: `limit`, `offset` |
| `POST` | `/api/admin/trigger-update` | Bearer token | Trigger full prediction pipeline manually |

---

## 🏛️ Services

### `football_api.py` — `FootballDataClient`

```python
class FootballDataClient:
    def __init__(self, api_key: str, base_url: str = "https://api.football-data.org/v4"):
        ...

    async def get_wc2026_matches(self) -> list[dict]:
        # GET /v4/competitions/WC/matches
        # Headers: X-Auth-Token: {api_key}
        ...

    def parse_match(self, raw: dict) -> dict | None:
        # Normalizes API response:
        # - Applies TEAM_NAME_MAP (e.g., "Korea Republic" → "South Korea")
        # - Maps API stage slugs to DB stage slugs
        # - Returns None for malformed / missing-score entries
        ...
```

**Team name normalization map (current):**
```python
TEAM_NAME_MAP = {
    "USA": "United States",
    "Korea Republic": "South Korea",
}
```

**Stage mapping (API → DB):**
```python
{
    "GROUP_STAGE":    "group_stage",
    "LAST_32":        "round_of_32",
    "LAST_16":        "round_of_16",
    "QUARTER_FINALS": "quarter_final",
    "SEMI_FINALS":    "semi_final",
    "THIRD_PLACE":    "third_place_playoff",
    "FINAL":          "final",
}
```

### `pipeline.py` — `run_pipeline(db: AsyncSession) → dict`

Full update sequence (called by admin router):

1. `FootballDataClient.get_wc2026_matches()` — fetch all WC 2026 matches from API
2. For each match with `status == "FINISHED"`:
   - Check `api_match_id` against `matches` table — skip if already processed
   - `get_or_create_team()` — upsert home + away teams
   - `update_match_elos()` — compute new ratings
   - `INSERT Match` record with before/after Elo
   - `UPDATE Team.elo_rating` for both teams
   - If `stage == "group_stage"`: call `update_third_place_standings()`
3. If any new matches processed:
   - `SELECT` all WC teams (where `group_name IS NOT NULL`, fallback to all teams)
   - `run_simulations(teams_dict, n=1000)` — Monte Carlo
   - `INSERT PredictionSnapshot` for every WC team
4. `INSERT ApiPollLog` — status code + match count
5. `COMMIT`
6. Return `{"new_matches": N, "snapshot_written": bool}`

---

## 🗃️ Database Schema

### `teams` table

| Column | Type | Constraints | Description |
|--------|------|------------|-------------|
| `id` | INTEGER | PK, autoincrement | Internal team ID |
| `name` | VARCHAR(100) | UNIQUE, NOT NULL | Canonical team name (e.g., "South Korea") |
| `code` | VARCHAR(3) | NOT NULL | 3-char uppercase code derived from name |
| `group_name` | VARCHAR(2) | NULLABLE | WC 2026 group A–L (null for non-WC teams) |
| `group_position` | INTEGER | NULLABLE | Position within group (1–4) |
| `is_third_place_qualifier` | BOOLEAN | NOT NULL, default=false | True if in top 8 of all third-place teams |
| `elo_rating` | FLOAT | NOT NULL, default=1500.0 | Current Elo rating |
| `is_eliminated` | BOOLEAN | NOT NULL, default=false | True if knocked out of tournament |
| `created_at` | DATETIME(tz) | NOT NULL | Row creation timestamp (UTC) |
| `updated_at` | DATETIME(tz) | NOT NULL | Last update timestamp (UTC) |

### `matches` table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Internal match ID |
| `home_team_id` | INTEGER FK → teams.id | Home team reference |
| `away_team_id` | INTEGER FK → teams.id | Away team reference |
| `home_goals` | INTEGER NULLABLE | Goals scored by home team |
| `away_goals` | INTEGER NULLABLE | Goals scored by away team |
| `stage` | VARCHAR(50) | Stage slug: group_stage, round_of_32, etc. |
| `match_date` | DATETIME(tz) NULLABLE | UTC match kickoff time |
| `home_elo_before` | FLOAT NULLABLE | Home Elo before this match |
| `away_elo_before` | FLOAT NULLABLE | Away Elo before this match |
| `home_elo_after` | FLOAT NULLABLE | Home Elo after this match |
| `away_elo_after` | FLOAT NULLABLE | Away Elo after this match |
| `processed` | BOOLEAN | True if Elo update has been applied |
| `api_match_id` | VARCHAR(50) UNIQUE NULLABLE | football-data.org match ID (deduplication key) |

### `third_place_standings` table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Standing row ID |
| `team_id` | INTEGER FK UNIQUE | One row per team |
| `points` | INTEGER | Points from group stage matches |
| `goals_for` | INTEGER | Total goals scored in group |
| `goals_against` | INTEGER | Total goals conceded in group |
| `qualifies` | BOOLEAN | True if ranked in top 8 across all 12 groups |

### `prediction_snapshots` table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Snapshot ID |
| `team_id` | INTEGER FK | Team reference |
| `win_probability` | FLOAT | P(tournament winner) — 0.0 to 1.0 |
| `final_probability` | FLOAT | P(reaches Final) |
| `sf_probability` | FLOAT | P(reaches Semi-Finals) |
| `qf_probability` | FLOAT | P(reaches Quarter-Finals) |
| `r16_probability` | FLOAT | P(reaches Round of 16) |
| `r32_probability` | FLOAT | P(reaches Round of 32) |
| `snapshot_at` | DATETIME(tz) | When this snapshot was computed |

### `api_poll_log` table

| Column | Type | Description |
|--------|------|-------------|
| `id` | INTEGER PK | Log entry ID |
| `polled_at` | DATETIME(tz) | When the poll was executed |
| `status_code` | INTEGER | HTTP status from football-data.org |
| `new_matches_found` | INTEGER | Number of new FINISHED matches found |
| `error_message` | TEXT NULLABLE | Error string if poll failed |

---

## 🛠️ Local Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv
.venv\Scripts\activate        # Windows
source .venv/bin/activate      # macOS/Linux

# Install all dependencies
pip install -r requirements.txt

# Configure environment
cp .env.example .env
# Edit .env with your values

# Run database migrations (creates dev.db for SQLite)
alembic upgrade head

# Seed historical Elo ratings (~2–5 minutes)
.venv\Scripts\python scripts/init_elo.py

# Start the development server
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Health check: `curl http://localhost:8000/api/health`

Manually trigger the prediction pipeline:
```bash
python -c "
import urllib.request
req = urllib.request.Request('http://127.0.0.1:8000/api/admin/trigger-update', method='POST')
req.add_header('Authorization', 'Bearer dev_secret_placeholder')
print(urllib.request.urlopen(req).read().decode())
"
```

---

## 🧪 Running Tests

```bash
cd backend
.venv\Scripts\activate

# Run all tests
.venv\Scripts\python -m pytest tests/ -v

# Run specific test file
.venv\Scripts\python -m pytest tests/test_elo.py -v

# Run with coverage
.venv\Scripts\python -m pytest tests/ --cov=app --cov-report=term-missing
```

**Test suite coverage:**

| File | Tests | What It Covers |
|------|-------|---------------|
| `tests/test_elo.py` | 20 tests | `k_factor` all 5 types, `gd_multiplier` all cases, `expected_score` symmetry + edge cases, `new_elo` win/draw/loss, `update_match_elos` zero-sum property |
| `tests/test_monte_carlo.py` | ~15 tests | Poisson goal generation, group standings tiebreakers, 3rd-place selection ordering, 48-team full bracket simulation |
| `tests/test_pipeline.py` | ~8 tests | `run_pipeline` happy path, no-new-matches path, API error handling, authentication rejection on wrong secret |
| `tests/test_api.py` | ~18 tests | All 9 endpoints: status codes, response schema fields, pagination, 404 on missing team |

---

## 🔐 Environment Variables

| Variable | Type | Default | Description |
|----------|------|---------|-------------|
| `DATABASE_URL` | str | — | Async SQLAlchemy URL. `sqlite+aiosqlite:///./dev.db` locally; `postgresql+asyncpg://...@host:6543/...?pgbouncer=true` in prod |
| `FOOTBALL_DATA_API_KEY` | str | — | football-data.org API key |
| `ADMIN_SECRET` | str | — | Bearer token for `/api/admin/trigger-update` |
| `GCS_BUCKET_NAME` | str | — | GCS bucket for model storage (e.g., `goaloracle-models`) |
| `GCS_MODEL_PATH` | str | — | Blob path within bucket (e.g., `models/lr_model.joblib`) |
| `GOOGLE_CLOUD_PROJECT` | str | — | GCP project ID for Cloud Storage auth |
| `MONTE_CARLO_ITERATIONS` | int | `10000` | Simulation iterations per pipeline run |
| `ELO_ML_BLEND_WEIGHT` | float | `0.4` | ML weight in blended probability (0.0–1.0) |

---

## ☁️ Deploying to Cloud Run

```bash
cd backend

# 1. Build and push Docker image
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/goaloracle-api

# 2. Deploy
gcloud run deploy goaloracle-api \
  --image gcr.io/YOUR_PROJECT_ID/goaloracle-api \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --timeout 300 \
  --set-env-vars DATABASE_URL="postgresql+asyncpg://...:6543/postgres?pgbouncer=true",\
FOOTBALL_DATA_API_KEY="...",\
ADMIN_SECRET="...",\
GCS_BUCKET_NAME="goaloracle-models",\
GCS_MODEL_PATH="models/lr_model.joblib",\
GOOGLE_CLOUD_PROJECT="...",\
MONTE_CARLO_ITERATIONS="10000",\
ELO_ML_BLEND_WEIGHT="0.4"

# 3. Get the deployed URL
gcloud run services describe goaloracle-api \
  --region us-central1 --format 'value(status.url)'
```

**Dockerfile:**

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

> **⚠️ Memory:** Always set `--memory 1Gi`. The 48-team Monte Carlo (10,000 iterations) requires more than 512Mi. Containers with 512Mi will OOM during simulation.

> **⚠️ PgBouncer:** In production, use Supabase port **6543** (PgBouncer transaction mode), not port 5432 (direct connection). Run Alembic migrations using port 5432 locally first, then switch to 6543 for Cloud Run.

---

## 📄 License

This project is open-source and available for educational and commercial use under the MIT License.

---

**Made with ❤️ by [Abdul Hayy Khan](https://www.linkedin.com/in/abdulhayykhan/)**
