"""Storage of schema-2 logs and simulator rows (used by main.py)."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select, tuple_
from sqlalchemy.exc import DataError, IntegrityError

from . import logs as lg
from .db import Night, NightLog, SimResult
from .schemas import SimBatch


def _night_row(log: dict) -> Night:
    """The nights row of a schema-2 log. Raises LogError(422) for a log that does not validate or
    whose parts have the wrong types (a hunter row without "t", non-numeric players, ...)."""
    lg.validate_v2(log)
    try:
        run, outcome = log["run"], log["outcome"]
        result = outcome["result"]
        ms = [
            h["decision"]["ms"]
            for h in log["hunter"]
            if isinstance(h, dict) and isinstance(h.get("decision"), dict) and isinstance(h["decision"].get("ms"), (int, float))
        ]
        return Night(
            run_id=run["runId"],
            night=run["night"],
            started_at=int(run.get("startedAt") or 0),
            server="",
            place_version=0,
            objective="",
            condition=run["condition"][:32],
            hunter_mode=run["mode"][:16],
            outcome=result[:16],
            won=result in ("Win", "Survived", "Complete"),
            duration_s=float(outcome.get("duration") or 0),
            progress=int(outcome.get("progress") or 0),
            goal=int(outcome.get("goal") or run.get("goal") or 0),
            downs=sum(1 for e in log["events"] if isinstance(e, dict) and e.get("kind") == "down"),
            players=int(run.get("players") or 0),
            avg_plan_ms=sum(ms) / len(ms) if ms else 0.0,
            max_plan_ms=float(max(ms, default=0.0)),
            payload={"run": run, "outcome": outcome},
            schema=2,
            source=run["source"][:16],
            map_id=str(run["mapId"])[:32] if run.get("mapId") is not None else None,
            git_commit=str(run["gitCommit"])[:64] if run.get("gitCommit") is not None else None,
            mean_truth_mass=lg.truth_mass(log),
            afk=lg.is_afk(log),
        )
    except Exception as e:  # bad input must be a 422 the game drops, never a 500 it retries forever
        raise lg.LogError(422, f"malformed log ({type(e).__name__}: {str(e)[:120]})")


def prepare_v2(logs: list) -> list[Night]:
    """Nights rows for every log, or HTTPException(422) naming the first bad one. Nothing is stored
    until every log of the request has passed."""
    rows = []
    for i, log in enumerate(logs):
        try:
            rows.append(_night_row(log))
        except lg.LogError as e:
            raise HTTPException(status_code=e.status, detail=f"log {i}: {e.detail}" if len(logs) > 1 else e.detail)
    return rows


def store_v2(session, log: dict, row: Night | None = None) -> bool:
    """Stores one schema-2 log (a nights row plus its gzipped log). False if already stored."""
    if row is None:
        row = prepare_v2([log])[0]
    if session.scalar(select(Night.id).where(Night.run_id == row.run_id, Night.night == row.night, Night.schema == 2)):
        return False
    session.add(row)
    try:
        session.flush()
        session.add(NightLog(night_id=row.id, gz=lg.compress(log)))
        session.commit()
        return True
    except IntegrityError:
        session.rollback()
        return False
    except DataError as e:  # e.g. a number too large for its column; a DB outage stays a 500 the game retries
        session.rollback()
        raise HTTPException(status_code=422, detail=f"log not storable ({type(e).__name__})")


def store_many_v2(session, logs: list) -> int:
    rows = prepare_v2(logs)
    return sum(store_v2(session, log, row) for log, row in zip(logs, rows))


def store_sim(session, batch: SimBatch) -> dict:
    """Rows go in one transaction; keys already stored (or repeated in the batch) are skipped."""
    keys = {(r.experiment, r.gitCommit, r.brain, r.bot, r.mapId, r.seed) for r in batch.rows}
    existing = set()
    if keys:
        for exp, commit in {(k[0], k[1]) for k in keys}:
            existing.update(
                tuple(row) for row in session.execute(
                    select(SimResult.experiment, SimResult.git_commit, SimResult.brain, SimResult.bot, SimResult.map_id, SimResult.seed)
                    .where(SimResult.experiment == exp, SimResult.git_commit == commit)
                ).all()
            )
    for log in batch.logs:
        if isinstance(log.get("run"), dict):
            log["run"]["source"] = "sim"
    prepared = prepare_v2(batch.logs)  # a bad log fails the request before any row is stored
    rows = duplicate_rows = 0
    fresh = []
    for r in batch.rows:
        key = (r.experiment, r.gitCommit, r.brain, r.bot, r.mapId, r.seed)
        if key in existing:
            duplicate_rows += 1
            continue
        existing.add(key)
        fresh.append(
            SimResult(
                experiment=r.experiment, git_commit=r.gitCommit, dirty=r.dirty, brain=r.brain, bot=r.bot,
                map_id=r.mapId, seed=r.seed, players=r.players, catch=r.catch, first_catch_t=r.firstCatchT,
                duration=r.duration,
                mean_truth_mass=r.meanTruthMass, mean_entropy=r.meanEntropy, mean_ms=r.meanMs, mean_sims=r.meanSims,
            )
        )
    try:
        session.add_all(fresh)
        session.commit()
        rows = len(fresh)
    except IntegrityError:  # a concurrent request stored some of them: fall back to one savepoint per row
        session.rollback()
        for obj in fresh:
            obj = SimResult(**{c.key: getattr(obj, c.key) for c in SimResult.__table__.columns if c.key not in ("id", "received_at")})
            try:
                with session.begin_nested():
                    session.add(obj)
                rows += 1
            except IntegrityError:
                duplicate_rows += 1
        session.commit()
    stored = sum(store_v2(session, log, row) for log, row in zip(batch.logs, prepared))
    return {"rows": rows, "duplicateRows": duplicate_rows, "logs": stored, "duplicateLogs": len(batch.logs) - stored}
