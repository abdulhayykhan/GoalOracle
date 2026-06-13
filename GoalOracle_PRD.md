# GoalOracle — Product Requirements Document (PRD)

**Version:** 1.2  
**Date:** June 2026  
**Author:** Abdul Hayy Khan  
**Status:** Draft  
**Changelog:**
- v1.1 — Deployment updated from Railway to Google Cloud Run + Supabase
- v1.2 — Tournament structure corrected: 32 teams → 48 teams, 8 groups → 12 groups, Round of 16 → Round of 32 added; polling interval updated to 10 minutes flat; timeline extended

---

## 1. Overview

### 1.1 Product Summary

GoalOracle is a real-time FIFA World Cup 2026 tournament prediction platform that combines Elo rating systems, Monte Carlo simulation, and a logistic regression ML layer to generate live-updating win probability distributions for all 48 competing nations. As matches are played, predictions update automatically — giving users a dynamic view of how the tournament evolves in real time.

### 1.2 Problem Statement

Existing World Cup predictors are static — they run once before the tournament and never update. They also lack transparency: users get a number with no explanation of why a team is favored. GoalOracle solves both problems by updating predictions after every match result and exposing the reasoning behind every probability.

### 1.3 Goals

- Build a fully automated prediction pipeline that updates after every match
- Provide interpretable, explainable win probabilities — not black-box outputs
- Present predictions through a clean, interactive bracket visualization supporting the new 48-team format
- Serve as a portfolio-grade project demonstrating full-stack + ML engineering skills

### 1.4 Non-Goals

- This is not a betting tool and will not suggest wagers
- Player-level statistics are out of scope for v1
- Live match streaming or score tracking is out of scope — only final results are consumed
- Mobile app is out of scope for v1

---

## 2. Tournament Format Reference (2026)

The 2026 FIFA World Cup uses an expanded format. All product and technical decisions must reflect this structure.

| Stage | Teams | Format |
|-------|-------|--------|
| Group Stage | 48 teams in 12 groups of 4 | Round-robin within each group |
| Group Stage Advancement | 24 + 8 = 32 teams advance | Top 2 per group (24) + 8 best 3rd-place teams |
| Round of 32 | 32 teams | Single-elimination |
| Round of 16 | 16 teams | Single-elimination |
| Quarter-Finals | 8 teams | Single-elimination |
| Semi-Finals | 4 teams | Single-elimination |
| Final | 2 teams | Single match |

**Critical note on 3rd-place advancement:** The 8 best 3rd-place teams are selected by points, then goal difference, then goals scored across all 12 groups. Their bracket placement in the Round of 32 follows a FIFA-predetermined assignment matrix based on which groups they came from. This matrix must be hardcoded into the Monte Carlo simulation logic.

---

## 3. Target Users

| User Type | Description |
|-----------|-------------|
| Football Fans | Want to track how tournament predictions shift as matches unfold |
| Recruiters / Interviewers | Reviewing GoalOracle as a portfolio project |
| Developer Community | Interested in the technical architecture and ML methodology |

---

## 4. Core Features

### 4.1 Feature List

| ID | Feature | Priority | Description |
|----|---------|----------|-------------|
| F01 | Elo Rating Engine | P0 | Calculate and maintain Elo ratings for all 48 teams based on historical international match data |
| F02 | Monte Carlo Simulation | P0 | Simulate 10,000+ tournament brackets to generate win probability distributions across all 7 stages |
| F03 | ML Adjustment Layer | P1 | Logistic regression layer that adjusts Elo-based predictions using recent form, head-to-head, and tournament stage |
| F04 | Live Match Ingestion | P0 | Poll football-data.org API every 10 minutes, update Elo ratings, re-run simulations on new results |
| F05 | Bracket Visualization | P0 | Interactive bracket UI showing all 7 stages with each team's current win probability |
| F06 | 3rd-Place Tracker | P0 | Live leaderboard of all 12 groups' 3rd-place teams ranked by points/GD to show which 8 advance |
| F07 | Probability Timeline | P1 | Show how each team's tournament win probability has changed over time as matches resolved |
| F08 | Team Detail Page | P2 | Per-team view showing current Elo, recent form, upcoming fixtures, win probability breakdown by stage |
| F09 | Match History Log | P2 | Log of all processed match results with Elo delta shown per result |

### 4.2 Core User Flows

**Flow 1: Visitor views current predictions**
1. User opens GoalOracle homepage
2. Sees live bracket with current win probabilities per team
3. Can hover/click any team to see probability breakdown by stage
4. Can toggle between "Tournament Winner", "Reach Final", and "Advance from Groups" views

**Flow 2: Match result triggers update**
1. Cloud Scheduler triggers `/api/admin/trigger-update` every 10 minutes
2. New result detected → Elo ratings updated for both teams
3. 3rd-place advancement list recalculated if still in group stage
4. Monte Carlo simulation re-runs (10,000 iterations)
5. ML layer re-scores adjusted features
6. New probabilities written to database
7. Frontend reflects updated values within minutes of match completion

**Flow 3: User tracks 3rd-place qualification**
1. User opens GoalOracle during group stage
2. Sees live leaderboard of all 12 third-place teams ranked by points
3. Current qualifying cutoff line is highlighted (8th position)
4. Probabilities shown for each 3rd-place team making the cut

**Flow 4: User explores team history**
1. User clicks a specific team (e.g., Argentina)
2. Sees current Elo rating, recent 5 match form, all group stage results
3. Sees probability chart showing how their win chance evolved through the tournament

---

## 5. Functional Requirements

### 5.1 Prediction Engine

- Elo ratings must be initialized from historical international match data (1872–2024)
- World Cup matches must carry higher K-factor weight than friendlies
- Monte Carlo must simulate at minimum 10,000 full tournament brackets per update cycle
- Simulation must correctly implement the 3rd-place advancement selection and FIFA bracket assignment matrix for Round of 32 seeding
- Tiebreaker resolution order: points → goal difference → goals scored → head-to-head → if still tied, higher Elo (deterministic fallback, no crash)
- Probabilities must always sum to 100% across all remaining teams
- ML layer must output a probability adjustment, not replace Elo entirely

### 5.2 Data Ingestion

- System must poll for new match results every 10 minutes (flat interval, no schedule-awareness logic)
- On detection of new result, full prediction pipeline must re-run within 5 minutes
- All raw results and computed Elo changes must be persisted to database

### 5.3 Frontend

- Bracket must visually reflect current tournament stage (Group Stage / R32 / R16 / QF / SF / Final)
- Teams eliminated must be clearly marked as such
- 3rd-place tracker must be visible during group stage with qualifying cutoff line at 8th position
- Probabilities must display to one decimal place (e.g., 14.3%)
- Page must load in under 3 seconds on standard connection

### 5.4 Transparency

- Every team's Elo rating must be publicly visible
- The methodology page must explain Elo, Monte Carlo, 3rd-place selection logic, and the ML layer in plain language
- Source code must be publicly available on GitHub

---

## 6. Non-Functional Requirements

| Requirement | Target |
|-------------|--------|
| Prediction update latency | < 5 minutes after match result available via API |
| Monte Carlo simulation time | < 60 seconds for 10,000 iterations (48-team bracket is larger) |
| Frontend load time | < 3 seconds |
| API uptime | Best-effort (free tier hosting acceptable) |
| Data accuracy | Match results must match official FIFA records |
| Memory (Cloud Run) | 1Gi minimum — 48-team simulation is more memory-intensive |

---

## 7. Out of Scope (v1)

- User accounts or personalization
- Push notifications for prediction updates
- In-play / live match predictions (only post-match updates)
- Predictions for qualification stage (tournament only)
- Multi-tournament support (only FIFA World Cup 2026)

---

## 8. Success Metrics

| Metric | Definition |
|--------|-----------|
| Prediction Accuracy | % of match outcomes correctly predicted (W/D/L) vs. actual results |
| Bracket Accuracy | How close final probability rankings matched actual tournament finishing order |
| 3rd-Place Accuracy | % of correct 3rd-place qualifiers predicted before group stage ends |
| Update Reliability | % of match results successfully ingested and processed within 5 minutes |
| Portfolio Signal | GitHub stars, recruiter engagement, interview conversations generated |

---

## 9. Risks & Mitigations

| Risk | Likelihood | Mitigation |
|------|-----------|------------|
| football-data.org API rate limits exceeded | Low | 10-minute flat polling = 144 requests/day, well within free tier limits |
| Team name inconsistencies between datasets | High | Build name normalization mapping at data ingestion layer |
| ML layer degrades accuracy vs. pure Elo | Medium | Validate on held-out test set; blend weight drops to 0 if ML underperforms |
| Tournament already partially played at launch | High | Initialize Elo from current tournament state, document clearly |
| 3rd-place bracket assignment implemented incorrectly | High | Hardcode FIFA 2026 official assignment matrix, add integration test verifying all 32 R32 slots are filled |
| Tiebreaker edge case causes simulation crash | Medium | Implement deterministic Elo-based fallback as final tiebreaker, never leave resolution undefined |

---

## 10. Timeline (Suggested)

| Phase | Deliverable | Duration |
|-------|------------|----------|
| Phase 1 | Elo engine + historical data pipeline | 1 week |
| Phase 2 | Monte Carlo simulation + 48-team bracket logic + 3rd-place matrix | 1.5 weeks |
| Phase 3 | Live API integration + Cloud Scheduler setup | 1 week |
| Phase 4 | ML layer (logistic regression) | 3–4 days |
| Phase 5 | FastAPI backend + Supabase + PgBouncer config | 1 week |
| Phase 6 | Next.js frontend + bracket + 3rd-place tracker visualization | 1.5–2 weeks |
| Phase 7 | Deployment (Cloud Run + Vercel) + README + portfolio polish | 3–4 days |

**Total: ~8–9 weeks** (up from original 7 due to 48-team complexity)

---

## 11. Appendix

### 11.1 Elo K-Factor Weights (Reference)

| Match Type | K-Factor |
|-----------|---------|
| FIFA World Cup (SF / Final) | 60 |
| FIFA World Cup (other rounds) | 50 |
| Continental Championship | 45 |
| World Cup Qualifier | 40 |
| Friendly | 20 |

### 11.2 FIFA 2026 — 3rd-Place Bracket Assignment Matrix (Reference)

The Round of 32 bracket slots for 3rd-place teams depend on which groups they qualified from. The following matrix is the FIFA-predetermined assignment (Groups A–L, 8 of 12 3rd-place teams advance):

| 3rd-Place Teams From Groups | R32 Slot Assignment |
|----------------------------|-------------------|
| To be confirmed from official FIFA 2026 bracket draw documentation | Must be hardcoded before Monte Carlo implementation |

> **Action required:** Retrieve official FIFA 2026 bracket assignment matrix from fifa.com before implementing `simulate_single_bracket`. This is a hard dependency for correct Round of 32 seeding.

### 11.3 Data Sources

| Source | Usage | License |
|--------|-------|---------|
| Kaggle: International Football Results 1872–2024 | Historical match data for Elo initialization and ML training | Public |
| football-data.org API | Live 2026 World Cup match results | Free tier |

---

*GoalOracle — MIT License — Abdul Hayy Khan | [LinkedIn](https://www.linkedin.com/in/abdul-hayy-khan)*
