"""Storage of schema-2 logs and simulator rows (used by main.py)."""

from __future__ import annotations

from fastapi import HTTPException
from sqlalchemy import select, tuple_
from sqlalchemy.exc import IntegrityError

from . import logs as lg
from .db import Night, NightLog, SimResult
from .schemas import SimBatch


def store_v2(session, log: dict) -> bool:
    """Stores one schema-2 log (a nights row plus its gzipped log). False if already stored."""
    try:
        lg.validate_v2(log)
    except lg.LogError as e:
        raise HTTPException(status_code=e.status, detail=e.detail)
    run, outcome = log["run"], log["outcome"]
    if session.scalar(select(Night.id).where(Night.run_id == run["runId"], Night.night == run["night"], Night.schema == 2)):
        return False
    result = outcome["result"]
    ms = [
        h["decision"]["ms"]
        for h in log["hunter"]
        if isinstance(h.get("decision"), dict) and isinstance(h["decision"].get("ms"), (int, float))
    ]
    row = Night(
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
        progress=0,
        goal=0,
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
    )
    session.add(row)
    try:
        session.flush()
        session.add(NightLog(night_id=row.id, gz=lg.compress(log)))
        session.commit()
        return True
    except IntegrityError:
        session.rollback()
        return False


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
                map_id=r.mapId, seed=r.seed, catch=r.catch, first_catch_t=r.firstCatchT,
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
    stored = 0
    for log in batch.logs:
        if isinstance(log.get("run"), dict):
            log["run"]["source"] = "sim"
        stored += store_v2(session, log)
    return {"rows": rows, "duplicateRows": duplicate_rows, "logs": stored, "duplicateLogs": len(batch.logs) - stored}
