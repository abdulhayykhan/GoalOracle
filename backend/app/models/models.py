"""
SQLAlchemy 2.0 ORM models for GoalOracle.

All tables match the schema in TRD §3.1 exactly:
  - teams               — 48 tournament teams + current Elo
  - matches             — every processed match result
  - third_place_standings — live 3rd-place leaderboard (12 groups, top 8 advance)
  - prediction_snapshots  — probability snapshot after each prediction run
  - api_poll_log         — raw API poll log for debugging

Groups are A–L (12 groups), NOT A–H (2018/2022 format).
Stage enum: group_stage | round_of_32 | round_of_16 |
            quarter_final | semi_final | third_place_playoff | final
"""

from datetime import datetime, timezone

from sqlalchemy import (
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    String,
    Text,
    UniqueConstraint,
)
from sqlalchemy.orm import Mapped, mapped_column, relationship

from app.models.db import Base


def _utcnow() -> datetime:
    """Timezone-aware UTC timestamp — used as column default."""
    return datetime.now(timezone.utc)


# ---------------------------------------------------------------------------
# Teams
# ---------------------------------------------------------------------------


class Team(Base):
    """All 48 FIFA World Cup 2026 teams with their current Elo rating."""

    __tablename__ = "teams"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    name: Mapped[str] = mapped_column(String(100), unique=True, nullable=False)
    code: Mapped[str] = mapped_column(String(3), nullable=False)
    # Groups A–L (12 groups × 4 teams = 48 teams — 2026 expanded format)
    group_name: Mapped[str | None] = mapped_column(String(2), nullable=True)
    group_position: Mapped[int | None] = mapped_column(Integer, nullable=True)
    is_third_place_qualifier: Mapped[bool] = mapped_column(
        Boolean, default=False, nullable=False
    )
    elo_rating: Mapped[float] = mapped_column(Float, nullable=False, default=1500.0)
    is_eliminated: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    created_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    # Relationships
    home_matches: Mapped[list["Match"]] = relationship(
        "Match",
        foreign_keys="Match.home_team_id",
        back_populates="home_team",
        lazy="selectin",
    )
    away_matches: Mapped[list["Match"]] = relationship(
        "Match",
        foreign_keys="Match.away_team_id",
        back_populates="away_team",
        lazy="selectin",
    )
    third_place_standing: Mapped["ThirdPlaceStanding | None"] = relationship(
        "ThirdPlaceStanding", back_populates="team", uselist=False, lazy="selectin"
    )
    prediction_snapshots: Mapped[list["PredictionSnapshot"]] = relationship(
        "PredictionSnapshot", back_populates="team", lazy="selectin"
    )

    def __repr__(self) -> str:
        return f"<Team id={self.id} name={self.name!r} elo={self.elo_rating:.1f}>"


# ---------------------------------------------------------------------------
# Matches
# ---------------------------------------------------------------------------


class Match(Base):
    """Every processed match result, including Elo ratings before/after."""

    __tablename__ = "matches"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    home_team_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("teams.id"), nullable=True
    )
    away_team_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("teams.id"), nullable=True
    )
    home_goals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    away_goals: Mapped[int | None] = mapped_column(Integer, nullable=True)
    # Valid stage values (see TRD §3.1):
    #   group_stage | round_of_32 | round_of_16 | quarter_final
    #   semi_final  | third_place_playoff | final
    stage: Mapped[str | None] = mapped_column(String(50), nullable=True)
    match_date: Mapped[datetime | None] = mapped_column(
        DateTime(timezone=True), nullable=True
    )
    home_elo_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    away_elo_before: Mapped[float | None] = mapped_column(Float, nullable=True)
    home_elo_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    away_elo_after: Mapped[float | None] = mapped_column(Float, nullable=True)
    processed: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    # football-data.org match ID — unique to prevent double-processing
    api_match_id: Mapped[str | None] = mapped_column(
        String(50), unique=True, nullable=True
    )

    # Relationships
    home_team: Mapped["Team | None"] = relationship(
        "Team", foreign_keys=[home_team_id], back_populates="home_matches"
    )
    away_team: Mapped["Team | None"] = relationship(
        "Team", foreign_keys=[away_team_id], back_populates="away_matches"
    )
    prediction_snapshots: Mapped[list["PredictionSnapshot"]] = relationship(
        "PredictionSnapshot",
        foreign_keys="PredictionSnapshot.trigger_match_id",
        back_populates="trigger_match",
        lazy="selectin",
    )

    def __repr__(self) -> str:
        return (
            f"<Match id={self.id} stage={self.stage!r} "
            f"home={self.home_team_id} away={self.away_team_id}>"
        )


# ---------------------------------------------------------------------------
# Third-place standings
# ---------------------------------------------------------------------------


class ThirdPlaceStanding(Base):
    """
    Live standings of all 12 groups' 3rd-place teams during the group stage.

    Used to determine which 8 of 12 third-place finishers advance to the
    Round of 32.  Ranking order: points → goal_difference → goals_for → Elo.
    goal_difference is computed in Python (GF − GA) rather than a DB-generated
    column, keeping this compatible with both SQLite (local dev) and PostgreSQL
    (production) without dialect-specific DDL.
    """

    __tablename__ = "third_place_standings"
    __table_args__ = (UniqueConstraint("team_id", name="uq_third_place_team"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("teams.id"), nullable=False
    )
    points: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    goals_for: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    goals_against: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    # qualifies = True when this team is currently in the top-8 third-place teams
    qualifies: Mapped[bool] = mapped_column(Boolean, default=False, nullable=False)
    updated_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, onupdate=_utcnow, nullable=False
    )

    # Relationships
    team: Mapped["Team"] = relationship(
        "Team", back_populates="third_place_standing"
    )

    @property
    def goal_difference(self) -> int:
        """GD computed in Python — avoids dialect-specific GENERATED ALWAYS AS DDL."""
        return self.goals_for - self.goals_against

    def __repr__(self) -> str:
        return (
            f"<ThirdPlaceStanding team_id={self.team_id} "
            f"pts={self.points} gd={self.goal_difference} qualifies={self.qualifies}>"
        )


# ---------------------------------------------------------------------------
# Prediction snapshots
# ---------------------------------------------------------------------------


class PredictionSnapshot(Base):
    """
    Snapshot of all team win-probabilities after each prediction run.

    Probabilities cover every stage:
      r32  → advance from groups (reach Round of 32)
      r16  → reach Round of 16
      qf   → reach Quarter-Finals
      sf   → reach Semi-Finals
      final→ reach Final
      win  → win the tournament
    """

    __tablename__ = "prediction_snapshots"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    team_id: Mapped[int] = mapped_column(
        Integer, ForeignKey("teams.id"), nullable=False
    )
    win_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    final_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    sf_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    qf_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    r16_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    r32_probability: Mapped[float | None] = mapped_column(Float, nullable=True)
    snapshot_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    # Which match result triggered this re-run (nullable — first run has no trigger)
    trigger_match_id: Mapped[int | None] = mapped_column(
        Integer, ForeignKey("matches.id"), nullable=True
    )

    # Relationships
    team: Mapped["Team"] = relationship("Team", back_populates="prediction_snapshots")
    trigger_match: Mapped["Match | None"] = relationship(
        "Match",
        foreign_keys=[trigger_match_id],
        back_populates="prediction_snapshots",
    )

    def __repr__(self) -> str:
        return (
            f"<PredictionSnapshot id={self.id} team_id={self.team_id} "
            f"win={self.win_probability:.4f} at={self.snapshot_at}>"
        )


# ---------------------------------------------------------------------------
# API poll log
# ---------------------------------------------------------------------------


class ApiPollLog(Base):
    """Raw log of every football-data.org API poll — used for debugging."""

    __tablename__ = "api_poll_log"

    id: Mapped[int] = mapped_column(Integer, primary_key=True, autoincrement=True)
    polled_at: Mapped[datetime] = mapped_column(
        DateTime(timezone=True), default=_utcnow, nullable=False
    )
    status_code: Mapped[int | None] = mapped_column(Integer, nullable=True)
    new_matches_found: Mapped[int] = mapped_column(Integer, default=0, nullable=False)
    error_message: Mapped[str | None] = mapped_column(Text, nullable=True)

    def __repr__(self) -> str:
        return (
            f"<ApiPollLog id={self.id} status={self.status_code} "
            f"new={self.new_matches_found} at={self.polled_at}>"
        )
