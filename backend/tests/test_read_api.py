import csv
import io

import pytest
from fastapi.testclient import TestClient

from app.main import create_app
from tests.test_logs import make_log

GAME = {"X-Api-Key": "game-key"}
ADMIN = {"X-Api-Key": "admin-key"}


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(f"sqlite:///{tmp_path / 'test.db'}", game_key="game-key", admin_key="admin-key"))


def post_logs(client, *logs):
    r = client.post("/v1/nights", json={"nights": list(logs)}, headers=GAME)
    assert r.status_code == 200, r.text


def test_runs_filter_by_source_and_shape(client):
    post_logs(
        client,
        make_log(run_id="run-closed-001", night=1),
        make_log(run_id="run-sim-00001", night=2, source="sim", condition="rule"),
    )
    rows = client.get("/v1/runs", params={"source": "sim"}).json()
    assert len(rows) == 1
    row = {k: rows[0][k] for k in ("id", "runId", "night", "source", "condition", "result", "duration", "players", "schema")}
    assert row == {
        "id": rows[0]["id"], "runId": "run-sim-00001", "night": 2, "source": "sim", "condition": "rule",
        "result": "Survived", "duration": 12.5, "players": 1, "schema": 2,
    }
    # extra columns the runs page sorts and filters by
    assert {"meanTruthMass", "mapId", "progress", "goal", "downs", "gitCommit", "receivedAt"} <= rows[0].keys()
    assert isinstance(rows[0]["receivedAt"], str) and isinstance(rows[0]["downs"], int)
    both = client.get("/v1/runs").json()
    assert [r["runId"] for r in both] == ["run-sim-00001", "run-closed-001"]  # newest first
    assert len(client.get("/v1/runs", params={"night": 1}).json()) == 1
    assert len(client.get("/v1/runs", params={"condition": "pomcp"}).json()) == 1
    assert len(client.get("/v1/runs", params={"limit": 1}).json()) == 1
    assert client.get("/v1/runs", params={"limit": 5000}).status_code == 422


def test_runs_carry_objective_progress(client):
    log = make_log(run_id="run-closed-002", night=1)
    log["outcome"].update(progress=2, goal=3)
    post_logs(client, log)
    row = client.get("/v1/runs").json()[0]
    assert (row["progress"], row["goal"]) == (2, 3)


def test_log_fetch_v2_and_404s(client):
    log = make_log()
    post_logs(client, log)
    rid = client.get("/v1/runs").json()[0]["id"]
    got = client.get(f"/v1/runs/{rid}/log")
    assert got.status_code == 200 and got.json() == log
    assert client.get("/v1/runs/9999/log").json() == {"detail": "not found"}
    assert client.get("/v1/runs/9999/log").status_code == 404


def test_log_of_schema1_night_is_404(client):
    import json
    from pathlib import Path

    record = json.loads((Path(__file__).parent / "fixtures" / "night_record.json").read_text())
    assert client.post("/v1/nights", json={"nights": [record]}, headers=GAME).status_code == 200
    run = client.get("/v1/runs").json()[0]
    assert run["schema"] == 1
    r = client.get(f"/v1/runs/{run['id']}/log")
    assert r.status_code == 404 and r.json() == {"detail": "no detailed log (schema 1)"}


def test_csv_headers_and_rows(client):
    post_logs(client, make_log())
    r = client.get("/v1/export/nights.csv")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/csv")
    rows = list(csv.reader(io.StringIO(r.text)))
    assert rows[0] == [
        "id", "run_id", "night", "started_at", "server", "place_version", "objective", "condition", "hunter_mode",
        "outcome", "won", "duration_s", "progress", "goal", "downs", "players", "avg_plan_ms", "max_plan_ms",
        "received_at", "schema", "source", "map_id", "git_commit", "mean_truth_mass", "afk",
    ]
    assert len(rows) == 2 and rows[1][1] == "run-v2-0001"
    s = client.get("/v1/export/sim_results.csv")
    assert next(csv.reader(io.StringIO(s.text))) == [
        "id", "experiment", "git_commit", "dirty", "brain", "bot", "map_id", "seed", "players", "catch", "first_catch_t",
        "duration", "mean_truth_mass", "mean_entropy", "mean_ms", "mean_sims", "received_at",
    ]
    assert client.get("/v1/export/other.csv").status_code == 404


def test_graph_layout(client):
    g = client.get("/v1/graph").json()
    assert len(g["rooms"]) == 25 and len(g["nodes"]) == 52
    hall = g["rooms"][0]
    assert (hall["id"], hall["name"], hall["level"]) == (1, "Entrance Hall", 0)
    assert (hall["x1"], hall["z1"], hall["x2"], hall["z2"]) == (-36, 0, 36, 92)
    assert {r["level"] for r in g["rooms"]} == {-1, 0, 1}
    n26 = next(n for n in g["nodes"] if n["id"] == 26)
    assert (n26["kind"], n26["room"], n26["x"], n26["z"]) == ("hide", 1, -22, 1.85)
    assert sum(n["kind"] == "room" for n in g["nodes"]) == 25


@pytest.mark.parametrize("page", ["runs", "replay", "compare", "report"])
def test_static_pages_served(client, page):
    r = client.get(f"/static/{page}.html")
    assert r.status_code == 200 and r.headers["content-type"].startswith("text/html")
    assert client.get("/static/app.js").status_code == 200
    assert client.get("/static/app.css").status_code == 200
    assert "/static/runs.html" in client.get("/").text


def test_log_fetch_hides_survey_code(client):
    post_logs(client, make_log(surveyCode="AB23CD"))
    rid = client.get("/v1/runs").json()[0]["id"]
    got = client.get(f"/v1/runs/{rid}/log").json()
    assert "surveyCode" not in got["run"] and got["run"]["runId"] == "run-v2-0001"
    from sqlalchemy import select

    from app import logs as lg
    from app.db import Night, NightLog

    with client.app.state.Session() as s:  # the team still has it in the DB
        assert lg.decompress(s.scalar(select(NightLog.gz)))["run"]["surveyCode"] == "AB23CD"
        assert s.scalar(select(Night)).payload["run"]["surveyCode"] == "AB23CD"


def test_only_nights_with_a_drawn_hunter_and_a_willing_player_count(client):
    logs = [make_log(run_id=f"run-count-{i:04d}", night=1) for i in range(3)]
    logs[1]["run"]["mode"] = "story"
    logs[2]["run"]["players"] = 0
    post_logs(client, *logs)
    assert {r["runId"][-1]: r["counted"] for r in client.get("/v1/runs").json()} == {"0": True, "1": False, "2": False}
    assert client.get("/v1/report").json()["meta"]["human_nights"] == 1
