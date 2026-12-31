import gzip
import json
from pathlib import Path

import pytest
from fastapi.testclient import TestClient
from sqlalchemy import select

from app import logs as lg
from app.db import Night, NightLog, SimResult
from app.main import create_app
from tests.test_logs import gz, make_log

FIXTURES = Path(__file__).parent / "fixtures"
GAME = {"X-Api-Key": "game-key"}
ADMIN = {"X-Api-Key": "admin-key"}
GZIP = {**GAME, "Content-Encoding": "gzip", "Content-Type": "application/json"}


@pytest.fixture
def client(tmp_path):
    app = create_app(f"sqlite:///{tmp_path / 'test.db'}", game_key="game-key", admin_key="admin-key")
    return TestClient(app)


def post_v2(client, payload):
    return client.post("/v1/nights", content=gz(payload), headers=GZIP)


def test_post_v2_gzip_roundtrip(client):
    log = make_log()
    r = post_v2(client, log)
    assert r.status_code == 200, r.text
    assert r.json() == {"stored": 1, "duplicates": 0}
    with client.app.state.Session() as s:
        n = s.scalar(select(Night))
        assert (n.schema, n.source, n.map_id, n.git_commit) == (2, "closed", "mansion-25", "abc123")
        assert n.mean_truth_mass == pytest.approx(0.25)
        assert (n.run_id, n.night, n.condition, n.hunter_mode, n.outcome, n.won, n.players) == (
            "run-v2-0001", 1, "pomcp", "experiment", "Survived", True, 1)
        assert n.duration_s == 12.5 and n.downs == 1
        assert set(n.payload) == {"run", "outcome"}
        assert lg.decompress(s.scalar(select(NightLog)).gz) == log


def test_post_v2_batch_and_plain_json(client):
    r = post_v2(client, {"nights": [make_log("run-a-00001"), make_log("run-b-00001")]})
    assert r.json() == {"stored": 2, "duplicates": 0}
    r = client.post("/v1/nights", content=json.dumps(make_log("run-c-00001")), headers={**GAME, "Content-Type": "application/json"})
    assert r.json() == {"stored": 1, "duplicates": 0}


def test_v1_still_accepted(client):
    record = json.loads((FIXTURES / "night_record.json").read_text())
    r = client.post("/v1/nights", json={"nights": [record]}, headers=GAME)
    assert r.status_code == 200 and r.json()["stored"] == 1
    bad = dict(record, night=99)
    assert client.post("/v1/nights", json={"nights": [bad]}, headers=GAME).status_code == 422
    other = dict(record, runId="another-run-0001")
    r = client.post("/v1/nights", content=gz({"nights": [other]}), headers=GZIP)
    assert r.json()["stored"] == 1


def test_duplicate_night_is_idempotent(client):
    assert post_v2(client, make_log()).json()["stored"] == 1
    assert post_v2(client, make_log()).json() == {"stored": 0, "duplicates": 1}
    assert client.get("/v1/stats").json()["totalNights"] == 1


def test_aborted_night_accepted(client):
    r = post_v2(client, make_log(result="aborted"))
    assert r.status_code == 200 and r.json()["stored"] == 1


def test_v2_validation_and_limits(client):
    bad = make_log()
    bad["outcome"] = {"duration": 3}
    assert post_v2(client, bad).status_code == 422
    assert client.post("/v1/nights", content=b"not gzip", headers=GZIP).status_code == 400
    assert client.post("/v1/nights", content=gz(make_log()), headers={"Content-Encoding": "gzip"}).status_code == 401


def test_decompressed_cap_is_413(client):
    big = gzip.compress(b'{"x":"' + b"a" * 21_000_000 + b'"}')
    assert len(big) < 2_000_000
    assert client.post("/v1/nights", content=big, headers=GZIP).status_code == 413


def sim_row(seed=1, **kw):
    row = {"experiment": "smoke", "gitCommit": "abc123", "dirty": False, "brain": "pomcp", "bot": "hider",
           "mapId": "mansion-25", "seed": seed, "catch": 1, "firstCatchT": 42.5, "meanTruthMass": 0.3,
           "meanEntropy": 1.2, "meanMs": 3.0, "meanSims": 200}
    row.update(kw)
    return row


def test_sim_rows_stored(client):
    body = {"rows": [sim_row(1), sim_row(2, firstCatchT=None, meanSims=None)],
            "logs": [make_log("sim-smoke-1", source="sim", seed=1)]}
    r = client.post("/v1/sim", content=gz(body), headers={**ADMIN, "Content-Encoding": "gzip"})
    assert r.status_code == 200, r.text
    assert r.json() == {"rows": 2, "duplicateRows": 0, "logs": 1, "duplicateLogs": 0}
    r = client.post("/v1/sim", json=body, headers=ADMIN)  # a re-sent batch changes nothing
    assert r.json() == {"rows": 0, "duplicateRows": 2, "logs": 0, "duplicateLogs": 1}
    with client.app.state.Session() as s:
        rows = s.scalars(select(SimResult).order_by(SimResult.seed)).all()
        assert [(x.seed, x.catch, x.first_catch_t, x.mean_sims, x.map_id) for x in rows] == [
            (1, 1, 42.5, 200, "mansion-25"), (2, 1, None, None, "mansion-25")]
        assert s.scalar(select(Night).where(Night.source == "sim")).run_id == "sim-smoke-1"


def test_sim_requires_admin_key(client):
    assert client.post("/v1/sim", json={"rows": []}, headers=GAME).status_code == 401
    assert client.post("/v1/sim", json={"rows": [{"experiment": "x"}]}, headers=ADMIN).status_code == 422


def test_migrate_adds_columns_to_old_nights_table(tmp_path):
    import sqlite3

    from app.db import make_sessionmaker

    path = tmp_path / "old.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE nights (id INTEGER PRIMARY KEY, run_id VARCHAR(64), night INTEGER)")
    con.execute("INSERT INTO nights (run_id, night) VALUES ('old', 1)")
    con.commit()
    con.close()
    make_sessionmaker(f"sqlite:///{path}")
    make_sessionmaker(f"sqlite:///{path}")  # idempotent
    con = sqlite3.connect(path)
    assert con.execute("SELECT schema, source, map_id FROM nights").fetchall() == [(1, "public", None)]


def test_sim_and_aborted_nights_do_not_change_stats(client):
    post_v2(client, make_log("run-real-001", condition="pomcp"))
    before = client.get("/v1/stats").json()
    post_v2(client, make_log("run-abort-01", result="aborted", condition="pomcp"))
    client.post("/v1/sim", json={"rows": [], "logs": [make_log("sim-abc1234-m-pomcp-hider-1", source="sim", condition="pomcp", result="Fail")]}, headers=ADMIN)
    after = client.get("/v1/stats").json()
    assert after == before
    assert after["totalNights"] == 1 and after["conditions"]["pomcp"]["wins"] == 1
    assert client.get("/").status_code == 200
    human = client.get("/v1/runs?source=human").json()
    assert {r["source"] for r in human} == {"closed"} and len(human) == 2  # the real night and the aborted one, not the sim
    assert {r["source"] for r in client.get("/v1/runs?source=sim").json()} == {"sim"}


def test_long_run_id_is_rejected(client):
    assert post_v2(client, make_log("x" * 65)).status_code == 422
    assert post_v2(client, make_log("x" * 64)).status_code == 200


def test_sim_logs_from_different_commits_both_stored(client):
    logs = [make_log(f"sim-{c}-m-pomcp-hider-1", source="sim", gitCommit=c) for c in ("aaaaaaa", "bbbbbbb")]
    r = client.post("/v1/sim", json={"rows": [sim_row(1), sim_row(1)], "logs": logs}, headers=ADMIN)
    assert r.json() == {"rows": 1, "duplicateRows": 1, "logs": 2, "duplicateLogs": 0}


def test_gzip_body_without_content_encoding_is_accepted(client):
    r = client.post("/v1/nights", content=gz(make_log()), headers={**GAME, "Content-Type": "application/json"})
    assert r.status_code == 200, r.text
    assert r.json() == {"stored": 1, "duplicates": 0}


def test_malformed_v2_logs_are_422_not_500(tmp_path):
    client = TestClient(
        create_app(f"sqlite:///{tmp_path / 'm.db'}", game_key="game-key", admin_key="admin-key"),
        raise_server_exceptions=False,
    )
    no_t = make_log("run-no-t-0001")
    del no_t["hunter"][0]["t"]
    r = post_v2(client, no_t)
    assert r.status_code == 422, r.text
    assert "malformed log" in r.json()["detail"] and "KeyError" in r.json()["detail"]

    bad_players = make_log("run-players-1", players="two")
    r = post_v2(client, bad_players)
    assert r.status_code == 422, r.text
    assert "ValueError" in r.json()["detail"]

    # a batch with one bad log stores nothing and names the bad one
    r = post_v2(client, {"nights": [make_log("run-good-0001"), no_t]})
    assert r.status_code == 422 and r.json()["detail"].startswith("log 1:")
    assert client.get("/v1/stats").json()["totalNights"] == 0

    # the same through /v1/sim: the rows are not stored either
    r = client.post("/v1/sim", json={"rows": [sim_row(1)], "logs": [no_t]}, headers=ADMIN)
    assert r.status_code == 422, r.text
    with client.app.state.Session() as s:
        assert s.scalar(select(SimResult)) is None


def test_migrate_adds_players_and_duration_to_old_sim_results(tmp_path):
    import sqlite3

    from app.db import make_sessionmaker

    path = tmp_path / "old_sim.db"
    con = sqlite3.connect(path)
    con.execute("CREATE TABLE sim_results (id INTEGER PRIMARY KEY, experiment VARCHAR(64), git_commit VARCHAR(64), "
                "dirty BOOLEAN, brain VARCHAR(32), bot VARCHAR(32), map_id VARCHAR(32), seed INTEGER, catch INTEGER, "
                "first_catch_t FLOAT, mean_truth_mass FLOAT, mean_entropy FLOAT, mean_ms FLOAT, mean_sims FLOAT, received_at DATETIME)")
    con.execute("INSERT INTO sim_results (experiment, git_commit, brain, bot, map_id, seed, catch) VALUES ('e','c','rule','hider','m',1,1)")
    con.commit()
    con.close()
    make_sessionmaker(f"sqlite:///{path}")
    make_sessionmaker(f"sqlite:///{path}")  # idempotent
    con = sqlite3.connect(path)
    assert con.execute("SELECT players, duration FROM sim_results").fetchall() == [(2, None)]


def test_sim_row_players_and_duration_stored(client):
    r = client.post("/v1/sim", json={"rows": [sim_row(1, players=3, catch=2, duration=61.5)]}, headers=ADMIN)
    assert r.status_code == 200, r.text
    with client.app.state.Session() as s:
        row = s.scalar(select(SimResult))
        assert (row.players, row.catch, row.duration) == (3, 2, 61.5)


def test_db_outage_is_retryable_not_422(tmp_path, monkeypatch):
    from sqlalchemy.exc import OperationalError
    from sqlalchemy.orm import Session

    app = create_app(f"sqlite:///{tmp_path / 'test.db'}", game_key="game-key", admin_key="admin-key")
    client = TestClient(app, raise_server_exceptions=False)

    def down(self, *a, **k):
        raise OperationalError("INSERT", {}, Exception("server closed the connection"))

    monkeypatch.setattr(Session, "flush", down)
    assert post_v2(client, make_log()).status_code == 500


def test_v2_log_becomes_training_trajectories():
    from app.graph import load
    from app.train import trajectories_v2

    g = load()
    a = next(n for n in g.nodes[1:] if n.kind == "room")
    b = next(g.nodes[w] for w in g.neighbors[a.id] if g.nodes[w].kind == "room")
    log = make_log(hunter_top=((a.id, 1.0),), player_nodes=(a.id, b.id))
    log["hunter"][0]["node"] = log["hunter"][1]["node"] = a.id
    log["outcome"]["duration"] = 1.0
    log["players"][1]["state"] = "walk"
    (traj,) = trajectories_v2(log, g)
    assert traj == [(a.id, a.room), (a.id, a.room), (b.id, a.room)]
    log["players"][1]["state"] = "down"
    assert trajectories_v2(log, g)[0][-1] == (0, a.room)


def test_holdout_split_follows_player_pseudonym():
    from app.train import split_key

    log = make_log()
    assert split_key(log, "p1", "run-x") == "run-x", "no roster: split by run"
    log["run"]["roster"] = {"p1": {"pid": "abc", "prior": 3}}
    assert split_key(log, "p1", "run-x") == "pid:abc"
    assert split_key(log, "p2", "run-x") == "run-x", "slot without a pid falls back to the run"


def test_stats_count_first_time_and_repeat_players(client):
    a = make_log("run-a-00001")
    a["run"]["roster"] = {"p1": {"pid": "abc", "prior": 0}}
    b = make_log("run-b-00001")
    b["run"]["roster"] = {"p1": {"pid": "abc", "prior": 1}}
    post_v2(client, {"nights": [a, b, make_log("run-c-00001")]})
    players = client.get("/v1/stats").json()["players"]
    assert players == {"trackedNights": 2, "uniquePlayers": 1, "firstNights": 1, "repeatNights": 1}
