# GoalOracle — Technical Requirements Document (TRD)

**Version:** 1.2  
**Date:** June 2026  
**Author:** Abdul Hayy Khan  
**Status:** Draft  
**Changelog:**
- v1.1 — Deployment updated from Railway to Google Cloud Run + Supabase
- v1.2 — 32 teams → 48 teams throughout; schema updated (group_name, stage enum, new tables); PgBouncer added; memory bumped to 1Gi; scheduler interval 30min → 10min; Monte Carlo updated with 48-team bracket logic, tiebreaker chain, and 3rd-place matrix; testing table expanded

---

## 1. System Overview

### 1.1 Architecture Summary

GoalOracle is a three-layer system:

1. **Prediction Engine** — Pure Python: Elo calculator + Monte Carlo simulator + Scikit-learn ML layer
2. **Backend API** — FastAPI serving prediction data, receiving webhook/scheduled triggers, writing to PostgreSQL
3. **Frontend** — Next.js consuming the API, rendering bracket visualization and probability charts

```
┌─────────────────────────────────────────────────────────┐
│                      FRONTEND                           │
│         Next.js + Recharts  [Vercel]                    │
└──────────────────────┬──────────────────────────────────┘
                       │ HTTP / REST
┌──────────────────────▼──────────────────────────────────┐
│                    BACKEND API                          │
│         FastAPI  [Google Cloud Run]                     │
│    POST /api/admin/trigger-update  ◄──── Cloud Scheduler│
└──────────────────────┬──────────────────────────────────┘
                       │
        ┌──────────────┼──────────────┐
        │              │              │
┌───────▼──────┐ ┌─────▼──────┐ ┌────▼──────────┐
│  Elo Engine  │ │  Monte     │ │  ML Layer     │
│  (Python)    │ │  Carlo     │ │  (Scikit-     │
│              │ │  (NumPy)   │ │   learn LR)   │
└──────────────┘ └────────────┘ └───────────────┘
         │                              │
         │                    ┌─────────▼──────────┐
         │                    │   Cloud Storage     │
         │                    │  (model.joblib)     │
         │                    └────────────────────┘
         │
┌────────▼────────────────────────────────────────────────┐
│                  DATA SOURCES                           │
│  football-data.org API  |  Supabase PostgreSQL  |  CSV  │
└─────────────────────────────────────────────────────────┘
```

---

## 2. Tech Stack

| Layer | Technology | Justification |
|-------|-----------|---------------|
| Language | Python 3.11+ | Primary stack, ML ecosystem |
| Backend Framework | FastAPI | Async, fast, automatic OpenAPI docs |
| Database | Supabase PostgreSQL | Free tier (500MB), no Cloud SQL cost |
| ORM | SQLAlchemy 2.0 | Native async support with FastAPI |
| Scheduler | Google Cloud Scheduler | Required for Cloud Run — APScheduler dies when container scales to zero |
| ML | Scikit-learn | Logistic Regression, no DL overhead |
| Numerical | NumPy | Monte Carlo vectorized simulation |
| Data Processing | Pandas | Historical CSV ingestion and feature engineering |
| Frontend | Next.js 14 (App Router) | Fits existing stack |
| Charts | Recharts | React-native, simple bracket/probability charts |
| Backend Hosting | Google Cloud Run | Containerized, scales to zero, $5 GCP credit covers it |
| Model Storage | Google Cloud Storage | Persists serialized ML model across container restarts |
| Frontend Hosting | Vercel | Free tier, standard Next.js deployment |
| Container Registry | Google Artifact Registry | Required for Cloud Run deployment |
| HTTP Client | httpx (async) | Async-compatible API polling |

---

## 3. Database Schema

### 3.1 Tables

```sql
-- All 48 tournament teams + their current Elo rating
CREATE TABLE teams (
    id            SERIAL PRIMARY KEY,
    name          VARCHAR(100) UNIQUE NOT NULL,  -- Official FIFA name
    code          CHAR(3) NOT NULL,              -- e.g. ARG, BRA, ENG
    group_name    VARCHAR(2),                    -- A through L (12 groups)
    group_position INTEGER,                      -- 1st, 2nd, or 3rd place in group (set post-group stage)
    is_third_place_qualifier BOOLEAN DEFAULT FALSE, -- one of 8 best 3rd-place teams
    elo_rating    FLOAT NOT NULL DEFAULT 1500.0,
    is_eliminated BOOLEAN DEFAULT FALSE,
    created_at    TIMESTAMP DEFAULT NOW(),
    updated_at    TIMESTAMP DEFAULT NOW()
);

-- Every processed match result
CREATE TABLE matches (
    id              SERIAL PRIMARY KEY,
    home_team_id    INTEGER REFERENCES teams(id),
    away_team_id    INTEGER REFERENCES teams(id),
    home_goals      INTEGER,
    away_goals      INTEGER,
    stage           VARCHAR(50),
    -- stage values: group_stage | round_of_32 | round_of_16
    --               quarter_final | semi_final | third_place_playoff | final
    match_date      TIMESTAMP,
    home_elo_before FLOAT,
    away_elo_before FLOAT,
    home_elo_after  FLOAT,
    away_elo_after  FLOAT,
    processed       BOOLEAN DEFAULT FALSE,
    api_match_id    VARCHAR(50) UNIQUE  -- football-data.org match ID
);

-- Live 3rd-place standings during group stage
-- Tracks all 12 third-place teams ranked by points/GD/GF for the 8-qualifier cutoff
CREATE TABLE third_place_standings (
    id              SERIAL PRIMARY KEY,
    team_id         INTEGER REFERENCES teams(id) UNIQUE,
    points          INTEGER DEFAULT 0,
    goals_for       INTEGER DEFAULT 0,
    goals_against   INTEGER DEFAULT 0,
    goal_difference INTEGER GENERATED ALWAYS AS (goals_for - goals_against) STORED,
    qualifies       BOOLEAN DEFAULT FALSE,  -- true if currently in top 8
    updated_at      TIMESTAMP DEFAULT NOW()
);

-- Snapshot of all team probabilities after each prediction run
CREATE TABLE prediction_snapshots (
    id                  SERIAL PRIMARY KEY,
    team_id             INTEGER REFERENCES teams(id),
    win_probability     FLOAT,  -- probability of winning the tournament
    final_probability   FLOAT,  -- probability of reaching the final
    sf_probability      FLOAT,  -- probability of reaching semi-finals
    qf_probability      FLOAT,  -- probability of reaching quarter-finals
    r16_probability     FLOAT,  -- probability of reaching round of 16
    r32_probability     FLOAT,  -- probability of reaching round of 32 (advancing from groups)
    snapshot_at         TIMESTAMP DEFAULT NOW(),
    trigger_match_id    INTEGER REFERENCES matches(id)
);

-- Raw API poll log for debugging
CREATE TABLE api_poll_log (
    id                  SERIAL PRIMARY KEY,
    polled_at           TIMESTAMP DEFAULT NOW(),
    status_code         INTEGER,
    new_matches_found   INTEGER DEFAULT 0,
    error_message       TEXT
);
```

---

## 4. Prediction Engine Specification

### 4.1 Elo Rating System

**Formula:**

```
Expected Score:  E_A = 1 / (1 + 10^((R_B - R_A) / 400))
New Rating:      R_A' = R_A + K * (S_A - E_A)
```

Where:
- `R_A`, `R_B` = current Elo ratings of Team A and Team B
- `S_A` = actual score (1 = win, 0.5 = draw, 0 = loss)
- `K` = K-factor based on match type (see table below)

**K-Factor Table:**

| Match Type | K |
|-----------|---|
| FIFA World Cup (Final / SF) | 60 |
| FIFA World Cup (other rounds) | 50 |
| Continental Championship | 45 |
| World Cup Qualifier | 40 |
| International Friendly | 20 |

**Goal Difference Multiplier (applied to K):**

| Goal Difference | Multiplier |
|----------------|-----------|
| 1 goal | 1.0 |
| 2 goals | 1.5 |
| 3+ goals | 1.75 |

**Initialization:**
- Process entire Kaggle dataset (1872–2024) chronologically
- All teams start at rating 1500
- Final ratings after full historical processing become starting Elo for 2026 tournament
- 2026 pre-tournament match results (Jan–May 2026) are also processed before tournament start

### 4.2 Monte Carlo Simulation

**48-Team Tournament Structure (2026 format):**

```
Group Stage (12 groups × 4 teams)
    ↓ Top 2 per group (24) + 8 best 3rd-place teams = 32 advance
Round of 32  →  Round of 16  →  Quarter-Finals  →  Semi-Finals  →  Final
```

**Main simulation function:**

```python
def simulate_tournament(teams: dict, bracket: dict, n_simulations: int = 10000) -> dict:
    """
    teams:   {team_id: elo_rating}
    bracket: current tournament state (which teams remain, which stage)
    Returns: {team_id: {win_prob, final_prob, sf_prob, qf_prob, r16_prob, r32_prob}}
    """
    stage_counts = defaultdict(lambda: defaultdict(int))

    for _ in range(n_simulations):
        results = simulate_single_bracket(teams, bracket)
        for stage, winner_id in results.items():
            stage_counts[winner_id][stage] += 1

    return {
        team_id: {stage: count / n_simulations for stage, count in counts.items()}
        for team_id, counts in stage_counts.items()
    }
```

**Knockout match simulation:**

```python
def simulate_match(elo_a: float, elo_b: float) -> str:
    """Returns 'a' or 'b' — no draws in knockout stage."""
    p_a = 1 / (1 + 10 ** ((elo_b - elo_a) / 400))
    return 'a' if random.random() < p_a else 'b'
```

**Group Stage simulation with full tiebreaker chain:**

```python
def simulate_group(group_teams: list[dict]) -> tuple[list, list, dict]:
    """
    Simulates all 6 matches in a 4-team group.
    Returns: (top2_advancing, third_place_team, group_stats)
    Tiebreaker order: points → goal_difference → goals_scored
                      → head_to_head → Elo rating (deterministic fallback, never crashes)
    """
    # Simulate W/D/L for each match using 3-outcome Elo probability
    # Track: points, goals_for, goals_against, head_to_head records per team
    # Apply tiebreakers in order — final fallback is higher Elo (never random, never crash)
    ...
```

**3rd-Place Team Selection and Round of 32 Seeding:**

After group stage simulation in each iteration:
1. Collect all 12 third-place teams with their stats (points, GD, GF)
2. Rank by points → GD → GF → Elo (fallback)
3. Top 8 advance to Round of 32
4. Assign Round of 32 slots using FIFA 2026 official bracket assignment matrix

```python
# FIFA 2026 official 3rd-place bracket assignment matrix
# Key: frozenset of group letters the 3rd-place qualifiers came from
# Value: dict mapping team to R32 slot
# ACTION REQUIRED: Populate from official FIFA 2026 bracket documentation before implementation
THIRD_PLACE_BRACKET_MATRIX = {
    # frozenset({'A','B','C','D','E','F','G','H'}): {...slot assignments...},
    # ... all valid combinations of 8 from 12 groups
}
```

**Performance target:** 10,000 iterations must complete in **< 60 seconds** on 1Gi Cloud Run instance. If benchmarks exceed this, vectorize group stage simulation using NumPy matrix operations across all iterations simultaneously rather than a pure Python loop.

### 4.3 ML Adjustment Layer

**Model:** Logistic Regression (Scikit-learn)

**Feature Vector (per match):**

| Feature | Description | Source |
|---------|------------|--------|
| `elo_diff` | Elo rating difference (Team A - Team B) | Elo engine |
| `form_a` | Points from last 5 international matches (Team A) | Historical data |
| `form_b` | Points from last 5 international matches (Team B) | Historical data |
| `h2h_win_rate` | Team A win rate in last 10 head-to-head matches | Historical data |
| `stage_weight` | Encoded tournament stage (0.2 knockout → 1.0 final) | Bracket state |
| `days_rest_diff` | Difference in days since last match | Match schedule |

**Target Variable:** Match outcome (1 = Team A wins, 0 = Team B wins) — draws resolved by Elo in knockout, tracked separately in group stage

**Training Data:**
- All historical World Cup matches from Kaggle dataset with complete feature vectors
- Minimum ~400 labeled World Cup matches available
- Train/test split: 80/20, stratified by tournament year

**Integration with Monte Carlo:**
- ML model outputs `p_win_adjusted` per match
- Blended with Elo probability: `p_final = 0.6 * p_elo + 0.4 * p_ml`
- Weights tunable via config — fallback to 1.0 Elo if ML accuracy < Elo baseline on test set

**Validation:** If ML layer does not beat pure Elo on held-out test set, blend weight drops to 0 (Elo only). This is documented in README.

---

## 5. Backend API Specification

### 5.1 Endpoints

| Method | Path | Description |
|--------|------|-------------|
| GET | `/api/teams` | All 48 teams with current Elo and elimination status |
| GET | `/api/teams/{id}` | Single team detail: Elo, form, probability breakdown by stage |
| GET | `/api/predictions/current` | Latest prediction snapshot for all teams |
| GET | `/api/predictions/history/{team_id}` | Time-series of win probabilities for one team |
| GET | `/api/bracket` | Full current bracket state with probabilities (all 7 stages) |
| GET | `/api/third-place` | Live 3rd-place standings: all 12 teams ranked, qualifying cutoff at 8th |
| GET | `/api/matches` | All processed match results |
| POST | `/api/admin/trigger-update` | Manually trigger prediction re-run (Cloud Scheduler target, auth required) |
| GET | `/api/health` | Health check endpoint |

### 5.2 Scheduler — Google Cloud Scheduler

**Why not APScheduler:** Cloud Run scales to zero when idle. APScheduler lives inside the FastAPI process — when the container shuts down, the scheduler dies silently. Cloud Scheduler is an external GCP service that sends an HTTP POST to the running container every 10 minutes, waking it if needed.

**Cloud Scheduler job configuration:**

```
Name:      goaloracle-poll
Schedule:  */10 * * * *          (every 10 minutes — flat interval, no match-window logic)
Target:    HTTP
URL:       https://goaloracle-api-xxxx.run.app/api/admin/trigger-update
Method:    POST
Headers:   Authorization: Bearer {ADMIN_SECRET}
Timezone:  UTC
```

**Setup via gcloud CLI:**

```bash
gcloud scheduler jobs create http goaloracle-poll \
  --schedule="*/10 * * * *" \
  --uri="https://goaloracle-api-xxxx.run.app/api/admin/trigger-update" \
  --message-body="{}" \
  --headers="Content-Type=application/json,Authorization=Bearer ${ADMIN_SECRET}" \
  --time-zone="UTC" \
  --location="us-central1"
```

**`/api/admin/trigger-update` endpoint (secured):**

```python
@router.post("/admin/trigger-update")
async def trigger_update(request: Request):
    auth = request.headers.get("Authorization", "")
    if auth != f"Bearer {settings.ADMIN_SECRET}":
        raise HTTPException(status_code=401)
    await run_poll_and_update()
    return {"status": "ok"}
```

**`poll_and_update` function sequence (triggered by Cloud Scheduler):**
1. Call football-data.org API for competition matches
2. Compare against `api_match_id` values in `matches` table
3. For each new completed match:
   - Insert raw result into `matches`
   - Update both teams' Elo ratings
   - If group stage match: update `third_place_standings` and recalculate qualifying cutoff
   - Mark eliminated teams if applicable
4. Re-run Monte Carlo simulation (10,000 iterations, full 48-team bracket)
5. Run ML layer adjustment
6. Write new snapshot to `prediction_snapshots`
7. Log poll result to `api_poll_log`

### 5.3 football-data.org API Integration

**Endpoint used:**
```
GET https://api.football-data.org/v4/competitions/WC/matches
Headers: X-Auth-Token: {API_KEY}
```

**Rate limits (free tier):** 10 requests/minute — respected via 30-minute polling interval

**Response parsing:** Extract `homeTeam.name`, `awayTeam.name`, `score.fullTime`, `stage`, `utcDate`, `id`

**Team name normalization:** Map API names → canonical names used in database (e.g., "USA" → "United States", "Korea Republic" → "South Korea")

---

## 6. Frontend Specification

### 6.1 Pages

| Route | Component | Description |
|-------|-----------|-------------|
| `/` | `BracketView` | Main bracket with live win probabilities across all 7 stages |
| `/third-place` | `ThirdPlaceTracker` | Live 3rd-place leaderboard with qualifying cutoff line |
| `/team/[id]` | `TeamDetail` | Per-team Elo, form, probability timeline |
| `/methodology` | `Methodology` | Plain-language explanation of Elo, Monte Carlo, 3rd-place selection, and ML layer |
| `/matches` | `MatchLog` | All processed results with Elo deltas |

### 6.2 Data Fetching

- All data fetched from GoalOracle FastAPI backend
- Next.js `revalidate: 300` (5-minute ISR) on bracket and predictions pages
- Team detail pages fetch client-side for probability timeline charts

### 6.3 Key Components

**`BracketView`:**
- Shows all 12 groups with current standings and advancement probabilities
- Knockout bracket renders Round of 32 → R16 → QF → SF → Final as SVG or CSS grid
- Each team node shows: flag, name, win probability %, Elo rating
- Eliminated teams visually dimmed

**`ThirdPlaceTracker`:**
- Table of all 12 third-place teams ranked by points → GD → GF
- Cutoff line drawn after 8th position — teams above qualify for Round of 32
- Shows probability of each borderline 3rd-place team making the cut

**`ProbabilityBar`:**
- Horizontal bar showing each team's tournament win probability
- Sorted descending, color-coded by probability range

**`ProbabilityTimeline`:**
- Recharts LineChart showing win probability over time for a selected team
- X-axis: match dates, Y-axis: probability %

---

## 7. Project Structure

```
goaloracle/
├── backend/
│   ├── app/
│   │   ├── main.py                  # FastAPI app + lifespan
│   │   ├── routers/
│   │   │   ├── teams.py
│   │   │   ├── predictions.py
│   │   │   ├── matches.py
│   │   │   ├── bracket.py
│   │   │   ├── third_place.py       # /api/third-place — live 3rd-place standings
│   │   │   └── admin.py             # /trigger-update endpoint (Cloud Scheduler target)
│   │   ├── engine/
│   │   │   ├── elo.py               # Elo rating calculation
│   │   │   ├── monte_carlo.py       # 48-team tournament simulation + 3rd-place logic
│   │   │   ├── third_place.py       # 3rd-place ranking + FIFA bracket assignment matrix
│   │   │   ├── ml_layer.py          # Logistic regression model
│   │   │   └── pipeline.py          # Orchestrates full prediction run
│   │   ├── services/
│   │   │   ├── football_api.py      # football-data.org client
│   │   │   └── gcs.py               # Cloud Storage: load/save model.joblib
│   │   ├── models/
│   │   │   └── db.py                # SQLAlchemy models
│   │   └── core/
│   │       ├── config.py            # Settings / env vars
│   │       └── database.py          # DB connection + session (PgBouncer URL)
│   ├── scripts/
│   │   ├── init_elo.py              # One-time: process historical CSV → seed DB (48 teams)
│   │   └── train_ml.py              # One-time: train + upload model.joblib to GCS
│   ├── data/
│   │   └── results.csv              # Kaggle historical dataset (gitignored if large)
│   ├── tests/
│   │   ├── test_elo.py
│   │   ├── test_monte_carlo.py
│   │   ├── test_third_place.py      # Tiebreaker chain + bracket matrix tests
│   │   └── test_api.py
│   ├── requirements.txt
│   └── Dockerfile
│
├── frontend/
│   ├── app/
│   │   ├── page.tsx                 # Bracket view (all 7 stages)
│   │   ├── third-place/page.tsx     # 3rd-place tracker
│   │   ├── team/[id]/page.tsx
│   │   ├── methodology/page.tsx
│   │   └── matches/page.tsx
│   ├── components/
│   │   ├── BracketView.tsx
│   │   ├── ThirdPlaceTracker.tsx
│   │   ├── ProbabilityBar.tsx
│   │   ├── ProbabilityTimeline.tsx
│   │   └── TeamCard.tsx
│   ├── lib/
│   │   └── api.ts                   # API client
│   └── package.json
│
├── docker-compose.yml               # Local dev: FastAPI + PostgreSQL
├── .env.example
└── README.md
```

---

## 8. Environment Variables

```env
# Backend (set in Cloud Run environment)
DATABASE_URL=postgresql+asyncpg://postgres:[password]@db.[supabase-ref].supabase.co:5432/postgres
FOOTBALL_DATA_API_KEY=your_key_here
MONTE_CARLO_ITERATIONS=10000
ELO_ML_BLEND_WEIGHT=0.4              # Weight given to ML layer (0 = Elo only)
ADMIN_SECRET=your_admin_secret       # Shared secret between Cloud Scheduler and API
GCS_BUCKET_NAME=goaloracle-models
GCS_MODEL_PATH=models/lr_model.joblib
GOOGLE_CLOUD_PROJECT=your_project_id

# Frontend (set in Vercel environment)
NEXT_PUBLIC_API_URL=https://goaloracle-api-xxxx.run.app
```

---

## 9. Testing Requirements

| Test | Type | Coverage Target |
|------|------|----------------|
| Elo rating calculation correctness | Unit | 100% of formula branches |
| Elo K-factor application by match type | Unit | All 5 match types |
| Monte Carlo probabilities sum to 1.0 | Unit | Always, all 48 teams |
| Monte Carlo 48-team bracket simulation | Integration | Full tournament, all 7 stages |
| Group stage tiebreaker chain | Unit | All 5 tiebreaker levels including Elo fallback |
| 3rd-place ranking — top 8 selection | Unit | Points/GD/GF/Elo ordering |
| 3rd-place bracket matrix — all 32 R32 slots filled | Integration | No empty slots, no duplicate assignments |
| ML feature extraction from match data | Unit | All 6 features |
| API endpoint response schemas | Integration | All 9 endpoints |
| `/api/third-place` returns 12 teams ranked | Integration | Correct ordering |
| `/admin/trigger-update` auth rejection | Unit | Missing / wrong secret |
| `/admin/trigger-update` triggers pipeline | Integration | Happy path |
| GCS model load on startup | Integration | Model loads without error |
| Team name normalization mapping | Unit | All known API name variants |

---

## 10. Deployment

### 10.1 GCP Services Used

| Service | Purpose | Cost |
|---------|---------|------|
| Cloud Run | Host FastAPI container (1Gi memory) | $0 (free tier: 2M req/month) |
| Cloud Scheduler | Trigger `/trigger-update` every 10 min | $0 (free tier: 3 jobs/month) |
| Cloud Storage | Persist serialized ML model (`model.joblib`) | ~$0.02/month |
| Artifact Registry | Store Docker image | $0 (free tier) |
| Supabase | PostgreSQL database + PgBouncer | $0 (free tier: 500MB) |
| Vercel | Host Next.js frontend | $0 (free tier) |

**Estimated total monthly cost: < $0.05** — well within $5 GCP credit.

### 10.2 Dockerfile

```dockerfile
FROM python:3.11-slim
WORKDIR /app
COPY requirements.txt .
RUN pip install --no-cache-dir -r requirements.txt
COPY . .
# Cloud Run injects PORT env variable
CMD ["sh", "-c", "uvicorn app.main:app --host 0.0.0.0 --port ${PORT:-8000}"]
```

**Critical:** Do not hardcode port 8000 — Cloud Run sets `PORT` dynamically.

### 10.3 Cloud Run Deployment

```bash
# 1. Authenticate
gcloud auth login
gcloud config set project YOUR_PROJECT_ID

# 2. Build and push image to Artifact Registry
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/goaloracle-api

# 3. Deploy to Cloud Run
gcloud run deploy goaloracle-api \
  --image gcr.io/YOUR_PROJECT_ID/goaloracle-api \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --set-env-vars DATABASE_URL=$DATABASE_URL,\
FOOTBALL_DATA_API_KEY=$FOOTBALL_DATA_API_KEY,\
ADMIN_SECRET=$ADMIN_SECRET,\
GCS_BUCKET_NAME=goaloracle-models,\
GOOGLE_CLOUD_PROJECT=YOUR_PROJECT_ID \
  --memory 1Gi \
  --timeout 300
```

**Memory set to 1Gi** — required for 48-team Monte Carlo simulation (10,000 iterations × larger bracket). 512Mi will OOM.

### 10.4 ML Model Storage (Cloud Storage)

Cloud Run containers are stateless — the serialized `model.joblib` file is lost on every redeploy. It must live in Cloud Storage.

**`train_ml.py` uploads the model after training:**

```python
from google.cloud import storage

def upload_model(local_path: str, bucket: str, blob_path: str):
    client = storage.Client()
    bucket = client.bucket(bucket)
    blob = bucket.blob(blob_path)
    blob.upload_from_filename(local_path)
    print(f"Model uploaded to gs://{bucket}/{blob_path}")
```

**`gcs.py` loads the model at FastAPI startup:**

```python
# Called once in app lifespan — loaded into memory, not re-fetched per request
async def load_model_from_gcs() -> LogisticRegression:
    client = storage.Client()
    bucket = client.bucket(settings.GCS_BUCKET_NAME)
    blob = bucket.blob(settings.GCS_MODEL_PATH)
    with tempfile.NamedTemporaryFile(suffix=".joblib") as f:
        blob.download_to_filename(f.name)
        return joblib.load(f.name)
```

### 10.5 Supabase PostgreSQL Setup + PgBouncer

**Why PgBouncer:** Supabase free tier caps direct PostgreSQL connections at 20. If Cloud Run scales horizontally, each container instance creates its own SQLAlchemy connection pool. 3 instances × 5 pool_size = 15 connections — dangerously close to the cap. PgBouncer (transaction mode) pools all app connections through a single proxy, keeping actual database connections low regardless of how many containers are running.

**Connection configuration:**

```
Direct connection (local dev only):   port 5432
PgBouncer connection (production):    port 6543  ← use this in Cloud Run
```

**DATABASE_URL for production (Cloud Run):**

```env
# Use port 6543 (PgBouncer) — NOT port 5432 (direct)
DATABASE_URL=postgresql+asyncpg://postgres:[password]@db.[ref].supabase.co:6543/postgres?pgbouncer=true
```

**SQLAlchemy pool config when using PgBouncer transaction mode:**

```python
engine = create_async_engine(
    settings.DATABASE_URL,
    pool_size=5,
    max_overflow=2,
    pool_pre_ping=True,
    # Required for PgBouncer transaction mode:
    connect_args={"server_settings": {"jit": "off"}}
)
```

**Setup steps:**
1. Create free project at supabase.com
2. Go to Settings → Database → Connection Pooling
3. Enable connection pooling, set mode to **Transaction**
4. Copy the pooler connection string (port 6543)
5. Add to Cloud Run environment as `DATABASE_URL`
6. Run Alembic migrations using direct connection (port 5432) locally, not via PgBouncer

### 10.6 Cloud Scheduler Setup

```bash
# Get the deployed Cloud Run URL first
CLOUD_RUN_URL=$(gcloud run services describe goaloracle-api \
  --region us-central1 --format 'value(status.url)')

# Create scheduler job — 10 minute flat interval
gcloud scheduler jobs create http goaloracle-poll \
  --schedule="*/10 * * * *" \
  --uri="${CLOUD_RUN_URL}/api/admin/trigger-update" \
  --message-body="{}" \
  --headers="Content-Type=application/json,Authorization=Bearer ${ADMIN_SECRET}" \
  --time-zone="UTC" \
  --location="us-central1"
```

### 10.7 Frontend (Vercel)

- Standard Next.js deployment — `vercel deploy`
- Set `NEXT_PUBLIC_API_URL` to Cloud Run service URL in Vercel dashboard

### 10.8 First-Run Sequence

```bash
# 1. Download Kaggle dataset → backend/data/results.csv

# 2. Create GCS bucket
gsutil mb -l us-central1 gs://goaloracle-models

# 3. Point local env to Supabase, run migrations
alembic upgrade head

# 4. Seed Elo ratings from historical data (one-time, runs locally)
python scripts/init_elo.py

# 5. Train ML model + upload to GCS (one-time, runs locally)
python scripts/train_ml.py

# 6. Deploy to Cloud Run
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/goaloracle-api
gcloud run deploy goaloracle-api ...

# 7. Create Cloud Scheduler job
gcloud scheduler jobs create http goaloracle-poll ...

# 8. Manually trigger first prediction run
curl -X POST https://goaloracle-api-xxxx.run.app/api/admin/trigger-update \
  -H "Authorization: Bearer ${ADMIN_SECRET}"
```

---

## 11. Dependencies

### 11.1 Backend

```
fastapi>=0.111
uvicorn[standard]>=0.29
sqlalchemy[asyncio]>=2.0
asyncpg>=0.29
alembic>=1.13
httpx>=0.27
pandas>=2.2
numpy>=1.26
scikit-learn>=1.4
joblib>=1.4                  # ML model serialization
google-cloud-storage>=2.16   # Load/save model.joblib from GCS
python-dotenv>=1.0
pydantic-settings>=2.2
```

### 11.2 Frontend

```json
{
  "next": "^14.0.0",
  "react": "^18.0.0",
  "recharts": "^2.12.0",
  "axios": "^1.6.0",
  "tailwindcss": "^3.4.0"
}
```

---

## 12. Known Technical Risks

| Risk | Impact | Mitigation |
|------|--------|-----------|
| Cloud Run cold start delays trigger-update response | Cloud Scheduler marks job as failed | Cloud Scheduler retries on failure automatically; acceptable for this use case |
| Cloud Scheduler and Cloud Run in different regions | Latency / occasional timeout | Deploy both to `us-central1` |
| Supabase free tier connection limit (max 20 concurrent) | DB connection errors under load | Use PgBouncer via port 6543 transaction mode — keeps DB connections low regardless of container scale-out |
| 48-team Monte Carlo OOM on Cloud Run | Container crashes, prediction fails | Memory set to 1Gi; if still failing, vectorize group stage across all simulations using NumPy batch operations |
| 3rd-place FIFA bracket assignment matrix incomplete | Round of 32 seeding incorrect or crashes | Hardcode full matrix before implementation; add integration test asserting all 32 R32 slots filled with no duplicates |
| Group stage tiebreaker edge case (all stats equal) | Simulation crash or hang | Elo rating as final deterministic fallback — never undefined, never random |
| GCS model load fails on startup | Container crashes, Cloud Run retries | Wrap in try/except; fall back to Elo-only mode if model unavailable |
| Historical CSV has inconsistent team names | Elo initialization failure | Pre-built normalization dict, validated before init script runs |
| Monte Carlo non-determinism makes debugging hard | Hard to reproduce bugs | Accept `random_seed` parameter in simulation for debug mode |
| LR model trained on too little data | Noisy predictions | Validate against Elo baseline; disable ML layer if accuracy < Elo |
| football-data.org free tier becomes unavailable | No live updates | Cache last known state; degrade gracefully to static mode |
| $5 GCP credit exhausted unexpectedly | Service interruption | Set GCP billing alert at $4; 1Gi Cloud Run is still near-zero cost at this traffic level |

---

*GoalOracle — MIT License — Abdul Hayy Khan | [LinkedIn](https://www.linkedin.com/in/abdul-hayy-khan)*
