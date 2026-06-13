"""
Elo Rating Engine — GoalOracle TRD §4.1

Implements the Elo rating system used to rank international football teams:

  Expected Score:  E_A = 1 / (1 + 10 ^ ((R_B - R_A) / 400))
  New Rating:      R_A' = R_A + K * gd_multiplier * (S_A - E_A)

K-Factor table (TRD §4.1):
  FIFA World Cup — Final / Semi-Final → 60
  FIFA World Cup — other rounds       → 50
  Continental Championship            → 45
  World Cup Qualifier                 → 40
  Friendly / anything else            → 20

Goal Difference multiplier (TRD §4.1):
  1 goal difference  → 1.0
  2 goal difference  → 1.5
  3+ goal difference → 1.75
"""

from __future__ import annotations

# ---------------------------------------------------------------------------
# K-factor
# ---------------------------------------------------------------------------

_WORLD_CUP_FINAL_STAGES = frozenset({"final", "semi_final"})


def k_factor(match_type: str, stage: str) -> int:
    """
    Return the K-factor for a match given its tournament type and stage.

    Parameters
    ----------
    match_type:
        Tournament name from the dataset (e.g. "FIFA World Cup",
        "UEFA Euro", "Friendly").
    stage:
        Current tournament stage slug (e.g. "final", "semi_final",
        "group_stage", "round_of_16", …).

    Returns
    -------
    int
        K-factor per TRD §4.1 table.
    """
    mt = match_type.strip()
    if mt == "FIFA World Cup":
        return 60 if stage in _WORLD_CUP_FINAL_STAGES else 50
    if mt == "Continental Championship":
        return 45
    if mt == "World Cup Qualifier" or "qualifier" in mt.lower():
        return 40
    return 20


# ---------------------------------------------------------------------------
# Goal difference multiplier
# ---------------------------------------------------------------------------


def gd_multiplier(goal_diff: int) -> float:
    """
    Return the goal-difference multiplier applied to K.

    Parameters
    ----------
    goal_diff:
        Absolute goal difference of the match (always non-negative).

    Returns
    -------
    float
        1.0 for 1 goal, 1.5 for 2 goals, 1.75 for 3+.
    """
    if goal_diff <= 1:
        return 1.0
    if goal_diff == 2:
        return 1.5
    return 1.75


# ---------------------------------------------------------------------------
# Core Elo formulas
# ---------------------------------------------------------------------------


def expected_score(rating_a: float, rating_b: float) -> float:
    """
    Expected score for Team A when facing Team B.

    Formula:  E_A = 1 / (1 + 10 ** ((R_B - R_A) / 400))

    Returns a probability in (0, 1).
    """
    return 1.0 / (1.0 + 10.0 ** ((rating_b - rating_a) / 400.0))


def new_elo(
    rating: float,
    expected: float,
    actual: float,
    k: int,
    gdm: float,
) -> float:
    """
    Compute a team's new Elo rating after a match.

    Formula:  R' = R + K * gd_multiplier * (S - E)

    Parameters
    ----------
    rating:   Current Elo rating.
    expected: Expected score (from expected_score()).
    actual:   Actual score (1 = win, 0.5 = draw, 0 = loss).
    k:        K-factor (from k_factor()).
    gdm:      Goal-difference multiplier (from gd_multiplier()).
    """
    return rating + k * gdm * (actual - expected)


# ---------------------------------------------------------------------------
# High-level match update
# ---------------------------------------------------------------------------


def update_match_elos(
    home_rating: float,
    away_rating: float,
    home_goals: int,
    away_goals: int,
    match_type: str,
    stage: str,
) -> tuple[float, float]:
    """
    Apply Elo updates for a single completed match.

    Parameters
    ----------
    home_rating:  Current home-team Elo.
    away_rating:  Current away-team Elo.
    home_goals:   Goals scored by the home team.
    away_goals:   Goals scored by the away team.
    match_type:   Tournament type string (used for K-factor lookup).
    stage:        Tournament stage slug (used for K-factor lookup).

    Returns
    -------
    tuple[float, float]
        (new_home_rating, new_away_rating)
    """
    # Determine actual scores
    if home_goals > away_goals:
        s_home, s_away = 1.0, 0.0
    elif home_goals < away_goals:
        s_home, s_away = 0.0, 1.0
    else:
        s_home = s_away = 0.5

    # Expected scores (symmetric — E_home + E_away == 1)
    e_home = expected_score(home_rating, away_rating)
    e_away = 1.0 - e_home  # equivalent to expected_score(away_rating, home_rating)

    # K-factor and goal-difference multiplier
    k = k_factor(match_type, stage)
    gdm = gd_multiplier(abs(home_goals - away_goals))

    # New ratings
    new_home = new_elo(home_rating, e_home, s_home, k, gdm)
    new_away = new_elo(away_rating, e_away, s_away, k, gdm)

    return new_home, new_away
