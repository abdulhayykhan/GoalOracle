# ⚽ GoalOracle

```
   ██████╗  ██████╗  █████╗ ██╗      ██████╗ ██████╗  █████╗  ██████╗██╗     ███████╗
  ██╔════╝ ██╔═══██╗██╔══██╗██║     ██╔═══██╗██╔══██╗██╔══██╗██╔════╝██║     ██╔════╝
  ██║  ███╗██║   ██║███████║██║     ██║   ██║██████╔╝███████║██║     ██║     █████╗
  ██║   ██║██║   ██║██╔══██║██║     ██║   ██║██╔══██╗██╔══██║██║     ██║     ██╔══╝
  ╚██████╔╝╚██████╔╝██║  ██║███████╗╚██████╔╝██║  ██║██║  ██║╚██████╗███████╗███████╗
   ╚═════╝  ╚═════╝ ╚═╝  ╚═╝╚══════╝ ╚═════╝ ╚═╝  ╚═╝╚═╝  ╚═╝ ╚═════╝╚══════╝╚══════╝
                      Real-Time FIFA World Cup 2026 Prediction Engine
```

![Python](https://img.shields.io/badge/Python-3.11%2B-3776AB?style=for-the-badge&logo=python&logoColor=white)
![FastAPI](https://img.shields.io/badge/FastAPI-0.111%2B-009688?style=for-the-badge&logo=fastapi&logoColor=white)
![Next.js](https://img.shields.io/badge/Next.js-14.2-000000?style=for-the-badge&logo=nextdotjs&logoColor=white)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)
![scikit-learn](https://img.shields.io/badge/scikit--learn-1.4%2B-F7931E?style=for-the-badge&logo=scikitlearn&logoColor=white)
![Tailwind CSS](https://img.shields.io/badge/TailwindCSS-3.4-38B2AC?style=for-the-badge&logo=tailwindcss&logoColor=white)

---

## 🔮 What is GoalOracle?

GoalOracle is a **real-time FIFA World Cup 2026 prediction platform** that fuses three layers of statistical intelligence — an Elo rating engine trained on over 49,000 historical international matches, a 48-team Monte Carlo tournament simulator running 10,000 bracket iterations per update cycle, and a logistic regression ML adjustment layer — to produce live-updating win probability distributions for all 48 competing nations.

Unlike static pre-tournament predictions that go stale after the opening match, GoalOracle is wired to the [football-data.org](https://football-data.org) API via a Cloud Scheduler job that fires every 10 minutes. Every time a group stage result or knockout result is confirmed, the Elo ratings for both teams update immediately, the 3rd-place qualifier standings recalculate, and 10,000 new simulations of the remaining bracket run — all within minutes of the match ending. The probabilities you see on the site are always current, not from yesterday.

The project is also designed for transparency. Every team's Elo rating is publicly visible, the Methodology page explains the exact formulas used (with the K-factor table, Poisson goal model, and ML blend weight), and the full source code is on GitHub. GoalOracle was built as a portfolio-grade showcase of full-stack + ML engineering skills, and every layer of the stack — async Python backend, SQLAlchemy schema, React frontend, Cloud Run deployment — reflects production-quality design decisions.

---

## 🌐 Live Demo

| Service | URL |
|---------|-----|
| Frontend (Vercel) | Coming soon |
| Backend API (Cloud Run) | Coming soon |
| API Health Check | Coming soon |

---

## ✨ Feature List

### 🧮 Elo Rating Engine
- Trained on **49,296 historical international matches** from 1872–2024 (Kaggle dataset)
- All 336 teams start at **1500 Elo** and converge to realistic ratings after 150+ years of match data
- Five-tier **K-factor table**: World Cup Final/SF (60) → World Cup other (50) → Continental Championship (45) → World Cup Qualifier (40) → Friendly (20)
- **Goal difference multiplier** amplifies K by 1.0x / 1.5x / 1.75x for 1 / 2 / 3+ goal margins
- Ratings persist to PostgreSQL; both teams' Elo before and after every match are recorded for full audit trail

### 🎲 Monte Carlo Simulation (48-Team Format)
- Simulates the full **2026 WC structure**: 12 groups × 4 teams → group stage → Top 2 per group + 8 best 3rd-place teams → Round of 32 → R16 → QF → SF → Final
- **Group stage** uses Poisson goal generation: `λ_a = 1.3 × exp((elo_a − elo_b) / 400)` — producing realistic score distributions, not just win/loss
- **Knockout stage** uses the pure Elo probability formula — no draws
- **3rd-place selection**: all 12 group third-place teams ranked by points → GD → GF → Elo; top 8 advance
- **Tiebreaker chain**: points → goal difference → goals scored → Elo rating (deterministic fallback, simulation never crashes on a tie)
- Output: 6 probability fields per team: `win_prob`, `final_prob`, `sf_prob`, `qf_prob`, `r16_prob`, `r32_prob`

### 🤖 ML Adjustment Layer
- **Logistic Regression** (scikit-learn) trained on historical World Cup matches
- 6 engineered features: `elo_diff`, `form_a`, `form_b`, `h2h_win_rate`, `stage_weight`, `days_rest_diff`
- **Blended** with Elo probability: `p_final = 0.6 × p_elo + 0.4 × p_ml` (configurable via `ELO_ML_BLEND_WEIGHT`)
- Validation gate: if ML does not beat pure Elo on held-out test set, blend weight drops to 0 (Elo only mode)
- Model serialized to `.joblib` and persisted in **Google Cloud Storage** — survives Cloud Run redeploys

### 📡 Live Update Pipeline
- **football-data.org API** polled every 10 minutes via Google Cloud Scheduler (`*/10 * * * *`)
- Uses `api_match_id` (unique integer from API) to deduplicate — never double-counts a match
- Team name normalization map handles API inconsistencies (`"Korea Republic"` → `"South Korea"`, `"USA"` → `"United States"`)
- Every API poll is logged to `api_poll_log` table with status code and number of new matches found

### 🏆 Bracket Visualization
- Main dashboard shows all **48 teams** ranked by tournament win probability
- Cards display current Elo rating, win probability %, and elimination status
- Probability bar chart built with **Recharts** — sorted descending by win probability
- Eliminated teams are visually marked

### 🥉 Third-Place Tracker
- Live leaderboard of all 12 groups' third-place teams
- Ranked by points → GD → GF → Elo
- **Qualifying cutoff highlighted at 8th position** — the 8 that advance to Round of 32
- `qualifies` boolean per team tracked live in `third_place_standings` table

### 📊 Predictions Page
- All teams with their latest Monte Carlo win probability snapshot
- Probability fields shown per stage (R32 → R16 → QF → SF → Final → Win)
- Recharts `BarChart` with custom styling

### 📋 Match History
- Every processed match result with home/away goals
- Elo delta (before → after) shown per team per match
- Paginated view with stage filter

### 🌍 WC 2026 Page
- Group stage tables: standings, points, GD, GF for all 12 groups (A–L)
- Live match schedule from the football-data.org API
- Filtered to WC 2026 teams only (`?wc_only=true` query param)

### 👥 All Teams Page
- All 336 teams that appear in the historical dataset
- Sorted by current Elo rating — shows who the system truly considers elite
- Searchable table via `TeamTable.tsx`

### 📈 Dashboard Cards + Elo Ticker
- Homepage hero with top contender card (highest win probability)
- Stat cards: total teams, matches processed, average Elo, highest Elo
- Horizontal probability bar for top 10 teams

---

## 🏗️ Architecture

```
┌─────────────────────────────────────────────────────────────────────┐
│                         GOOGLE CLOUD                                │
│                                                                     │
│  ┌──────────────┐    POST /api/admin/    ┌──────────────────────┐  │
│  │ Cloud        │    trigger-update      │   Cloud Run          │  │
│  │ Scheduler    ├───────────────────────►│   (FastAPI)          │  │
│  │ */10 * * * * │    every 10 minutes    │                      │  │
│  └──────────────┘                        │  ┌────────────────┐  │  │
│                                          │  │ football_api   │  │  │
│  ┌──────────────┐                        │  │ .py            │  │  │
│  │ Cloud        │◄── load model.joblib   │  └───────┬────────┘  │  │
│  │ Storage      │    on startup          │          │ fetch      │  │
│  │ (GCS)        │                        │          ▼            │  │
│  └──────────────┘                        │  ┌────────────────┐  │  │
│                                          │  │ pipeline.py    │  │  │
│  ┌──────────────┐                        │  │                │  │  │
│  │ Supabase     │◄── read/write          │  │ elo.py  ───┐   │  │  │
│  │ PostgreSQL   │    via PgBouncer       │  │ monte_carlo│   │  │  │
│  │ + PgBouncer  │    (port 6543)         │  │ .py ───────┘   │  │  │
│  └──────────────┘                        │  └───────┬────────┘  │  │
│                                          └──────────┼───────────┘  │
└─────────────────────────────────────────────────────┼───────────────┘
                                                       │ JSON
                                    ┌──────────────────▼──────────────┐
                                    │          Vercel                  │
                                    │       (Next.js 14)               │
                                    │                                  │
                                    │  / → Dashboard + Bracket         │
                                    │  /predictions → Win probs        │
                                    │  /third-place → R32 qualifier    │
                                    │  /matches → Match history        │
                                    │  /team/[id] → Team detail        │
                                    │  /wc → WC 2026 groups+schedule   │
                                    │  /all-teams → All 336 teams      │
                                    └──────────────────────────────────┘
                                                       ▲
                                                  Browser
                                              (User's device)

                              ┌────────────────────────────────────┐
                              │         football-data.org           │
                              │  GET /v4/competitions/WC/matches    │
                              │  (polled every 10 min by pipeline)  │
                              └────────────────────────────────────┘
```

---

## 🛠️ Tech Stack

### Backend

| Technology | Version | Role |
|------------|---------|------|
| Python | 3.11+ | Runtime |
| FastAPI | ≥ 0.111 | Web framework |
| Uvicorn | ≥ 0.29 | ASGI server |
| SQLAlchemy (asyncio) | ≥ 2.0 | ORM |
| asyncpg | ≥ 0.29 | PostgreSQL async driver |
| aiosqlite | latest | Local SQLite dev driver |
| Alembic | ≥ 1.13 | Database migrations |
| httpx | ≥ 0.27 | Async HTTP client (API polling) |
| pandas | ≥ 2.2 | CSV processing (init_elo.py) |
| NumPy | ≥ 1.26 | Poisson sampling in Monte Carlo |
| scikit-learn | ≥ 1.4 | Logistic regression ML layer |
| joblib | ≥ 1.4 | ML model serialization |
| google-cloud-storage | ≥ 2.16 | GCS model persistence |
| python-dotenv | ≥ 1.0 | Environment variable loading |
| pydantic-settings | ≥ 2.2 | Settings model with validation |

### Frontend

| Technology | Version | Role |
|------------|---------|------|
| Next.js | 14.2.35 | React framework (App Router) |
| React | ^18 | UI library |
| TypeScript | ^5 | Type safety |
| Tailwind CSS | ^3.4.1 | Utility-first styling |
| Recharts | ^3.8.1 | Data visualization charts |

### Infrastructure

| Service | Purpose | Tier |
|---------|---------|------|
| Google Cloud Run | FastAPI container hosting | Free (2M req/month) |
| Google Cloud Scheduler | 10-minute polling job | Free (3 jobs) |
| Google Cloud Storage | ML model persistence | ~$0.02/month |
| Google Artifact Registry | Docker image registry | Free tier |
| Supabase | PostgreSQL + PgBouncer | Free (500MB) |
| Vercel | Next.js frontend hosting | Free tier |

**Estimated monthly cost: < $0.05**

---

## ⚙️ How It Works

### 7a. Elo Rating System

GoalOracle implements the standard Elo rating formula adapted for international football:

```
Expected Score:  E_A = 1 / (1 + 10^((R_B − R_A) / 400))
New Rating:      R_A' = R_A + K × GD_multiplier × (S_A − E_A)
```

Where:
- `R_A`, `R_B` = current Elo ratings of Team A and Team B
- `S_A` = actual result from Team A's perspective (1 = win, 0.5 = draw, 0 = loss)
- `K` = match importance weight from the table below
- `GD_multiplier` = goal margin amplifier

**K-Factor Table:**

| Match Type | K-Factor |
|-----------|---------|
| FIFA World Cup — Final / Semi-Final | **60** |
| FIFA World Cup — all other rounds | **50** |
| Continental Championship | **45** |
| World Cup Qualifier | **40** |
| International Friendly | **20** |

**Goal Difference Multiplier:**

| Margin | Multiplier | Effect |
|--------|-----------|--------|
| 1 goal | 1.0× | Standard K-factor applies |
| 2 goals | 1.5× | 50% more rating movement |
| 3+ goals | 1.75× | 75% more — rewards dominant wins |

**Initialization:** `init_elo.py` processes all 49,296 rows in `dataset/results.csv` chronologically from 1872 to 2024. All teams start at 1500.0. The final converged ratings after 150+ years of match data become the starting Elo for the WC 2026 prediction engine.

The actual Elo update is implemented in [`backend/app/engine/elo.py`](backend/app/engine/elo.py) across five functions: `k_factor()`, `gd_multiplier()`, `expected_score()`, `new_elo()`, and `update_match_elos()`.

---

### 7b. Monte Carlo Simulation

The simulator implements the full **2026 FIFA World Cup format** — the first edition with 48 teams across 12 groups:

```
Phase 1 — Group Stage
  12 groups × 4 teams = 48 teams
  6 matches per group (round-robin, C(4,2))
  Advancement: Top 2 per group → 24 teams
               8 best 3rd-place teams → 8 more teams
               Total: 32 teams advance

Phase 2 — Knockout Rounds
  Round of 32 → Round of 16 → Quarter-Finals → Semi-Finals → Final
```

**Group Stage — Poisson Goal Generation:**

Each group stage match generates a realistic scoreline using Poisson-distributed goals:

```python
lambda_a = 1.3 × exp((elo_a − elo_b) / 400)
lambda_b = 1.3 × exp((elo_b − elo_a) / 400)
goals_a = np.random.poisson(lambda_a)
goals_b = np.random.poisson(lambda_b)
```

The base rate of 1.3 goals per team per match reflects historical WC group stage scoring. The Elo difference shifts the expected rate — a team 400 points ahead expects `1.3 × e = ~3.53` goals while the opponent expects `1.3 / e = ~0.48`.

**Knockout Stage — Elo Win Probability:**

```python
p_a = 1 / (1 + 10^((elo_b − elo_a) / 400))
winner = 'a' if random.random() < p_a else 'b'
```

No draws — knockout matches always produce one winner.

**3rd-Place Selection:**

After simulating all 12 groups, all 12 third-place teams are collected and ranked: `points → GD → GF → Elo`. The top 8 advance to Round of 32. This selection runs inside every one of the 10,000 iterations, so the output probabilities naturally reflect uncertainty about which borderline 3rd-place teams will qualify.

**Full simulation pipeline** in [`backend/app/engine/monte_carlo.py`](backend/app/engine/monte_carlo.py):
- `simulate_group_match()` — Poisson goal generation
- `simulate_knockout_match()` — Elo probability, no draws
- `compute_group_standings()` — full tiebreaker chain
- `select_best_third()` — top 8 from 12 third-place teams
- `simulate_tournament()` — one complete 48-team bracket iteration
- `run_simulations()` — aggregate n iterations into probability floats

---

### 7c. ML Layer

**Model:** Logistic Regression (scikit-learn `LogisticRegression`)

**Feature Vector (per match pair):**

| Feature | Description | Source |
|---------|------------|--------|
| `elo_diff` | Rating difference (Team A − Team B) | Elo engine |
| `form_a` | Points from last 5 international matches | Historical data |
| `form_b` | Points from last 5 international matches | Historical data |
| `h2h_win_rate` | Team A win rate in last 10 head-to-head matches | Historical data |
| `stage_weight` | Encoded tournament stage (0.2 → 1.0) | Bracket state |
| `days_rest_diff` | Difference in days since each team's last match | Match schedule |

**Blend formula:**

```python
p_final = (1 - ELO_ML_BLEND_WEIGHT) * p_elo + ELO_ML_BLEND_WEIGHT * p_ml
# Default: p_final = 0.6 * p_elo + 0.4 * p_ml
```

**Validation gate:** The model is evaluated on a held-out 20% test set (stratified by tournament year). If the ML model's accuracy does not exceed pure Elo baseline on this set, `ELO_ML_BLEND_WEIGHT` is forced to 0.0 — the system runs on Elo only and the ML layer has no effect on outputs. This is logged and documented.

**Model persistence:** The trained model is serialized to `model.joblib` via `scripts/train_ml.py` and uploaded to Google Cloud Storage. At FastAPI startup, `gcs.py` downloads it once into memory — it is not re-fetched per request. If the GCS load fails (model not yet trained), the backend degrades gracefully to Elo-only mode.

---

### 7d. Live Update Pipeline

The full pipeline is orchestrated in [`backend/app/services/pipeline.py`](backend/app/services/pipeline.py) via `run_pipeline()`:

```
Google Cloud Scheduler (*/10 * * * *)
    │
    │ POST /api/admin/trigger-update
    │ Authorization: Bearer {ADMIN_SECRET}
    ▼
FastAPI admin.py router
    │
    ▼
run_pipeline(db)
    │
    ├─► FootballDataClient.get_wc2026_matches()
    │       GET https://api.football-data.org/v4/competitions/WC/matches
    │       Headers: X-Auth-Token: {FOOTBALL_DATA_API_KEY}
    │
    ├─► Deduplicate via api_match_id
    │       SELECT * FROM matches WHERE api_match_id = ?
    │
    ├─► For each new FINISHED match:
    │       ├─ get_or_create_team() — upsert home + away teams
    │       ├─ update_match_elos() — compute new Elo ratings
    │       ├─ INSERT into matches table
    │       ├─ UPDATE teams.elo_rating
    │       └─ If group_stage: update_third_place_standings()
    │
    ├─► run_simulations(teams_dict, n=1000)
    │       — 1,000 Monte Carlo iterations (configurable)
    │       — returns win/final/sf/qf/r16/r32 probabilities per team
    │
    ├─► INSERT prediction_snapshots for all WC teams
    │
    └─► INSERT api_poll_log (status_code, new_matches_found)
```

The Cloud Scheduler fires regardless of match schedule — a flat 10-minute interval. When no new matches have finished, the pipeline fetches the API, finds no new `api_match_id` values, skips Elo updates and simulations, and logs a `new_matches=0` entry. This costs one API call per 10 minutes = 144 calls/day, well within football-data.org's free tier limit.

---

## 📁 Project Structure

```
GoalOracle/
│
├── GoalOracle_PRD.md              Product Requirements Document (v1.2)
├── GoalOracle_TRD.md              Technical Requirements Document
│
├── backend/                       FastAPI backend (Python 3.11+)
│   ├── app/
│   │   ├── main.py                FastAPI app init, CORS, router registration
│   │   ├── core/
│   │   │   ├── config.py          Pydantic-settings — loads all env vars
│   │   │   └── __init__.py
│   │   ├── engine/
│   │   │   ├── elo.py             Elo rating functions (5 public functions)
│   │   │   ├── monte_carlo.py     48-team Monte Carlo simulator (6 functions)
│   │   │   └── __init__.py
│   │   ├── models/
│   │   │   ├── db.py              SQLAlchemy async engine + session factory
│   │   │   ├── models.py          5 ORM models: Team, Match, ThirdPlaceStanding,
│   │   │   │                      PredictionSnapshot, ApiPollLog
│   │   │   └── __init__.py
│   │   ├── routers/
│   │   │   ├── admin.py           POST /api/admin/trigger-update (auth guarded)
│   │   │   ├── teams.py           GET /api/teams, GET /api/teams/{id}
│   │   │   ├── predictions.py     GET /api/predictions/current,
│   │   │   │                      GET /api/predictions/history/{team_id}
│   │   │   ├── matches.py         GET /api/matches
│   │   │   ├── bracket.py         GET /api/bracket, GET /api/bracket/dashboard
│   │   │   ├── third_place.py     GET /api/third-place
│   │   │   └── __init__.py
│   │   ├── services/
│   │   │   ├── football_api.py    FootballDataClient — API polling + parsing
│   │   │   └── pipeline.py        run_pipeline() — full update orchestration
│   │   └── ml/
│   │       └── __init__.py
│   ├── alembic/
│   │   ├── env.py                 Alembic async migration runner
│   │   └── versions/
│   │       └── 9d2638db3740_initial_schema.py    Initial DB migration
│   ├── data/
│   │   └── wc2026_teams.json      48 official WC 2026 team names (JSON array)
│   ├── scripts/
│   │   ├── init_elo.py            One-time historical Elo seeding from CSV
│   │   └── train_ml.py            Train logistic regression + upload to GCS
│   ├── tests/
│   │   ├── test_elo.py            Unit tests for all 5 elo.py functions
│   │   ├── test_monte_carlo.py    Unit + integration tests for simulator
│   │   ├── test_pipeline.py       Integration test for run_pipeline()
│   │   ├── test_api.py            API endpoint response schema tests
│   │   └── __init__.py
│   ├── .env                       Local dev env vars (gitignored)
│   ├── .env.example               Template for all required env vars
│   └── requirements.txt           All Python dependencies with versions
│
├── frontend/                      Next.js 14 frontend (TypeScript)
│   ├── app/
│   │   ├── layout.tsx             Root layout: ThemeProvider, Navbar, anti-flash script
│   │   ├── globals.css            Design system: colors, dark/light mode CSS vars
│   │   ├── page.tsx               Homepage: dashboard cards + top predictions
│   │   ├── predictions/
│   │   │   └── page.tsx           All-team win probability table with bar charts
│   │   ├── third-place/
│   │   │   └── page.tsx           3rd-place qualifier leaderboard (12 → 8)
│   │   ├── matches/
│   │   │   └── page.tsx           Match history log with Elo deltas
│   │   ├── team/
│   │   │   └── [id]/page.tsx      Team detail: Elo, probabilities, match history
│   │   ├── wc/
│   │   │   └── page.tsx           WC 2026 groups + schedule (football-data.org)
│   │   └── all-teams/
│   │       └── page.tsx           All 336 historical teams ranked by Elo
│   ├── components/
│   │   ├── Navbar.tsx             Top nav: logo, links, theme toggle
│   │   ├── TeamCard.tsx           Team summary card with Elo + probability
│   │   ├── TeamTable.tsx          Sortable/searchable team table component
│   │   ├── ProbabilityChart.tsx   Recharts bar chart for win probabilities
│   │   ├── EloCharts.tsx          Historical Elo line chart (Recharts)
│   │   ├── ThemeProvider.tsx      React context: dark/light theme state
│   │   └── ThemeToggle.tsx        Navbar pill button: 🌙 Night / 🌤️ Day
│   ├── lib/
│   │   └── api.ts                 API client: 8 typed fetch functions
│   ├── public/
│   │   └── favicon.svg            Football SVG icon (dark pentagon patches)
│   ├── .env.local                 Local frontend env (gitignored)
│   ├── .env.example               NEXT_PUBLIC_API_URL template
│   ├── tailwind.config.ts         Tailwind config with custom color safelist
│   ├── tsconfig.json              TypeScript config
│   └── package.json               Dependencies: Next.js 14.2.35, Recharts 3.8.1
│
├── dataset/                       Kaggle dataset (gitignored — too large)
│   ├── results.csv                49,296 international match results (1872–2024)
│   ├── goalscorers.csv            Individual goalscorer records
│   ├── shootouts.csv              Penalty shootout results
│   └── former_names.csv           Historical country name changes
│
└── .gitignore                     Excludes: dataset/, .venv/, .env, .next/, node_modules/
```

---

## 🚀 Local Setup

### Prerequisites

- Python 3.11+
- Node.js 18+
- Git

### Step 1 — Clone the Repository

```bash
git clone https://github.com/abdulhayykhan/GoalOracle.git
cd GoalOracle
```

### Step 2 — Download the Dataset

The Kaggle dataset (~7MB) is excluded from the repository. Download it before running `init_elo.py`:

```bash
# Install Kaggle CLI if you don't have it
pip install kaggle

# Download (requires Kaggle API key at ~/.kaggle/kaggle.json)
kaggle datasets download -d martj42/international-football-results-from-1872-to-2017 \
  --path dataset/ --unzip

# Verify the file exists
ls dataset/results.csv
```

Alternatively, download manually from:
[https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017)

Place `results.csv`, `goalscorers.csv`, `shootouts.csv`, and `former_names.csv` in the `dataset/` folder.

### Step 3 — Backend Setup

```bash
cd backend

# Create virtual environment
python -m venv .venv

# Activate (Windows)
.venv\Scripts\activate

# Activate (macOS/Linux)
source .venv/bin/activate

# Install dependencies
pip install -r requirements.txt

# Copy and configure environment
copy .env.example .env   # Windows
cp .env.example .env     # macOS/Linux
```

Edit `backend/.env` with your values:

```env
DATABASE_URL=sqlite+aiosqlite:///./dev.db
FOOTBALL_DATA_API_KEY=your_football_data_key_here
ADMIN_SECRET=any_local_secret
GCS_BUCKET_NAME=goaloracle-models
GCS_MODEL_PATH=models/lr_model.joblib
GOOGLE_CLOUD_PROJECT=your_project_id
MONTE_CARLO_ITERATIONS=10000
ELO_ML_BLEND_WEIGHT=0.4
```

> **Note:** For local development, `DATABASE_URL=sqlite+aiosqlite:///./dev.db` requires no external database. PostgreSQL is only needed for production (Cloud Run + Supabase).

### Step 4 — Initialize the Database

```bash
# From backend/ directory
alembic upgrade head
```

### Step 5 — Seed Historical Elo Ratings

This processes all 49,296 matches chronologically and takes ~2–5 minutes:

```bash
# From backend/ directory
.venv\Scripts\python scripts/init_elo.py
```

You will see progress output every 5,000 rows:
```
Reading ..\dataset\results.csv ...
Loaded 49,296 rows from CSV. Processing ...
  Processed 5,000 matches ...
  Processed 10,000 matches ...
  ...
Syncing final Elo ratings to teams table ...

Seeding complete. Teams: 336, Matches: 49,296
```

### Step 6 — Start the Backend

```bash
# From backend/ directory
python -m uvicorn app.main:app --host 0.0.0.0 --port 8000 --reload
```

Verify it's running:
```bash
curl http://localhost:8000/api/health
# {"status": "ok"}
```

### Step 7 — Frontend Setup

```bash
cd frontend

# Install dependencies
npm install

# Copy environment file
copy .env.example .env.local   # Windows
cp .env.example .env.local     # macOS/Linux
```

Edit `frontend/.env.local`:
```env
NEXT_PUBLIC_API_URL=http://127.0.0.1:8000
```

### Step 8 — Start the Frontend

```bash
npm run dev
```

Open [http://localhost:3000](http://localhost:3000) — you should see the GoalOracle dashboard.

---

## 📡 API Reference

All endpoints return JSON. The API is served at `http://localhost:8000` locally and at the Cloud Run URL in production.

### `GET /api/health`

Health check endpoint.

**Response:**
```json
{ "status": "ok" }
```

---

### `GET /api/teams`

Returns all teams ordered by Elo rating descending.

**Query Parameters:**

| Parameter | Type | Default | Description |
|-----------|------|---------|-------------|
| `wc_only` | bool | `false` | Filter to WC 2026 48 teams only |

**Example:** `GET /api/teams?wc_only=true`

**Response:**
```json
[
  {
    "id": 1,
    "name": "Argentina",
    "code": "ARG",
    "group_name": "A",
    "elo_rating": 2156.4,
    "is_eliminated": false,
    "is_third_place_qualifier": false
  },
  ...
]
```

---

### `GET /api/teams/{team_id}`

Returns a single team with its latest Monte Carlo prediction snapshot.

**Response:**
```json
{
  "id": 1,
  "name": "Argentina",
  "code": "ARG",
  "group_name": "A",
  "elo_rating": 2156.4,
  "is_eliminated": false,
  "win_probability": 0.183,
  "final_probability": 0.341,
  "sf_probability": 0.512,
  "qf_probability": 0.671,
  "r16_probability": 0.824,
  "r32_probability": 0.991
}
```

---

### `GET /api/predictions/current`

Latest prediction snapshot for all teams.

**Response:**
```json
[
  {
    "team_id": 1,
    "team_name": "Argentina",
    "win_probability": 0.183,
    "final_probability": 0.341,
    "sf_probability": 0.512,
    "qf_probability": 0.671,
    "r16_probability": 0.824,
    "r32_probability": 0.991,
    "snapshot_at": "2026-06-14T10:30:00Z"
  },
  ...
]
```

---

### `GET /api/predictions/history/{team_id}`

Time-series of win probability snapshots for one team (for the probability timeline chart).

**Response:**
```json
[
  { "snapshot_at": "2026-06-14T10:30:00Z", "win_probability": 0.183 },
  { "snapshot_at": "2026-06-14T10:20:00Z", "win_probability": 0.191 },
  ...
]
```

---

### `GET /api/bracket`

Full bracket state with team Elo ratings.

**Response:**
```json
{
  "teams": [
    { "id": 1, "name": "Argentina", "elo_rating": 2156.4, "group_name": "A" },
    ...
  ]
}
```

---

### `GET /api/bracket/dashboard`

Dashboard data: top contender, stat summary, top 10 teams with win probabilities.

**Response:**
```json
{
  "top_contender": { "name": "Argentina", "win_probability": 0.183, "elo_rating": 2156.4 },
  "stats": { "total_teams": 48, "matches_processed": 64, "avg_elo": 1634.2 },
  "top10": [...]
}
```

---

### `GET /api/third-place`

Live third-place leaderboard (12 teams ranked, qualifying cutoff at 8th).

**Response:**
```json
[
  {
    "team_id": 12,
    "team_name": "Morocco",
    "points": 4,
    "goals_for": 5,
    "goals_against": 2,
    "qualifies": true,
    "rank": 1
  },
  ...
]
```

---

### `GET /api/matches`

All processed match results with Elo deltas.

**Query Parameters:**

| Parameter | Type | Description |
|-----------|------|-------------|
| `limit` | int | Max results (default 100) |
| `offset` | int | Pagination offset |

**Response:**
```json
[
  {
    "id": 1,
    "home_team": "Argentina",
    "away_team": "Canada",
    "home_goals": 3,
    "away_goals": 0,
    "stage": "group_stage",
    "match_date": "2026-06-11T18:00:00Z",
    "home_elo_before": 2156.4,
    "home_elo_after": 2164.7,
    "away_elo_before": 1756.2,
    "away_elo_after": 1747.9
  },
  ...
]
```

---

### `POST /api/admin/trigger-update`

Manually trigger the full prediction pipeline (also called by Cloud Scheduler every 10 minutes).

**Authentication:** `Authorization: Bearer {ADMIN_SECRET}` header required.

**Response (success):**
```json
{ "status": "ok", "result": { "new_matches": 3, "snapshot_written": true } }
```

**Response (no new matches):**
```json
{ "status": "ok", "result": { "new_matches": 0, "snapshot_written": false } }
```

---

## ☁️ Deployment

### Backend — Google Cloud Run

#### 1. Authenticate and configure GCP

```bash
gcloud auth login
gcloud config set project YOUR_PROJECT_ID
```

#### 2. Create Artifact Registry repository (one-time)

```bash
gcloud artifacts repositories create goaloracle \
  --repository-format=docker \
  --location=us-central1
```

#### 3. Build and push Docker image

```bash
cd backend
gcloud builds submit --tag gcr.io/YOUR_PROJECT_ID/goaloracle-api
```

#### 4. Deploy to Cloud Run

```bash
gcloud run deploy goaloracle-api \
  --image gcr.io/YOUR_PROJECT_ID/goaloracle-api \
  --platform managed \
  --region us-central1 \
  --allow-unauthenticated \
  --memory 1Gi \
  --timeout 300 \
  --set-env-vars DATABASE_URL="postgresql+asyncpg://postgres:PASSWORD@db.REF.supabase.co:6543/postgres?pgbouncer=true",\
FOOTBALL_DATA_API_KEY="YOUR_KEY",\
ADMIN_SECRET="YOUR_SECRET",\
GCS_BUCKET_NAME="goaloracle-models",\
GCS_MODEL_PATH="models/lr_model.joblib",\
GOOGLE_CLOUD_PROJECT="YOUR_PROJECT_ID",\
MONTE_CARLO_ITERATIONS="10000",\
ELO_ML_BLEND_WEIGHT="0.4"
```

> **⚠️ Critical:** Memory must be set to **1Gi minimum**. The 48-team Monte Carlo simulation (10,000 iterations) will OOM on 512Mi.

#### 5. Run database migrations (one-time, from local machine against Supabase direct connection port 5432)

```bash
DATABASE_URL="postgresql+asyncpg://postgres:PASSWORD@db.REF.supabase.co:5432/postgres" \
  alembic upgrade head
```

#### 6. Seed Elo ratings (one-time)

```bash
python scripts/init_elo.py
```

#### 7. Train ML model and upload to GCS (one-time)

```bash
gsutil mb -l us-central1 gs://goaloracle-models
python scripts/train_ml.py
```

#### 8. Create Cloud Scheduler job

```bash
# Get Cloud Run URL
CLOUD_RUN_URL=$(gcloud run services describe goaloracle-api \
  --region us-central1 --format 'value(status.url)')

# Create 10-minute polling job
gcloud scheduler jobs create http goaloracle-poll \
  --schedule="*/10 * * * *" \
  --uri="${CLOUD_RUN_URL}/api/admin/trigger-update" \
  --message-body="{}" \
  --headers="Content-Type=application/json,Authorization=Bearer YOUR_ADMIN_SECRET" \
  --time-zone="UTC" \
  --location="us-central1"
```

#### 9. Trigger first prediction run

```bash
curl -X POST "${CLOUD_RUN_URL}/api/admin/trigger-update" \
  -H "Authorization: Bearer YOUR_ADMIN_SECRET"
```

---

### Frontend — Vercel

```bash
cd frontend

# Install Vercel CLI
npm install -g vercel

# Deploy
vercel deploy --prod
```

In the Vercel dashboard, set the environment variable:
```
NEXT_PUBLIC_API_URL=https://goaloracle-api-xxxx.run.app
```

---

## 🔐 Environment Variables

### Backend (`backend/.env`)

| Variable | Required | Example | Description |
|----------|----------|---------|-------------|
| `DATABASE_URL` | ✅ | `sqlite+aiosqlite:///./dev.db` | SQLAlchemy async connection URL. Use `sqlite+aiosqlite` locally, `postgresql+asyncpg` in prod with PgBouncer port 6543 |
| `FOOTBALL_DATA_API_KEY` | ✅ | `58d8fcb3f96d4d93a...` | football-data.org API key (free tier at football-data.org) |
| `ADMIN_SECRET` | ✅ | `dev_secret_placeholder` | Shared secret between Cloud Scheduler POST and the `/trigger-update` endpoint |
| `GCS_BUCKET_NAME` | ✅ | `goaloracle-models` | GCS bucket name for ML model storage |
| `GCS_MODEL_PATH` | ✅ | `models/lr_model.joblib` | Path within the bucket for the serialized model |
| `GOOGLE_CLOUD_PROJECT` | ✅ | `my-gcp-project-id` | GCP project ID for Cloud Storage auth |
| `MONTE_CARLO_ITERATIONS` | ❌ | `10000` | Number of simulation iterations per update (default: 10000) |
| `ELO_ML_BLEND_WEIGHT` | ❌ | `0.4` | Fraction of ML probability in final blend (0.0 = Elo only, 0.4 = 40% ML) |

### Frontend (`frontend/.env.local`)

| Variable | Required | Example | Description |
|----------|----------|---------|-------------|
| `NEXT_PUBLIC_API_URL` | ✅ | `http://127.0.0.1:8000` | Base URL of the FastAPI backend. No trailing slash. |

---

## 📊 Dataset

The historical match data comes from the **International Football Results 1872–2024** dataset on Kaggle.

**Source:** [kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017)
**License:** Public Domain / CC0

| Metric | Value |
|--------|-------|
| Total matches | **49,296** |
| Unique national teams | **336** |
| Date range | 1872-11-30 to 2024-06-06 |
| File size | 3.7 MB (`results.csv`) |

**Files:**

| File | Description |
|------|-------------|
| `results.csv` | One row per match: date, home_team, away_team, home_score, away_score, tournament, city, country, neutral |
| `goalscorers.csv` | Individual goal events with scorer name and minute |
| `shootouts.csv` | Penalty shootout results for matches that went to penalties |
| `former_names.csv` | Historical country name changes (e.g., Soviet Union → Russia) |

See [`dataset/README.md`](dataset/README.md) for full column documentation and data quality notes.

---

## 🤝 Contributing

Contributions are welcome! Please follow these steps:

1. Fork the repository
2. Create a feature branch: `git checkout -b feat/your-feature-name`
3. Make your changes with tests
4. Run tests: `cd backend && .venv/Scripts/python -m pytest tests/ -v`
5. Commit: `git commit -m "feat: description of your change"`
6. Push and open a Pull Request

**Code style:**
- Python: follow PEP 8, use type hints everywhere
- TypeScript: strict mode, no `any` unless necessary
- Commit messages: use [Conventional Commits](https://www.conventionalcommits.org/)

---

## 📄 License

This project is open-source and available for educational and commercial use under the MIT License.

---

**Made with ❤️ by [Abdul Hayy Khan](https://www.linkedin.com/in/abdulhayykhan/)**
