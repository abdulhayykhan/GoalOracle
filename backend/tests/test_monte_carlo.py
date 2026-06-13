"""
Unit tests for backend/app/engine/monte_carlo.py
Run with: .venv\\Scripts\\python -m pytest tests/test_monte_carlo.py -v
"""

import pytest

from app.engine.monte_carlo import (
    compute_group_standings,
    run_simulations,
    select_best_third,
    simulate_group_match,
    simulate_knockout_match,
    simulate_tournament,
)


# ---------------------------------------------------------------------------
# simulate_knockout_match
# ---------------------------------------------------------------------------


class TestSimulateKnockoutMatch:
    def test_stronger_team_wins_majority(self):
        """Team A (1600) vs Team B (1400): A must win > 60% over 1000 trials."""
        wins_a = sum(
            1 for _ in range(1000) if simulate_knockout_match(1600, 1400) == "a"
        )
        assert wins_a > 600, f"Expected > 600 wins for A, got {wins_a}"

    def test_returns_only_a_or_b(self):
        for _ in range(100):
            result = simulate_knockout_match(1500, 1500)
            assert result in ("a", "b")

    def test_equal_teams_near_50pct(self):
        wins_a = sum(
            1 for _ in range(2000) if simulate_knockout_match(1500, 1500) == "a"
        )
        # Should be between 40% and 60% for equal teams
        assert 800 <= wins_a <= 1200, f"Expected ~1000 wins for A, got {wins_a}"

    def test_weaker_team_loses_majority(self):
        wins_b = sum(
            1 for _ in range(1000) if simulate_knockout_match(1400, 1600) == "b"
        )
        assert wins_b > 600


# ---------------------------------------------------------------------------
# simulate_group_match
# ---------------------------------------------------------------------------


class TestSimulateGroupMatch:
    def test_returns_non_negative_integers(self):
        for _ in range(50):
            ga, gb = simulate_group_match(1500, 1500)
            assert isinstance(ga, int)
            assert isinstance(gb, int)
            assert ga >= 0
            assert gb >= 0

    def test_average_goals_in_range(self):
        """100 matches between equal teams — average total goals ∈ [1.5, 4.0]."""
        totals = [
            sum(simulate_group_match(1500, 1500)) for _ in range(100)
        ]
        avg = sum(totals) / len(totals)
        assert 1.5 <= avg <= 4.0, f"Average goals {avg:.2f} outside [1.5, 4.0]"

    def test_stronger_team_scores_more_on_average(self):
        """Team A (Elo 1800) should score more goals on average than Team B (1200)."""
        goals_a_total = 0
        goals_b_total = 0
        n = 500
        for _ in range(n):
            ga, gb = simulate_group_match(1800, 1200)
            goals_a_total += ga
            goals_b_total += gb
        assert goals_a_total > goals_b_total


# ---------------------------------------------------------------------------
# compute_group_standings
# ---------------------------------------------------------------------------


def _make_results() -> list[dict]:
    """
    6 fixed match results for a 4-team group where:
      TeamA: 3W  = 9 pts, GF=6, GA=1
      TeamB: 2W1L = 6 pts, GF=4, GA=2
      TeamC: 1W2L = 3 pts, GF=2, GA=4
      TeamD: 0W3L = 0 pts, GF=1, GA=6
    """
    return [
        {"team_a": "TeamA", "team_b": "TeamB", "goals_a": 2, "goals_b": 0,
         "elo_a": 1600.0, "elo_b": 1500.0},
        {"team_a": "TeamA", "team_b": "TeamC", "goals_a": 2, "goals_b": 1,
         "elo_a": 1600.0, "elo_b": 1400.0},
        {"team_a": "TeamA", "team_b": "TeamD", "goals_a": 2, "goals_b": 0,
         "elo_a": 1600.0, "elo_b": 1300.0},
        {"team_a": "TeamB", "team_b": "TeamC", "goals_a": 2, "goals_b": 0,
         "elo_a": 1500.0, "elo_b": 1400.0},
        {"team_a": "TeamB", "team_b": "TeamD", "goals_a": 2, "goals_b": 1,
         "elo_a": 1500.0, "elo_b": 1300.0},
        {"team_a": "TeamC", "team_b": "TeamD", "goals_a": 1, "goals_b": 0,
         "elo_a": 1400.0, "elo_b": 1300.0},
    ]


class TestComputeGroupStandings:
    def test_highest_points_ranks_first(self):
        standings = compute_group_standings(_make_results())
        assert standings[0]["team"] == "TeamA"
        assert standings[0]["points"] == 9

    def test_correct_order(self):
        standings = compute_group_standings(_make_results())
        teams_in_order = [s["team"] for s in standings]
        assert teams_in_order == ["TeamA", "TeamB", "TeamC", "TeamD"]

    def test_points_are_correct(self):
        standings = compute_group_standings(_make_results())
        by_team = {s["team"]: s for s in standings}
        assert by_team["TeamA"]["points"] == 9
        assert by_team["TeamB"]["points"] == 6
        assert by_team["TeamC"]["points"] == 3
        assert by_team["TeamD"]["points"] == 0

    def test_gd_computed(self):
        standings = compute_group_standings(_make_results())
        by_team = {s["team"]: s for s in standings}
        assert by_team["TeamA"]["gd"] == 5   # GF=6 GA=1
        assert by_team["TeamD"]["gd"] == -4  # GF=1 GA=5 (loses 0-2,1-2,0-1)

    def test_four_teams_returned(self):
        standings = compute_group_standings(_make_results())
        assert len(standings) == 4

    def test_draw_tiebreaker_by_elo(self):
        """Two teams with equal points/GD/GF — higher Elo wins."""
        results = [
            {"team_a": "Low", "team_b": "High", "goals_a": 1, "goals_b": 1,
             "elo_a": 1400.0, "elo_b": 1600.0},
        ]
        standings = compute_group_standings(results)
        assert standings[0]["team"] == "High"


# ---------------------------------------------------------------------------
# select_best_third
# ---------------------------------------------------------------------------


def _make_twelve_thirds() -> list[dict]:
    """12 third-place teams with known points (0–11)."""
    return [
        {"team": f"T{i}", "points": i, "gd": i, "gf": i, "elo": 1500.0}
        for i in range(12)
    ]


class TestSelectBestThird:
    def test_returns_exactly_8(self):
        result = select_best_third(_make_twelve_thirds())
        assert len(result) == 8

    def test_top_8_by_points(self):
        result = select_best_third(_make_twelve_thirds())
        selected_teams = {r["team"] for r in result}
        # Teams T4–T11 have points 4–11, should be selected
        expected = {f"T{i}" for i in range(4, 12)}
        assert selected_teams == expected

    def test_first_is_highest_points(self):
        result = select_best_third(_make_twelve_thirds())
        assert result[0]["team"] == "T11"
        assert result[0]["points"] == 11

    def test_tiebreaker_by_gd(self):
        teams = [
            {"team": "Same1", "points": 5, "gd": 3, "gf": 5, "elo": 1500.0},
            {"team": "Same2", "points": 5, "gd": 1, "gf": 5, "elo": 1500.0},
        ] + [
            {"team": f"Low{i}", "points": i, "gd": 0, "gf": 0, "elo": 1500.0}
            for i in range(10)
        ]
        result = select_best_third(teams)
        # Same1 (GD=3) should rank above Same2 (GD=1)
        names = [r["team"] for r in result]
        assert names.index("Same1") < names.index("Same2")


# ---------------------------------------------------------------------------
# simulate_tournament
# ---------------------------------------------------------------------------


class TestSimulateTournament:
    def _make_48_teams(self) -> dict[str, float]:
        return {f"Team_{i}": 1500.0 for i in range(48)}

    def test_returns_all_48_teams(self):
        result = simulate_tournament(self._make_48_teams())
        assert len(result) == 48

    def test_exactly_one_champion(self):
        result = simulate_tournament(self._make_48_teams())
        winners = [name for name, p in result.items() if p["won"]]
        assert len(winners) == 1

    def test_exactly_two_finalists(self):
        result = simulate_tournament(self._make_48_teams())
        finalists = [name for name, p in result.items() if p["made_final"]]
        assert len(finalists) == 2

    def test_exactly_four_semifinalists(self):
        result = simulate_tournament(self._make_48_teams())
        sfs = [name for name, p in result.items() if p["made_sf"]]
        assert len(sfs) == 4

    def test_exactly_eight_quarterfinalists(self):
        result = simulate_tournament(self._make_48_teams())
        qfs = [name for name, p in result.items() if p["made_qf"]]
        assert len(qfs) == 8

    def test_exactly_sixteen_r16(self):
        result = simulate_tournament(self._make_48_teams())
        r16 = [name for name, p in result.items() if p["made_r16"]]
        assert len(r16) == 16

    def test_exactly_32_make_r32(self):
        result = simulate_tournament(self._make_48_teams())
        r32 = [name for name, p in result.items() if p["made_r32"]]
        assert len(r32) == 32

    def test_raises_on_too_few_teams(self):
        with pytest.raises(ValueError):
            simulate_tournament({"TeamA": 1500.0})

    def test_progression_is_subset(self):
        """Anyone who made R16 must have made R32 first."""
        result = simulate_tournament(self._make_48_teams())
        for name, p in result.items():
            if p["made_r16"]:
                assert p["made_r32"], f"{name} made R16 but not R32"
            if p["made_qf"]:
                assert p["made_r16"], f"{name} made QF but not R16"
            if p["made_sf"]:
                assert p["made_qf"], f"{name} made SF but not QF"
            if p["made_final"]:
                assert p["made_sf"], f"{name} made Final but not SF"
            if p["won"]:
                assert p["made_final"], f"{name} won but not in Final"


# ---------------------------------------------------------------------------
# run_simulations
# ---------------------------------------------------------------------------


class TestRunSimulations:
    def _make_48_teams(self) -> dict[str, float]:
        return {f"Team_{i}": 1500.0 for i in range(48)}

    def test_returns_all_48_teams(self):
        result = run_simulations(self._make_48_teams(), n=50)
        assert len(result) == 48

    def test_win_probs_sum_to_one(self):
        """Win probabilities must sum to ~1.0 (within 0.01)."""
        result = run_simulations(self._make_48_teams(), n=200)
        total = sum(v["win_prob"] for v in result.values())
        assert abs(total - 1.0) <= 0.01, f"Win prob sum = {total:.4f}, expected ~1.0"

    def test_equal_teams_have_roughly_equal_win_prob(self):
        """
        48 equally rated teams: each win_prob ∈ [0.005, 0.10].
        With 10000 sims this is strict; we use n=500 here for speed.
        """
        result = run_simulations(self._make_48_teams(), n=500)
        for name, probs in result.items():
            assert 0.005 <= probs["win_prob"] <= 0.10, (
                f"{name}: win_prob={probs['win_prob']:.4f} outside [0.005, 0.10]"
            )

    def test_probability_keys_present(self):
        result = run_simulations(self._make_48_teams(), n=10)
        for probs in result.values():
            assert set(probs.keys()) == {
                "win_prob", "final_prob", "sf_prob",
                "qf_prob", "r16_prob", "r32_prob"
            }

    def test_all_probs_between_0_and_1(self):
        result = run_simulations(self._make_48_teams(), n=50)
        for name, probs in result.items():
            for key, val in probs.items():
                assert 0.0 <= val <= 1.0, f"{name}.{key} = {val}"

    def test_r32_prob_geq_r16_prob(self):
        """R32 probability must be >= R16 probability (superset)."""
        result = run_simulations(self._make_48_teams(), n=100)
        for name, probs in result.items():
            assert probs["r32_prob"] >= probs["r16_prob"] - 1e-9, (
                f"{name}: r32_prob={probs['r32_prob']:.4f} < r16_prob={probs['r16_prob']:.4f}"
            )
