"""Database tables. SQLite by default (one file, nothing to install); set DATABASE_URL to use
PostgreSQL in production, e.g. postgresql+psycopg://user:pass@host/nighthunter."""

from __future__ import annotations

from datetime import datetime, timezone

from sqlalchemy import (
    JSON,
    Boolean,
    DateTime,
    Float,
    ForeignKey,
    Integer,
    LargeBinary,
    String,
    UniqueConstraint,
    create_engine,
    func,
    inspect,
    select,
    text,
    update,
)
from sqlalchemy.orm import DeclarativeBase, Mapped, Session, mapped_column, sessionmaker


class Base(DeclarativeBase):
    pass


def utcnow() -> datetime:
    return datetime.now(timezone.utc)


class Night(Base):
    """One night played in Roblox. The columns are what the stats need; `payload` keeps the
    whole record (trajectories, events) for training and for later analyses."""

    __tablename__ = "nights"
    __table_args__ = (UniqueConstraint("run_id", "night", "started_at", name="uq_night"),)

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    run_id: Mapped[str] = mapped_column(String(64), index=True)
    night: Mapped[int] = mapped_column(Integer, index=True)
    started_at: Mapped[int] = mapped_column(Integer)
    server: Mapped[str] = mapped_column(String(64))
    place_version: Mapped[int] = mapped_column(Integer)
    objective: Mapped[str] = mapped_column(String(16))
    condition: Mapped[str] = mapped_column(String(32), index=True)
    hunter_mode: Mapped[str] = mapped_column(String(16), index=True)
    outcome: Mapped[str] = mapped_column(String(16))
    won: Mapped[bool] = mapped_column(Boolean)
    duration_s: Mapped[float] = mapped_column(Float)
    progress: Mapped[int] = mapped_column(Integer)
    goal: Mapped[int] = mapped_column(Integer)
    downs: Mapped[int] = mapped_column(Integer)
    players: Mapped[int] = mapped_column(Integer)
    avg_plan_ms: Mapped[float] = mapped_column(Float)
    max_plan_ms: Mapped[float] = mapped_column(Float)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    payload: Mapped[dict] = mapped_column(JSON)
    # Added with schema-2 logs. Old rows are schema 1 from the public game.
    schema: Mapped[int] = mapped_column(Integer, default=1, server_default="1")
    source: Mapped[str] = mapped_column(String(16), default="public", server_default="public")
    map_id: Mapped[str | None] = mapped_column(String(32), nullable=True)
    git_commit: Mapped[str | None] = mapped_column(String(64), nullable=True)
    mean_truth_mass: Mapped[float | None] = mapped_column(Float, nullable=True)
    afk: Mapped[bool | None] = mapped_column(Boolean, nullable=True)  # logs.is_afk; None = not a detailed log


# Nights that count as human play for stats and training: closed playtest only, no aborted nights,
# no nights that nobody played (AFK), none where nobody agreed to be logged (players = 0). The logs of left-out nights stay in the database.
# "public" nights before the closed playtest (2026-12-04) were the team testing the game and the logs,
# so they are kept in the database but never used for results or training.
HUMAN_NIGHTS = (Night.source == "closed", Night.outcome != "aborted", Night.afk.isnot(True), Night.players > 0)
# Those that may compare the hunters: the hunter was drawn at random (docs/data-rules.md). Training takes the others too.
RESULT_NIGHTS = (*HUMAN_NIGHTS, Night.hunter_mode == "experiment")


def human_code(session, code: str | None = None) -> tuple[str | None, list[dict], object]:
    """Nights against different versions of the game's code are never pooled: the hunter is not the same one.
    Returns the chosen version (the one asked for, else the one played last), every version with its counted
    nights (last played first), and the filter for its nights. Nights without a version are "unknown"."""
    version = func.coalesce(Night.git_commit, "unknown")
    rows = session.execute(select(version, func.count(Night.id)).where(*RESULT_NIGHTS)
                           .group_by(version).order_by(func.max(Night.id).desc())).all()
    codes = [{"code": c, "nights": n} for c, n in rows]
    pick = next((c for c, _ in rows if code is None or c.startswith(code)), code)
    return pick, codes, version == pick


class NightLog(Base):
    """The full schema-2 log of a night, gzipped JSON."""

    __tablename__ = "night_logs"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    night_id: Mapped[int] = mapped_column(ForeignKey("nights.id"), unique=True, index=True)
    gz: Mapped[bytes] = mapped_column(LargeBinary)


class SimResult(Base):
    """One simulated night's summary (a row of sim/experiment.luau's summary.csv)."""

    __tablename__ = "sim_results"
    __table_args__ = (
        UniqueConstraint("experiment", "git_commit", "brain", "bot", "map_id", "seed", name="uq_sim_result"),
    )

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    experiment: Mapped[str] = mapped_column(String(64), index=True)
    git_commit: Mapped[str] = mapped_column(String(64))
    dirty: Mapped[bool] = mapped_column(Boolean, default=False)
    brain: Mapped[str] = mapped_column(String(32), index=True)
    bot: Mapped[str] = mapped_column(String(32))
    map_id: Mapped[str] = mapped_column(String(32))
    seed: Mapped[int] = mapped_column(Integer)
    players: Mapped[int] = mapped_column(Integer, default=2, server_default="2")
    catch: Mapped[int] = mapped_column(Integer)
    first_catch_t: Mapped[float | None] = mapped_column(Float, nullable=True)
    duration: Mapped[float | None] = mapped_column(Float, nullable=True)  # seconds the night lasted
    mean_truth_mass: Mapped[float | None] = mapped_column(Float, nullable=True)
    mean_entropy: Mapped[float | None] = mapped_column(Float, nullable=True)
    mean_ms: Mapped[float | None] = mapped_column(Float, nullable=True)
    mean_sims: Mapped[float | None] = mapped_column(Float, nullable=True)
    received_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)


class ModelVersion(Base):
    """An OpponentModel fitted from stored trajectories. Exactly one is active at a time:
    the one Roblox servers download at start-up."""

    __tablename__ = "model_versions"

    id: Mapped[int] = mapped_column(Integer, primary_key=True)
    version: Mapped[str] = mapped_column(String(64), unique=True)
    created_at: Mapped[datetime] = mapped_column(DateTime(timezone=True), default=utcnow)
    samples: Mapped[int] = mapped_column(Integer)
    params: Mapped[dict] = mapped_column(JSON)
    metrics: Mapped[dict] = mapped_column(JSON)
    active: Mapped[bool] = mapped_column(Boolean, default=False, index=True)


# Columns added to `nights` after the first release: name -> SQL type and default clause.
NEW_NIGHT_COLUMNS = {
    "schema": "INTEGER NOT NULL DEFAULT 1",
    "source": "VARCHAR(16) NOT NULL DEFAULT 'public'",
    "map_id": "VARCHAR(32)",
    "git_commit": "VARCHAR(64)",
    "mean_truth_mass": "FLOAT",
    "afk": "BOOLEAN",
}


# Columns added to `sim_results` after its first release (rows from before: 2 players, no duration).
NEW_SIM_COLUMNS = {
    "players": "INTEGER NOT NULL DEFAULT 2",
    "duration": "FLOAT",
}


def migrate(engine) -> None:
    """Create missing tables and add the new columns to existing `nights` / `sim_results` tables."""
    Base.metadata.create_all(engine)
    for table, columns in (("nights", NEW_NIGHT_COLUMNS), ("sim_results", NEW_SIM_COLUMNS)):
        have = {c["name"] for c in inspect(engine).get_columns(table)}
        with engine.begin() as conn:
            for name, ddl in columns.items():
                if name not in have:
                    conn.execute(text(f'ALTER TABLE {table} ADD COLUMN "{name}" {ddl}'))


def backfill_afk(engine) -> None:
    """Judge detailed real-player nights stored before the `afk` column existed (once: judged rows are not None)."""
    from . import logs as lg

    with Session(engine) as session:
        rows = session.execute(select(Night.id, NightLog.gz).join(NightLog, NightLog.night_id == Night.id)
                               .where(Night.source != "sim", Night.afk.is_(None))).all()
        for night_id, gz in rows:
            try:
                afk = lg.is_afk(lg.decompress(gz))
            except (KeyError, TypeError, AttributeError, ValueError):  # an odd old log must not stop the server
                afk = False
            session.execute(update(Night).where(Night.id == night_id).values(afk=afk))
        session.commit()


def normalize_url(url: str) -> str:
    """Neon / Render hand out postgres:// or postgresql:// URLs; SQLAlchemy needs the driver."""
    for prefix in ("postgres://", "postgresql://"):
        if url.startswith(prefix):
            return "postgresql+psycopg://" + url[len(prefix) :]
    return url


def make_sessionmaker(database_url: str):
    database_url = normalize_url(database_url)
    connect_args = {"check_same_thread": False} if database_url.startswith("sqlite") else {}
    # pool_pre_ping: Neon closes idle connections when it scales to zero.
    engine = create_engine(database_url, connect_args=connect_args, pool_pre_ping=True)
    migrate(engine)
    backfill_afk(engine)
    return sessionmaker(bind=engine, expire_on_commit=False)
