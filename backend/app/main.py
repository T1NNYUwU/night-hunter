"""Night Hunter telemetry backend.

  POST /v1/nights          game servers send finished nights (X-Api-Key: GAME_API_KEY)
  GET  /v1/params/latest   game servers download the active OpponentModel at start-up
  POST /v1/train           fit a new model from stored nights (X-Api-Key: ADMIN_API_KEY)
  GET  /v1/stats           win rate per hunter condition with 95% CIs and z-tests vs "rule"
  GET  /                   overview page (static/index.html)
  GET  /healthz

Settings (environment): DATABASE_URL, GAME_API_KEY, ADMIN_API_KEY, MAX_BODY_BYTES.
Run:  uvicorn app.main:create_app --factory --port 8000
"""

from __future__ import annotations

import csv
import hmac
import json
import io
import os
import threading
import time
from collections import defaultdict
from contextlib import asynccontextmanager
from functools import lru_cache
from pathlib import Path

from fastapi import Depends, FastAPI, Header, HTTPException, Query, Request
from fastapi.middleware.gzip import GZipMiddleware
from fastapi.staticfiles import StaticFiles
from fastapi.responses import FileResponse, JSONResponse, Response, StreamingResponse
from pydantic import ValidationError
from sqlalchemy import func, select, update
from sqlalchemy.exc import IntegrityError

from . import analysis as an
from . import logs as lg
from . import stats as st
from .db import RESULT_NIGHTS, ModelVersion, Night, NightLog, SimResult, human_code, make_sessionmaker
from .routes_v2 import store_many_v2, store_sim
from .schemas import NightBatch, SimBatch
from .train import train as run_training

BASELINE = "rule"
STATIC_DIR = Path(__file__).parent / "static"
GRAPH_FILE = Path(__file__).parent / "house_graph.json"


@lru_cache(maxsize=1)
def house_layout() -> dict:
    """Rooms (rectangles), node positions, doors and stairs (point lists) of the mansion-25 map, from house_graph.json."""
    data = json.loads(GRAPH_FILE.read_text(encoding="utf-8"))
    rooms, pos = [], {}
    for tok in data["signature"].split(";")[1:]:
        parts = tok.split(":")
        if len(parts) == 3 and parts[1] in ("room", "hide") and parts[0].isdigit():
            x, y, z = (float(v) for v in parts[2].split(","))
            pos[int(parts[0])] = (parts[1], x, y, z)
        elif len(parts) == 3 and parts[2].count(",") == 3:
            x1, z1, x2, z2 = (float(v) for v in parts[2].split(","))
            rooms.append({"id": len(rooms) + 1, "name": parts[0], "level": int(parts[1]),
                          "x1": x1, "z1": z1, "x2": x2, "z2": z2})
    nodes = [{"id": n["id"], "kind": pos[n["id"]][0], "room": n["room"], "x": pos[n["id"]][1],
              "y": pos[n["id"]][2], "z": pos[n["id"]][3]} for n in data["nodes"] if n["id"] in pos]
    return {"mapId": "mansion-25", "rooms": rooms, "nodes": nodes, "passages": data.get("passages", [])}


def create_app(database_url: str | None = None, game_key: str | None = None, admin_key: str | None = None) -> FastAPI:
    database_url = database_url or os.environ.get("DATABASE_URL", "sqlite:///./nighthunter.db")
    game_key = game_key if game_key is not None else os.environ.get("GAME_API_KEY", "")
    admin_key = admin_key if admin_key is not None else os.environ.get("ADMIN_API_KEY", "")
    max_body = int(os.environ.get("MAX_BODY_BYTES", 2_000_000))
    Session = make_sessionmaker(database_url)

    # The report reads every sim row and up to 400 compressed logs (~12 s on Render + Neon), but the data
    # only changes when nights arrive: cache it per data version (row counts and newest ids, one cheap query).
    reports: dict = {}
    report_lock = threading.Lock()  # ponytail: one build at a time; pages ask for the same report together
    # Each Neon round trip costs ~0.2 s from Render, so the data version itself is reused for a short while;
    # writes through this server drop it at once (ponytail: rows written elsewhere show up within VERSION_TTL).
    VERSION_TTL = 30.0
    seen: dict = {}

    def data_version(session) -> tuple:
        if seen and time.monotonic() - seen["at"] < VERSION_TTL:
            return seen["v"]
        sims, nights = select(func.count(SimResult.id), func.max(SimResult.id)).subquery(),             select(func.count(Night.id), func.max(Night.id)).subquery()
        v = tuple(session.execute(select(sims, nights)).one())
        seen.update(at=time.monotonic(), v=v)
        return v

    logs: dict = {}  # a stored night's log never changes: keep the decoded ones (ponytail: bounded by clear at 64)

    def cached_report(session, experiment: str | None, commit: str | None, code: str | None = None) -> dict:
        key = (experiment, commit, code, data_version(session))
        with report_lock:
            if key not in reports:
                if len(reports) > 16:
                    reports.clear()
                reports[key] = an.build_report(session, experiment, commit, code)
            return reports[key]

    @asynccontextmanager
    async def lifespan(_app):
        # A free Render server sleeps when idle: start building the overview's report as soon as it wakes.
        def warm():
            try:
                with Session() as session:
                    cached_report(session, None, None)
            except Exception:  # a cold cache is only slower, never wrong
                pass

        threading.Thread(target=warm, daemon=True).start()
        yield

    app = FastAPI(title="Night Hunter backend", version="1.0", lifespan=lifespan)
    app.state.Session = Session
    app.add_middleware(GZipMiddleware, minimum_size=1000)
    app.mount("/static", StaticFiles(directory=STATIC_DIR), name="static")

    def get_session():
        with Session() as session:
            yield session

    def require(expected: str):
        def check(x_api_key: str | None = Header(default=None)):
            # An empty configured key means "locked", never "open".
            if not expected or not x_api_key or not hmac.compare_digest(x_api_key, expected):
                raise HTTPException(status_code=401, detail="bad or missing X-Api-Key")

        return check

    @app.middleware("http")
    async def limit_body(request: Request, call_next):
        length = request.headers.get("content-length")
        if length and length.isdigit() and int(length) > max_body:
            return JSONResponse({"detail": "body too large"}, status_code=413)
        response = await call_next(request)
        if request.url.path == "/" or request.url.path.startswith("/static/"):
            # pages and their css/js change together on deploy; revalidate (ETag) instead of using a stale cached copy
            response.headers["Cache-Control"] = "no-cache"
        return response

    @app.get("/healthz")
    def healthz():
        return {"ok": True}

    async def raw_body(request: Request) -> tuple[bytes, str | None]:
        return await request.body(), request.headers.get("content-encoding")

    def read_json(body):
        try:
            return lg.decode_body(body[0], body[1])
        except lg.LogError as e:
            raise HTTPException(status_code=e.status, detail=e.detail)

    @app.post("/v1/nights", dependencies=[Depends(require(game_key))])
    def post_nights(body=Depends(raw_body), session=Depends(get_session)):
        data = read_json(body)
        records = data["nights"] if isinstance(data, dict) and isinstance(data.get("nights"), list) else [data]
        if records and all(lg.is_v2(r) for r in records):
            stored = store_many_v2(session, records)
            seen.clear()
            return {"stored": stored, "duplicates": len(records) - stored}
        try:
            batch = NightBatch.model_validate(data)
        except ValidationError as e:
            raise HTTPException(status_code=422, detail=json.loads(e.json()))
        seen.clear()
        return store_v1(session, batch)

    @app.post("/v1/sim", dependencies=[Depends(require(admin_key))])
    def post_sim(body=Depends(raw_body), session=Depends(get_session)):
        try:
            batch = SimBatch.model_validate(read_json(body))
        except ValidationError as e:
            raise HTTPException(status_code=422, detail=json.loads(e.json()))
        seen.clear()
        return store_sim(session, batch)

    def store_v1(session, batch: NightBatch):
        stored, duplicates = 0, 0
        for record in batch.nights:
            row = Night(
                run_id=record.runId,
                night=record.night,
                started_at=record.startedAt,
                server=record.server,
                place_version=record.placeVersion,
                objective=record.objective,
                condition=record.condition,
                hunter_mode=record.hunterMode,
                outcome=record.outcome,
                won=record.won,
                duration_s=record.durationS,
                progress=record.progress,
                goal=record.goal,
                downs=record.downs,
                players=record.playersAtStart,
                avg_plan_ms=record.hunter.avgPlanMs,
                max_plan_ms=record.hunter.maxPlanMs,
                payload=record.model_dump(mode="json", by_alias=True),
            )
            session.add(row)
            try:
                session.commit()
                stored += 1
            except IntegrityError:
                # The game retries a batch after a timeout: the same night may arrive twice.
                session.rollback()
                duplicates += 1
        return {"stored": stored, "duplicates": duplicates}

    @app.get("/v1/graph")
    def get_graph():
        return house_layout()

    @app.get("/v1/params/latest")
    def params_latest(session=Depends(get_session)):
        row = session.scalar(select(ModelVersion).where(ModelVersion.active))
        if not row:
            raise HTTPException(status_code=404, detail="no model trained yet")
        return row.params

    @app.post("/v1/train", dependencies=[Depends(require(admin_key))])
    def post_train(session=Depends(get_session)):
        return run_training(session)

    @app.post("/v1/models/{version}/activate", dependencies=[Depends(require(admin_key))])
    def activate_model(version: str, session=Depends(get_session)):
        """Make a trained version the one Roblox servers download (e.g. a clean-data model that tied)."""
        row = session.scalar(select(ModelVersion).where(ModelVersion.version == version))
        if row is None:
            raise HTTPException(404, f"no model version {version}")
        session.execute(update(ModelVersion).where(ModelVersion.id != row.id).values(active=False))
        row.active = True
        session.commit()
        return {"active": row.version}

    def player_summary(nights) -> dict:
        """Who played, from run.roster pseudonyms (logs from 2026-12-06 on). A player-night is one
        logged player in one night; it is a repeat when that player had begun a logged night before."""
        pids, first, repeat, tracked = set(), 0, 0, 0
        for n in nights:
            entries = lg.roster_entries(n.payload)
            tracked += bool(entries)
            for entry in entries:
                pids.add(entry["pid"])
                if (entry.get("prior") or 0) > 0:
                    repeat += 1
                else:
                    first += 1
        return {"trackedNights": tracked, "uniquePlayers": len(pids), "firstNights": first, "repeatNights": repeat}

    def compute_stats(session, code: str | None = None) -> dict:
        code, codes, this_code = human_code(session, code)
        nights = session.scalars(select(Night).where(*RESULT_NIGHTS, this_code)).all()
        groups: dict[str, list[Night]] = defaultdict(list)
        for n in nights:
            groups[n.condition].append(n)
        conditions = {}
        for name, rows in sorted(groups.items()):
            wins = sum(r.won for r in rows)
            lo, hi = st.wilson(wins, len(rows))
            conditions[name] = {
                "nights": len(rows),
                "runs": len({r.run_id for r in rows}),
                "wins": wins,
                "winRate": wins / len(rows),
                "winRateCi95": [lo, hi],
                "downsPerNight": st.mean([r.downs for r in rows]),
                "avgDurationS": st.mean([r.duration_s for r in rows]),
                "avgPlanMs": st.mean([r.avg_plan_ms for r in rows if r.avg_plan_ms > 0]),
                "maxPlanMs": max((r.max_plan_ms for r in rows), default=0),
                "byNight": {
                    str(k): {"nights": len(v), "wins": sum(r.won for r in v)}
                    for k, v in sorted(_by(rows, lambda r: r.night).items())
                },
            }
        tests = {}
        base = conditions.get(BASELINE)
        if base:
            for name, c in conditions.items():
                if name != BASELINE:
                    z, p = st.two_proportion_z(c["wins"], c["nights"], base["wins"], base["nights"])
                    tests[f"{name} vs {BASELINE}"] = {"z": z, "p": p}
        active = session.scalar(select(ModelVersion).where(ModelVersion.active))
        return {
            "code": code,
            "codes": codes,
            "totalNights": len(nights),
            "conditions": conditions,
            "winRateTests": tests,
            "players": player_summary(nights),
            "activeModel": {"version": active.version, "samples": active.samples, "metrics": active.metrics} if active else None,
        }

    @app.get("/v1/stats")
    def get_stats(code: str | None = None, session=Depends(get_session)):
        return compute_stats(session, code)

    @app.get("/v1/report")
    def get_report(experiment: str | None = None, commit: str | None = None, code: str | None = None, session=Depends(get_session)):
        return cached_report(session, experiment, commit, code)

    @app.get("/v1/report/figures/{name}.png")
    def report_figure(name: str, experiment: str | None = None, commit: str | None = None, code: str | None = None, session=Depends(get_session)):
        if name not in an.FIGURES:
            raise HTTPException(status_code=404, detail="not found")
        return Response(an.render_figure(name, cached_report(session, experiment, commit, code)), media_type="image/png")

    @app.get("/v1/runs")
    def list_runs(
        source: str | None = None,
        condition: str | None = None,
        night: int | None = None,
        limit: int = Query(100, ge=1, le=1000),
        session=Depends(get_session),
    ):
        q = select(Night).order_by(Night.id.desc()).limit(limit)
        if source == "human":  # every real player (closed + public), i.e. not the simulator
            q, source = q.where(Night.source != "sim"), None
        for col, val in ((Night.source, source), (Night.condition, condition), (Night.night, night)):
            if val is not None:
                q = q.where(col == val)
        counted = set(session.scalars(select(Night.id).where(*RESULT_NIGHTS)))

        def out(n):  # schema-2 rows stored before progress/goal were copied keep them only in the payload
            o = (n.payload or {}).get("outcome") if n.schema == 2 else None
            return o if isinstance(o, dict) else {}
        return [
            {
                "id": n.id, "runId": n.run_id, "night": n.night, "source": n.source, "condition": n.condition,
                "result": n.outcome, "duration": n.duration_s, "players": n.players, "schema": n.schema,
                "meanTruthMass": n.mean_truth_mass, "mapId": n.map_id,
                "progress": n.progress or out(n).get("progress") or 0, "goal": n.goal or out(n).get("goal") or 0,
                "downs": n.downs, "afk": bool(n.afk), "counted": n.id in counted, "pids": [e["pid"] for e in lg.roster_entries(n.payload)],
                "gitCommit": n.git_commit, "receivedAt": n.received_at.isoformat() if n.received_at else None,
            }
            for n in session.scalars(q)
        ]

    @app.get("/v1/runs/{night_id}/log")
    def get_run_log(night_id: int, session=Depends(get_session)):
        if night_id in logs:
            return logs[night_id]
        row = session.execute(select(Night.id, NightLog.gz).outerjoin(NightLog, NightLog.night_id == Night.id)
                              .where(Night.id == night_id)).first()
        if row is None:
            raise HTTPException(status_code=404, detail="not found")
        if row.gz is None:
            raise HTTPException(status_code=404, detail="no detailed log (schema 1)")
        log = lg.decompress(row.gz)
        if isinstance(log.get("run"), dict):
            log["run"].pop("surveyCode", None)  # links a survey answer to the logs: team-only (in the DB)
        if len(logs) >= 64:
            logs.clear()
        logs[night_id] = log
        return log

    EXPORTS = {"nights": (Night, {"payload"}), "sim_results": (SimResult, set())}

    @app.get("/v1/export/{filename}")
    def export_csv(filename: str, session=Depends(get_session)):
        name = filename[:-4] if filename.endswith(".csv") else None
        if name not in EXPORTS:
            raise HTTPException(status_code=404, detail="not found")
        model, skip = EXPORTS[name]
        cols = [c.key for c in model.__table__.columns if c.key not in skip]

        def rows():
            buf = io.StringIO()
            w = csv.writer(buf)
            w.writerow(cols)
            yield buf.getvalue()
            for row in session.execute(select(*[getattr(model, c) for c in cols]).order_by(model.id)).yield_per(500):
                buf.seek(0)
                buf.truncate()
                w.writerow(["" if v is None else v for v in row])
                yield buf.getvalue()

        return StreamingResponse(rows(), media_type="text/csv")

    @app.get("/", include_in_schema=False)
    def dashboard():
        return FileResponse(STATIC_DIR / "index.html")

    return app


def _by(rows, key):
    out = defaultdict(list)
    for r in rows:
        out[key(r)].append(r)
    return out
