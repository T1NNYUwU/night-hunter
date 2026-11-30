import pytest
from fastapi.testclient import TestClient

from app import analysis as an
from app.main import create_app
from tests.test_logs import make_log


def test_mcnemar_hand_value():
    stat, p = an.mcnemar_paired([1, 1, 0, 0], [1, 0, 0, 0])  # one discordant pair: exact p = 1
    assert p == pytest.approx(1.0)
    assert an.mcnemar_paired([1] * 10 + [0] * 2, [0] * 10 + [0] * 2)[1] < 0.01
    assert an.mcnemar_paired([1, 0], [1, 0]) == (0.0, 1.0)


def test_mcnemar_large_uses_chi_square():
    a = [1] * 30 + [0] * 5
    b = [0] * 30 + [1] * 5
    stat, p = an.mcnemar_paired(a, b)
    assert stat == pytest.approx((abs(30 - 5) - 1) ** 2 / 35)
    assert p < 0.001


def test_gap_closed():
    assert an.gap_closed(50, 10, 90) == pytest.approx(0.5)
    assert an.gap_closed(5, 10, 10) is None


def test_kaplan_meier_hand_values():
    km = an.kaplan_meier([1, 2, 3], [True, True, True])
    assert [t for t, _ in km] == [1, 2, 3]
    assert [s for _, s in km] == pytest.approx([2 / 3, 1 / 3, 0.0])


def test_kaplan_meier_censoring_reduces_risk_set():
    km = an.kaplan_meier([1, 2, 3], [True, False, True])
    assert [s for _, s in km] == pytest.approx([2 / 3, 0.0])


def test_logrank_separates_groups():
    fast = ([1, 2, 3, 4, 5, 6], [True] * 6)
    slow = ([20, 21, 22, 23, 24, 25], [True] * 6)
    assert an.logrank([fast, slow]) < 0.01
    assert an.logrank([fast, fast]) == pytest.approx(1.0)


def test_sim_to_real_spearman():
    sim = [{"brain": b, "catch_rate": r} for b, r in (("rule", .1), ("belief", .3), ("pomcp", .5), ("random", .0))]
    hum = [{"condition": b, "catch_rate": r} for b, r in (("rule", .2), ("belief", .4), ("pomcp", .6))]
    out = an.sim_to_real(sim, hum)
    assert out["spearman"] == pytest.approx(1.0)
    assert out["conditions"]["pomcp"] == {"sim": 0.5, "human": 0.6}
    assert "random" not in out["conditions"] or out["conditions"]["random"]["human"] is None
    assert an.sim_to_real(sim[:2], hum[:2])["spearman"] is None


def test_mixed_logit_small_data_returns_note():
    out = an.mixed_logit([{"condition": "rule", "run_id": "a", "caught": True}])
    assert out == {} or "note" in out
    assert "note" in out


def test_mixed_logit_fits():
    rows = []
    for i in range(60):
        cond = "rule" if i % 2 else "pomcp"
        rows.append({"condition": cond, "run_id": f"r{i % 12}", "caught": (i % 5 != 0) if cond == "pomcp" else (i % 5 == 0)})
    out = an.mixed_logit(rows)
    assert out["reference"] == "rule"
    assert "pomcp" in out["effects"]


@pytest.fixture
def client(tmp_path):
    return TestClient(create_app(f"sqlite:///{tmp_path / 't.db'}", game_key="g", admin_key="a"))


def _sim(brain, seed, catch, t):
    return {"experiment": "e1", "gitCommit": "c1", "brain": brain, "bot": "wander", "mapId": "m1", "seed": seed,
            "catch": catch, "firstCatchT": t, "meanTruthMass": 0.4}


def test_report_endpoint_and_figures(client):
    rows = [_sim(b, s, (s + i) % 3 == 0, 30.0 if (s + i) % 3 == 0 else None)
            for i, b in enumerate(("rule", "pomcp", "random", "oracle")) for s in range(6)]
    for r in rows:
        r["catch"] = int(r["catch"])
    assert client.post("/v1/sim", json={"rows": rows}, headers={"X-Api-Key": "a"}).status_code == 200
    logs = [make_log(run_id=f"run-h-{i:04d}", night=1, condition="rule" if i % 2 else "pomcp",
                     result="Survived" if i % 3 else "Caught") for i in range(6)]
    assert client.post("/v1/nights", json={"nights": logs}, headers={"X-Api-Key": "g"}).status_code == 200
    r = client.get("/v1/report")
    assert r.status_code == 200
    body = r.json()
    assert {"sim", "human", "sim_to_real", "survival", "meta"} <= set(body)
    assert body["meta"]["sim_rows"] == 24
    for name in ("catch", "survival", "truthmass", "ladder"):
        f = client.get(f"/v1/report/figures/{name}.png")
        assert f.status_code == 200 and f.headers["content-type"] == "image/png"
        assert f.content[:4] == b"\x89PNG"
    assert client.get("/v1/report/figures/nope.png").status_code == 404


def test_report_empty_db(client):
    assert client.get("/v1/report").status_code == 200
    assert client.get("/v1/report/figures/catch.png").content[:4] == b"\x89PNG"
