"""Fit a new OpponentModel from every stored night and decide whether the game should use it.

Runs from the API (POST /v1/train) or as a daily job:  python -m app.train
Trajectories are split 80/20 by a hash of the player's pseudonym (run.roster pid), so every
night of one person lands on the same side; logs without a roster fall back to the run id. The new model is fitted on the 80% and scored on the 20% it never saw; it becomes the
ACTIVE model (the one Roblox servers download) only if it predicts the held-out players better
than the model in use now (or the uniform walk if there is none).
"""

from __future__ import annotations

import hashlib
import os
from bisect import bisect_right
from datetime import datetime, timezone

from sqlalchemy import func, select, update
from sqlalchemy.orm import Session

from . import logs as lg
from . import opponent_model as om
from .db import HUMAN_NIGHTS, ModelVersion, Night, NightLog, make_sessionmaker
from .graph import load as load_graph

HOLDOUT_SHARE = 0.2
MIN_STEPS = 200


def trajectories_of(payload: dict) -> list[om.Trajectory]:
    rooms = payload.get("hunterRooms") or []
    trajectories = payload.get("trajectories") or {}
    if not isinstance(trajectories, dict):
        return []
    return [list(zip(nodes, rooms)) for nodes in trajectories.values()]


TICK_S = 0.5
GRAPH_MAPS = (None, "mansion-25")  # the backend's house graph; other maps' node ids mean other rooms


def trajectories_v2(log: dict, graph) -> list[om.Trajectory]:
    return [traj for _, traj in slot_trajectories_v2(log, graph)]


def slot_trajectories_v2(log: dict, graph) -> list[tuple[str, om.Trajectory]]:
    """Schema-2 log to the same 0.5 s (node, hunter_room) ticks as v1: per player slot, its node at
    each tick (0 when down or not logged in the last tick), the hunter's room from its newest row."""
    def known(n) -> bool:
        return isinstance(n, int) and 0 < n < len(graph.nodes)

    hunter = sorted((h for h in log.get("hunter") or [] if known(h.get("node"))), key=lambda h: h["t"])
    if not hunter:
        return []
    ht = [h["t"] for h in hunter]
    slots: dict[str, list[dict]] = {}
    for p in log.get("players") or []:
        slots.setdefault(p.get("slot"), []).append(p)
    end = max([(log.get("outcome") or {}).get("duration") or 0] + [p["t"] for rows in slots.values() for p in rows])
    out = []
    for slot, rows in slots.items():
        rows.sort(key=lambda r: r["t"])
        ts = [r["t"] for r in rows]
        traj, t = [], hunter[0]["t"]
        while t <= end:
            room = graph.nodes[hunter[bisect_right(ht, t) - 1]["node"]].room
            i = bisect_right(ts, t) - 1
            r = rows[i] if i >= 0 and t - rows[i]["t"] <= TICK_S else None
            node = r["node"] if r and r.get("state") != "down" and known(r.get("node")) else 0
            traj.append((node, room))
            t += TICK_S
        out.append((slot, traj))
    return out


def is_holdout(key: str) -> bool:
    return hashlib.sha256(key.encode()).digest()[0] < 256 * HOLDOUT_SHARE


def split_key(log: dict, slot: str, run_id: str) -> str:
    """The player's pseudonym when the log has one for this slot, else the run id."""
    entry = ((log.get("run") or {}).get("roster") or {}).get(slot)
    pid = entry.get("pid") if isinstance(entry, dict) else None
    return f"pid:{pid}" if isinstance(pid, str) and pid else run_id


def train(session: Session, min_steps: int = MIN_STEPS) -> dict:
    graph = load_graph()
    train_set: list[om.Trajectory] = []
    holdout_set: list[om.Trajectory] = []
    rows = session.execute(select(Night, NightLog.gz).outerjoin(NightLog, NightLog.night_id == Night.id).where(*HUMAN_NIGHTS)).all()
    nights = [n for n, _ in rows]
    for night, gz in rows:
        if night.schema == 2:
            if gz is None or night.map_id not in GRAPH_MAPS:
                continue
            log = lg.decompress(gz)
            for slot, traj in slot_trajectories_v2(log, graph):
                (holdout_set if is_holdout(split_key(log, slot, night.run_id)) else train_set).append(traj)
        else:
            (holdout_set if is_holdout(night.run_id) else train_set).extend(trajectories_of(night.payload))

    count = session.scalar(select(func.count()).select_from(ModelVersion)) or 0
    version = f"v{count + 1}-{datetime.now(timezone.utc):%Y%m%d-%H%M}"
    model = om.fit(graph, train_set, version)
    if model.samples < min_steps:
        return {"trained": False, "reason": f"only {model.samples} steps (need {min_steps})", "nights": len(nights)}

    active_row = session.scalar(select(ModelVersion).where(ModelVersion.active))
    baseline = om.from_params(active_row.params) if active_row else om.uniform()
    scored_on = "holdout" if holdout_set else "train"
    eval_set = holdout_set or train_set
    new_metrics = om.evaluate(model, graph, eval_set)
    base_metrics = om.evaluate(baseline, graph, eval_set)
    uniform_metrics = om.evaluate(om.uniform(), graph, eval_set)

    better = new_metrics["logLikelihood"] > base_metrics["logLikelihood"]
    activate = better if (holdout_set or active_row) else True
    metrics = {
        "nights": len(nights),
        "trainSteps": model.samples,
        "scoredOn": scored_on,
        "new": new_metrics,
        "baseline": {"version": baseline.version, **base_metrics},
        "uniform": uniform_metrics,
        "activated": activate,
    }
    row = ModelVersion(version=version, samples=model.samples, params=model.to_params(), metrics=metrics, active=False)
    session.add(row)
    session.flush()
    if activate:
        session.execute(update(ModelVersion).where(ModelVersion.id != row.id).values(active=False))
        row.active = True
    session.commit()
    return {"trained": True, "version": version, **metrics}


def main() -> None:
    url = os.environ.get("DATABASE_URL", "sqlite:///./nighthunter.db")
    with make_sessionmaker(url)() as session:
        result = train(session)
    print(result)


if __name__ == "__main__":
    main()
