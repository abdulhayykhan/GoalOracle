"""
Unit tests for backend/app/engine/elo.py — TRD §4.1
Run with: .venv\Scripts\python -m pytest tests/test_elo.py -v
"""

import pytest

from app.engine.elo import (
    expected_score,
    gd_multiplier,
    k_factor,
    new_elo,
    update_match_elos,
)


# ---------------------------------------------------------------------------
# k_factor
# ---------------------------------------------------------------------------


class TestKFactor:
    def test_world_cup_final_returns_60(self):
        assert k_factor("FIFA World Cup", "final") == 60

    def test_world_cup_semi_final_returns_60(self):
        assert k_factor("FIFA World Cup", "semi_final") == 60

    def test_world_cup_group_stage_returns_50(self):
        assert k_factor("FIFA World Cup", "group_stage") == 50

    def test_world_cup_round_of_16_returns_50(self):
        assert k_factor("FIFA World Cup", "round_of_16") == 50

    def test_world_cup_quarter_final_returns_50(self):
        assert k_factor("FIFA World Cup", "quarter_final") == 50

    def test_continental_championship_returns_45(self):
        assert k_factor("Continental Championship", "final") == 45

    def test_world_cup_qualifier_returns_40(self):
        assert k_factor("World Cup Qualifier", "group_stage") == 40

    def test_friendly_returns_20(self):
        assert k_factor("friendly", "group_stage") == 20

    def test_unknown_tournament_returns_20(self):
        assert k_factor("Some Other Tournament", "group_stage") == 20

    # ----- exact assertions from the spec -----

    def test_spec_world_cup_final(self):
        assert k_factor("FIFA World Cup", "final") == 60

    def test_spec_friendly(self):
        assert k_factor("friendly", "group_stage") == 20


# ---------------------------------------------------------------------------
# gd_multiplier
# ---------------------------------------------------------------------------


class TestGDMultiplier:
    def test_0_goals_returns_1(self):
        # draw — abs difference is 0, treated same as 1 goal (≤ 1)
        assert gd_multiplier(0) == 1.0

    def test_1_goal_returns_1(self):
        assert gd_multiplier(1) == 1.0

    def test_2_goals_returns_1_5(self):
        assert gd_multiplier(2) == 1.5

    def test_3_goals_returns_1_75(self):
        assert gd_multiplier(3) == 1.75

    def test_5_goals_returns_1_75(self):
        assert gd_multiplier(5) == 1.75


# ---------------------------------------------------------------------------
# expected_score
# ---------------------------------------------------------------------------


class TestExpectedScore:
    def test_equal_ratings_returns_half(self):
        assert expected_score(1500, 1500) == pytest.approx(0.5)

    def test_higher_rating_returns_more_than_half(self):
        # spec assertion
        assert expected_score(1600, 1500) > 0.5

    def test_lower_rating_returns_less_than_half(self):
        # spec assertion
        assert expected_score(1400, 1500) < 0.5

    def test_symmetry(self):
        e = expected_score(1600, 1500)
        assert e + expected_score(1500, 1600) == pytest.approx(1.0)

    def test_large_difference(self):
        # Very strong vs very weak — should be close to 1
        assert expected_score(2000, 1000) > 0.99


# ---------------------------------------------------------------------------
# new_elo
# ---------------------------------------------------------------------------


class TestNewElo:
    def test_win_increases_rating(self):
        r = new_elo(1500, 0.5, 1.0, 50, 1.0)
        assert r > 1500

    def test_loss_decreases_rating(self):
        r = new_elo(1500, 0.5, 0.0, 50, 1.0)
        assert r < 1500

    def test_draw_equal_teams_unchanged(self):
        r = new_elo(1500, 0.5, 0.5, 50, 1.0)
        assert r == pytest.approx(1500.0)

    def test_gd_multiplier_amplifies(self):
        r1 = new_elo(1500, 0.5, 1.0, 50, 1.0)
        r2 = new_elo(1500, 0.5, 1.0, 50, 1.75)
        assert r2 > r1  # larger multiplier → bigger gain


# ---------------------------------------------------------------------------
# update_match_elos — integration
# ---------------------------------------------------------------------------


class TestUpdateMatchElos:
    def test_home_win_increases_home_rating(self):
        # spec assertion: home wins 2-0, both start at 1500
        new_home, new_away = update_match_elos(1500, 1500, 2, 0, "FIFA World Cup", "group_stage")
        assert new_home > 1500
        assert new_away < 1500

    def test_draw_equal_teams_unchanged(self):
        # spec assertion: 1-1 draw between equal teams → both stay at 1500
        new_home, new_away = update_match_elos(1500, 1500, 1, 1, "friendly", "group_stage")
        assert new_home == pytest.approx(1500.0)
        assert new_away == pytest.approx(1500.0)

    def test_away_win_increases_away_rating(self):
        new_home, new_away = update_match_elos(1500, 1500, 0, 1, "FIFA World Cup", "group_stage")
        assert new_home < 1500
        assert new_away > 1500

    def test_ratings_are_zero_sum(self):
        """Total Elo change is zero for a draw between equal teams."""
        new_home, new_away = update_match_elos(1500, 1500, 0, 0, "FIFA World Cup", "group_stage")
        assert new_home + new_away == pytest.approx(3000.0)

    def test_ratings_are_zero_sum_win(self):
        """What home gains, away loses (equal teams)."""
        new_home, new_away = update_match_elos(1500, 1500, 3, 0, "FIFA World Cup", "final")
        assert new_home + new_away == pytest.approx(3000.0)

    def test_world_cup_final_uses_k60(self):
        """K=60 (final) changes ratings more than K=50 (group stage)."""
        h_final, a_final = update_match_elos(1500, 1500, 1, 0, "FIFA World Cup", "final")
        h_group, a_group = update_match_elos(1500, 1500, 1, 0, "FIFA World Cup", "group_stage")
        assert h_final > h_group
