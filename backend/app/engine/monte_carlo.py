"""
Monte Carlo Tournament Simulator — GoalOracle TRD §4.2

Simulates the 2026 FIFA World Cup format:
  12 groups × 4 teams → group stage (round-robin)
  Top 2 per group (24) + 8 best third-place teams = 32 advance
  Round of 32 → Round of 16 → Quarter-Finals → Semi-Finals → Final

Group-stage matches use Poisson goal generation (TRD §4.2).
Knockout matches use the Elo win-probability formula (no draws, TRD §4.2).
Tiebreaker order: points → GD → GF → Elo (deterministic fallback, never crashes).
"""

from __future__ import annotations

import math
import random
from collections import defaultdict
from itertools import combinations, permutations
from typing import Any

import numpy as np

# ---------------------------------------------------------------------------
# Tournament structure constants
# ---------------------------------------------------------------------------

GROUPS: list[str] = list("ABCDEFGHIJKL")  # 12 groups
TEAMS_PER_GROUP: int = 4
TOTAL_TEAMS: int = 48  # 12 × 4

# Goals per match base rate (TRD §4.2)
BASE_GOAL_RATE: float = 1.3


# ---------------------------------------------------------------------------
# 1. simulate_group_match — Poisson goal generation
# ---------------------------------------------------------------------------


def simulate_group_match(elo_a: float, elo_b: float) -> tuple[int, int]:
    """
    Simulate a group-stage match using Poisson goal generation (TRD §4.2).

    lambda_a = base_rate * exp((elo_a - elo_b) / 400)
    lambda_b = base_rate * exp((elo_b - elo_a) / 400)

    Returns
    -------
    tuple[int, int]
        (goals_a, goals_b)
    """
    elo_advantage = (elo_a - elo_b) / 400.0
    lambda_a = BASE_GOAL_RATE * math.exp(elo_advantage)
    lambda_b = BASE_GOAL_RATE * math.exp(-elo_advantage)
    goals_a = int(np.random.poisson(lambda_a))
    goals_b = int(np.random.poisson(lambda_b))
    return goals_a, goals_b


# ---------------------------------------------------------------------------
# 2. simulate_knockout_match — pure Elo probability, no draws
# ---------------------------------------------------------------------------


def simulate_knockout_match(elo_a: float, elo_b: float) -> str:
    """
    Simulate a knockout match (TRD §4.2).

    p_a = 1 / (1 + 10 ** ((elo_b - elo_a) / 400))
    Returns 'a' or 'b' — never a draw.
    """
    p_a = 1.0 / (1.0 + 10.0 ** ((elo_b - elo_a) / 400.0))
    return "a" if random.random() < p_a else "b"


# ---------------------------------------------------------------------------
# 3. compute_group_standings — full tiebreaker chain
# ---------------------------------------------------------------------------


def compute_group_standings(results: list[dict]) -> list[dict]:
    """
    Compute final group standings from a list of match results.

    Parameters
    ----------
    results : list[dict]
        Each dict must have: team_a, team_b, goals_a, goals_b.
        The 'elo' key is optional per team — used as the final tiebreaker.
        Pass elo values via the result dicts: elo_a, elo_b.

    Returns
    -------
    list[dict]
        Teams ranked by points → GD → GF → Elo (descending).
        Each dict: {team, points, gd, gf, ga, elo}
    """
    # Collect all team names from results
    teams_seen: set[str] = set()
    for r in results:
        teams_seen.add(r["team_a"])
        teams_seen.add(r["team_b"])

    # Stats per team
    stats: dict[str, dict] = {
        t: {"team": t, "points": 0, "gf": 0, "ga": 0, "elo": 1500.0}
        for t in teams_seen
    }

    for r in results:
        ta, tb = r["team_a"], r["team_b"]
        ga, gb = r["goals_a"], r["goals_b"]

        # Carry Elo if provided
        if "elo_a" in r:
            stats[ta]["elo"] = r["elo_a"]
        if "elo_b" in r:
            stats[tb]["elo"] = r["elo_b"]

        stats[ta]["gf"] += ga
        stats[ta]["ga"] += gb
        stats[tb]["gf"] += gb
        stats[tb]["ga"] += ga

        if ga > gb:
            stats[ta]["points"] += 3
        elif gb > ga:
            stats[tb]["points"] += 3
        else:
            stats[ta]["points"] += 1
            stats[tb]["points"] += 1

    # Compute GD
    for s in stats.values():
        s["gd"] = s["gf"] - s["ga"]

    # Sort: points ↓ → GD ↓ → GF ↓ → Elo ↓ (deterministic, never crashes)
    ranked = sorted(
        stats.values(),
        key=lambda s: (s["points"], s["gd"], s["gf"], s["elo"]),
        reverse=True,
    )
    return ranked


# ---------------------------------------------------------------------------
# 4. select_best_third — top 8 from 12 third-place teams
# ---------------------------------------------------------------------------


def select_best_third(third_place_teams: list[dict]) -> list[dict]:
    """
    Select the 8 best third-place teams from 12 groups (TRD §4.2).

    Ranking: points → GD → GF → Elo (deterministic, no random).

    Parameters
    ----------
    third_place_teams : list[dict]
        12 dicts, each with: {team, points, gd, gf, elo}

    Returns
    -------
    list[dict]
        The top 8 teams, ranked.
    """
    ranked = sorted(
        third_place_teams,
        key=lambda s: (s["points"], s["gd"], s["gf"], s["elo"]),
        reverse=True,
    )
    return ranked[:8]


# ---------------------------------------------------------------------------
# Internal helpers
# ---------------------------------------------------------------------------


def _simulate_group(group_teams: list[dict]) -> tuple[list[dict], list[dict], dict]:
    """
    Simulate all 6 matches in a 4-team group.

    Parameters
    ----------
    group_teams : list[dict]
        Each dict: {team: str, elo: float}

    Returns
    -------
    top2 : list[dict]
        The two teams that advance (ranked 1st and 2nd).
    third : list[dict]
        The single 3rd-place team (as a 1-element list for consistency).
    standings : list[dict]
        Full group standings (4 teams).
    """
    results: list[dict] = []
    team_list = list(group_teams)
    elo_map = {t["team"]: t["elo"] for t in team_list}

    for i, j in combinations(range(len(team_list)), 2):
        ta = team_list[i]["team"]
        tb = team_list[j]["team"]
        ea = elo_map[ta]
        eb = elo_map[tb]
        ga, gb = simulate_group_match(ea, eb)
        results.append(
            {"team_a": ta, "team_b": tb, "goals_a": ga, "goals_b": gb,
             "elo_a": ea, "elo_b": eb}
        )

    standings = compute_group_standings(results)
    top2 = standings[:2]
    third = [standings[2]] if len(standings) >= 3 else []
    return top2, third, standings


def _simulate_knockout_round(bracket: list[dict]) -> list[dict]:
    """
    Simulate a single knockout round.

    Parameters
    ----------
    bracket : list[dict]
        Even-length list of teams [{team, elo}].
        Paired as (0 vs 1), (2 vs 3), …

    Returns
    -------
    list[dict]
        Winners, preserving bracket order.
    """
    winners: list[dict] = []
    for i in range(0, len(bracket), 2):
        ta = bracket[i]
        tb = bracket[i + 1]
        result = simulate_knockout_match(ta["elo"], tb["elo"])
        winners.append(ta if result == "a" else tb)
    return winners


# ---------------------------------------------------------------------------
# 5. simulate_tournament — single full tournament iteration
# ---------------------------------------------------------------------------


def simulate_tournament(teams: dict[str, float]) -> dict[str, dict[str, bool]]:
    """
    Simulate a single complete 2026 World Cup tournament.

    Parameters
    ----------
    teams : dict[str, float]
        {team_name: elo_rating} for all 48 teams.
        Teams are assigned to groups A–L round-robin (first 4 → Group A, etc.)
        if they are not already carrying group information.

    Returns
    -------
    dict[str, dict[str, bool]]
        {team_name: {"made_r32": bool, "made_r16": bool,
                     "made_qf": bool, "made_sf": bool,
                     "made_final": bool, "won": bool}}

    Raises
    ------
    ValueError
        If fewer than 48 teams are supplied.
    """
    if len(teams) < TOTAL_TEAMS:
        raise ValueError(
            f"simulate_tournament requires exactly {TOTAL_TEAMS} teams, "
            f"got {len(teams)}."
        )

    # Assign teams to groups A–L round-robin (4 per group)
    team_names = list(teams.keys())[:TOTAL_TEAMS]
    groups: dict[str, list[dict]] = {g: [] for g in GROUPS}
    for idx, name in enumerate(team_names):
        group_letter = GROUPS[idx % len(GROUPS)]
        groups[group_letter].append({"team": name, "elo": teams[name]})

    # -----------------------------------------------------------------------
    # Track per-team progression
    # -----------------------------------------------------------------------
    progress: dict[str, dict[str, bool]] = {
        name: {
            "made_r32": False,
            "made_r16": False,
            "made_qf": False,
            "made_sf": False,
            "made_final": False,
            "won": False,
        }
        for name in team_names
    }

    # -----------------------------------------------------------------------
    # Group Stage
    # -----------------------------------------------------------------------
    r32_teams: list[dict] = []
    all_thirds: list[dict] = []

    for group_letter, group_teams in groups.items():
        top2, third_list, _ = _simulate_group(group_teams)
        for t in top2:
            r32_teams.append(t)
            progress[t["team"]]["made_r32"] = True
        for t in third_list:
            all_thirds.append(t)

    # Select best 8 third-place teams
    best_thirds = select_best_third(all_thirds)
    for t in best_thirds:
        r32_teams.append(t)
        progress[t["team"]]["made_r32"] = True

    # Ensure exactly 32 teams advance
    r32_teams = r32_teams[:32]

    # -----------------------------------------------------------------------
    # Round of 32
    # -----------------------------------------------------------------------
    r16_teams = _simulate_knockout_round(r32_teams)
    for t in r16_teams:
        progress[t["team"]]["made_r16"] = True

    # -----------------------------------------------------------------------
    # Round of 16
    # -----------------------------------------------------------------------
    qf_teams = _simulate_knockout_round(r16_teams)
    for t in qf_teams:
        progress[t["team"]]["made_qf"] = True

    # -----------------------------------------------------------------------
    # Quarter-Finals
    # -----------------------------------------------------------------------
    sf_teams = _simulate_knockout_round(qf_teams)
    for t in sf_teams:
        progress[t["team"]]["made_sf"] = True

    # -----------------------------------------------------------------------
    # Semi-Finals
    # -----------------------------------------------------------------------
    final_teams = _simulate_knockout_round(sf_teams)
    for t in final_teams:
        progress[t["team"]]["made_final"] = True

    # -----------------------------------------------------------------------
    # Final
    # -----------------------------------------------------------------------
    champion_list = _simulate_knockout_round(final_teams)
    if champion_list:
        progress[champion_list[0]["team"]]["won"] = True

    return progress


# ---------------------------------------------------------------------------
# 6. run_simulations — aggregate n iterations
# ---------------------------------------------------------------------------


def run_simulations(teams: dict[str, float], n: int = 10000) -> dict[str, dict[str, float]]:
    """
    Run n Monte Carlo tournament simulations and return aggregate probabilities.

    Parameters
    ----------
    teams : dict[str, float]
        {team_name: elo_rating} — all 48 teams.
    n : int
        Number of simulations (default 10,000 per TRD §4.2).

    Returns
    -------
    dict[str, dict[str, float]]
        {team_name: {"win_prob": float, "final_prob": float,
                     "sf_prob": float, "qf_prob": float,
                     "r16_prob": float, "r32_prob": float}}

    All probabilities = count / n.
    """
    # Accumulators
    counts: dict[str, dict[str, int]] = {
        name: {
            "made_r32": 0, "made_r16": 0, "made_qf": 0,
            "made_sf": 0, "made_final": 0, "won": 0,
        }
        for name in teams
    }

    for _ in range(n):
        result = simulate_tournament(teams)
        for name, progress in result.items():
            for stage, reached in progress.items():
                if reached:
                    counts[name][stage] += 1

    return {
        name: {
            "win_prob":   counts[name]["won"] / n,
            "final_prob": counts[name]["made_final"] / n,
            "sf_prob":    counts[name]["made_sf"] / n,
            "qf_prob":    counts[name]["made_qf"] / n,
            "r16_prob":   counts[name]["made_r16"] / n,
            "r32_prob":   counts[name]["made_r32"] / n,
        }
        for name in teams
    }
