# 📊 GoalOracle Dataset

![Source](https://img.shields.io/badge/Source-Kaggle-20BEFF?style=for-the-badge&logo=kaggle&logoColor=white)
![Matches](https://img.shields.io/badge/Matches-49%2C296-brightgreen?style=for-the-badge)
![Teams](https://img.shields.io/badge/Teams-336-blue?style=for-the-badge)
![Date Range](https://img.shields.io/badge/1872–2024-historical-orange?style=for-the-badge)
![License](https://img.shields.io/badge/License-MIT-green?style=for-the-badge)

This directory contains the historical international football match dataset used to initialize Elo ratings for the GoalOracle prediction engine. It is **gitignored** by default due to file size — see [How to Download](#-how-to-download) below.

---

## 📥 Source

| Field | Value |
|-------|-------|
| **Dataset name** | International Football Results from 1872 to 2024 |
| **Platform** | Kaggle |
| **URL** | [kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017) |
| **Author / Maintainer** | Mart Jürisoo (`@martj42`) |
| **License** | Public Domain (CC0) |
| **Last updated** | June 2024 |

The dataset has been continuously maintained since its creation and covers every international men's national team fixture — friendlies, qualifiers, continental championships, and FIFA World Cup matches — from the first recorded international match (Scotland 0–0 England, November 30 1872) through June 2024.

---

## 📁 Files

| File | Size | Rows | Description |
|------|------|------|-------------|
| `results.csv` | 3.7 MB | 49,296 | **Primary file** — one row per match with final score |
| `goalscorers.csv` | 3.2 MB | ~110,000 | Individual goal events: scorer name, minute, match reference |
| `shootouts.csv` | 28 KB | ~600 | Penalty shootout outcomes for matches that went to spot kicks |
| `former_names.csv` | 1.7 KB | ~40 | Historical country name changes for identity resolution |

---

## 📋 Column Documentation — `results.csv`

This is the only file consumed by GoalOracle's Elo engine. All other files are included for completeness and potential future use.

| Column | Type | Example | Description |
|--------|------|---------|-------------|
| `date` | string | `"1872-11-30"` | Match date in `YYYY-MM-DD` format |
| `home_team` | string | `"Scotland"` | Home team name as maintained by the dataset |
| `away_team` | string | `"England"` | Away team name |
| `home_score` | integer | `0` | Goals scored by the home team (full time, excluding shootouts) |
| `away_score` | integer | `0` | Goals scored by the away team |
| `tournament` | string | `"Friendly"` | Tournament / competition name. Used for K-factor lookup |
| `city` | string | `"Glasgow"` | City where the match was played |
| `country` | string | `"Scotland"` | Country where the match was played |
| `neutral` | boolean | `false` | `True` if the match was played at a neutral venue |

**Key column notes:**

- **`tournament`**: This is the raw string used by `init_elo.py` to determine K-factor. Values seen in the dataset include `"FIFA World Cup"`, `"World Cup qualification"` / `"UEFA World Cup qualification"`, `"UEFA Euro"`, `"Copa América"`, `"Friendly"`, and many more. The K-factor logic in `elo.py` normalizes these via substring matching (`"qualifier" in mt.lower()` catches all qualifier variants).

- **`home_score` / `away_score`**: Always the full-time score. Penalty shootout outcomes are in `shootouts.csv`, not here. GoalOracle treats the full-time result as the canonical outcome for Elo purposes.

- **`neutral`**: Stored in the dataset but not currently used in the Elo calculation. Future enhancement could apply a home-advantage modifier when `neutral=False`.

---

## 📊 Dataset Statistics

| Metric | Value |
|--------|-------|
| Total matches | **49,296** |
| Unique national teams | **336** |
| First match | 1872-11-30 (Scotland vs England) |
| Last match (in dataset) | 2024-06-06 |
| Earliest World Cup match | 1930 (Uruguay, first FIFA World Cup) |
| Total FIFA World Cup matches | ~964 |
| World Cup matches with K=60 (Final/SF) | ~44 |
| Friendlies (K=20) | ~28,000+ |
| World Cup qualifiers (K=40) | ~14,000+ |

---

## ⚙️ How the Dataset Is Used in GoalOracle

The dataset feeds `backend/scripts/init_elo.py` — a one-time seeding script that runs before the first deployment.

### Processing Pipeline

```
dataset/results.csv
        │
        ▼
init_elo.py
        │
        ├─ 1. Load all 49,296 rows into memory
        │
        ├─ 2. Sort chronologically by 'date' field
        │
        ├─ 3. For each row (in order, 1872 → 2024):
        │      a. Parse home_team, away_team, home_score, away_score, tournament
        │      b. get_or_create_team() — upsert team into DB, start at Elo 1500.0
        │      c. Retrieve current Elo from in-memory elo_map (avoids per-row DB reads)
        │      d. k_factor(tournament, "group_stage") — determine K weight
        │      e. gd_multiplier(abs(home_score - away_score)) — goal difference amplifier
        │      f. update_match_elos() — compute new Elo for both teams
        │      g. Update elo_map with new ratings
        │      h. Queue Match record for DB insertion
        │      i. Commit in batches of 1,000 rows (performance optimization)
        │
        ├─ 4. After all rows:
        │      Sync final elo_map values → teams.elo_rating in DB
        │
        └─ 5. Done. DB now contains:
               - 336 teams with their post-2024 Elo ratings
               - 49,296 Match records with Elo before/after per match
```

### In-Memory Performance Optimization

`init_elo.py` maintains two in-memory dictionaries to avoid per-row database reads:

```python
elo_map:     dict[str, float]  # team_name → current Elo (updated after every match)
team_id_map: dict[str, int]    # team_name → DB primary key (filled after first upsert)
```

This means each of the 49,296 rows triggers at most 2 DB writes (Match insert, team upsert if new) — the Elo lookup for both teams is always in-memory. Full seed completes in ~2–5 minutes on a modern laptop.

### What Happens After Seeding

Once the DB is seeded, the Elo ratings reflect 150+ years of international football results. Argentina, France, Brazil, and Spain will emerge near the top; teams with few or recent matches cluster near 1500. These ratings become the **starting point** for WC 2026 predictions — as actual tournament matches arrive via the football-data.org API, `pipeline.py` updates Elo ratings live from this converged baseline.

---

## ⚠️ Data Quality Notes

### Known Issues

| Issue | Impact | Handling |
|-------|--------|---------|
| **Team name variations** | The dataset uses the team name as it was known at the time. "West Germany" and "Germany" are separate entries. "Soviet Union" and "Russia" are separate entries. | `former_names.csv` provides the mapping. GoalOracle tracks these as separate teams for now; they share no Elo history across name changes. |
| **Missing scores** | A small number of rows (~handful) have blank or invalid `home_score`/`away_score` values. | `init_elo.py` wraps score parsing in `try/except (ValueError, KeyError)` and skips rows with invalid scores entirely. |
| **Neutral venue** | The `neutral` column is present but not factored into Elo. Home advantage is not modelled in v1. | Noted as a v2 enhancement. All matches treated identically regardless of venue. |
| **Penalty shootout outcomes** | `results.csv` scores reflect only 90-minute results. A 0–0 draw that was won 5–3 on penalties still shows as 0–0. | Shootout outcomes don't affect Elo in GoalOracle (intentional — shootouts have high variance and weak signal). |
| **Stage metadata absent** | The Kaggle dataset has no stage column (Group Stage / R16 / Final). | `init_elo.py` passes `stage="group_stage"` for all historical matches — this slightly underweights Final/SF K-factors from pre-2026 data, but the effect is minimal given the 49k+ match corpus. |

---

## ⬇️ How to Download

### Option A — Kaggle CLI (Recommended)

```bash
# 1. Install Kaggle CLI
pip install kaggle

# 2. Place your Kaggle API key at ~/.kaggle/kaggle.json
#    (Download from: kaggle.com → Account → API → Create New Token)

# 3. Download and unzip directly into the dataset/ directory
kaggle datasets download \
  -d martj42/international-football-results-from-1872-to-2017 \
  --path dataset/ \
  --unzip

# 4. Verify files are present
ls dataset/
# former_names.csv  goalscorers.csv  results.csv  shootouts.csv
```

### Option B — Manual Download

1. Visit [kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017](https://www.kaggle.com/datasets/martj42/international-football-results-from-1872-to-2017)
2. Click **Download** (ZIP, ~7MB)
3. Extract into this `dataset/` directory
4. Confirm `dataset/results.csv` exists before running `init_elo.py`

---

## 📄 License

This project is open-source and available for educational and commercial use under the MIT License.

The dataset itself is published under the **CC0 Public Domain** license by its author. No attribution is required for the data, but crediting Mart Jürisoo (`@martj42`) on Kaggle is appreciated.

---

**Made with ❤️ by [Abdul Hayy Khan](https://www.linkedin.com/in/abdulhayykhan/)**
