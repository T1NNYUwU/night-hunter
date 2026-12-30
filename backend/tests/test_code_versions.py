from fastapi.testclient import TestClient

from app.main import create_app
from tests.test_afk import night


def test_versions_of_the_game_are_never_pooled(tmp_path):
    c = TestClient(create_app(f"sqlite:///{tmp_path / 'test.db'}", game_key="g", admin_key="a"))
    old = [night(f"old{i}", step=1.0, gitCommit="aaaaaaa1") for i in range(3)]
    new = [night("new", step=1.0, gitCommit="bbbbbbb2"), night("new-afk", gitCommit="bbbbbbb2")]
    assert c.post("/v1/nights", json={"nights": old + new}, headers={"X-Api-Key": "g"}).json()["stored"] == 5

    meta = c.get("/v1/report").json()["meta"]  # by default the version played last
    assert (meta["human_code"], meta["human_nights"], meta["human_nights_afk"]) == ("bbbbbbb2", 1, 1)
    assert meta["human_codes"] == [{"code": "bbbbbbb2", "nights": 1}, {"code": "aaaaaaa1", "nights": 3}]
    rep = c.get("/v1/report?code=aaaaaaa").json()
    assert (rep["meta"]["human_nights"], rep["meta"]["human_nights_afk"]) == (3, 0)
    assert sum(n for _, _, n in rep["truth_mass_over_time"]["human"]["pomcp"]) == 6  # 3 nights x 2 rows
    assert c.get("/v1/stats").json()["totalNights"] == 1
    assert c.get("/v1/stats?code=aaaaaaa1").json()["totalNights"] == 3
    assert c.get("/v1/stats?code=nope").json()["totalNights"] == 0
