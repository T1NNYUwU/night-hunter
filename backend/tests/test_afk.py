import sqlite3

import pytest
from fastapi.testclient import TestClient

from app import logs as lg
from app.main import create_app
from tests.test_logs import make_log

ROSTER = {"p1": {"pid": "abc", "prior": 0}}


def night(run_id, seconds=100, events=(), state="walk", step=0.0, **run):
    log = make_log(run_id, result="Fail", **run)
    log["players"] = [dict(log["players"][0], t=float(t), x=t * step, state=state) for t in range(seconds + 1)]
    log["events"] = [{"t": 1.0, "kind": k, "who": "p1", "node": 5, "extra": {}} for k in events]
    log["outcome"]["duration"] = float(seconds)
    return log


def test_is_afk():
    assert lg.is_afk(night("a", events=("noise", "down", "catch_try", "search")))
    assert not lg.is_afk(night("a", seconds=80)), "stood still too briefly"
    assert not lg.is_afk(night("a", step=1.0)), "walking"
    assert not lg.is_afk(night("a", state="hidden")), "hiding is playing"
    assert not lg.is_afk(night("a", events=("objective",))), "picked something up"
    two = night("a")
    two["players"] += [dict(p, slot="p2", x=p["t"]) for p in two["players"]]
    assert not lg.is_afk(two), "one of two players moved"
    assert not lg.is_afk(dict(night("a"), players=[]))


@pytest.fixture
def url(tmp_path):
    return f"sqlite:///{tmp_path / 'test.db'}"


def test_afk_nights_are_listed_but_not_counted(url, tmp_path):
    client = TestClient(create_app(url, game_key="g", admin_key="a"))
    logs = [night("run-afk", roster=ROSTER), night("run-played", step=1.0, roster=ROSTER), night("run-old", step=1.0)]
    assert client.post("/v1/nights", json={"nights": logs}, headers={"X-Api-Key": "g"}).json()["stored"] == 3

    def check(c):
        rows = {r["runId"]: (r["afk"], r["pids"]) for r in c.get("/v1/runs").json()}
        assert rows == {"run-afk": (True, ["abc"]), "run-played": (False, ["abc"]), "run-old": (False, [])}
        assert c.get("/v1/stats").json()["totalNights"] == 2
        rep = c.get("/v1/report").json()
        meta = rep["meta"]
        assert (meta["human_nights"], meta["human_nights_afk"], meta["human_players"], meta["human_nights_tracked"]) == (2, 1, 1, 1)
        assert sum(rows for _, _, rows in rep["truth_mass_over_time"]["human"]["pomcp"]) == 4  # 2 nights x 2 rows

    check(client)
    # a database from before the column: judged once at start-up from the stored logs
    con = sqlite3.connect(tmp_path / "test.db")
    con.execute("ALTER TABLE nights DROP COLUMN afk")
    con.commit()
    con.close()
    check(TestClient(create_app(url, game_key="g", admin_key="a")))
