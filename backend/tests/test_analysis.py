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
    # make_log: masses 0.5 at t=0 and 0 at t=1, both in bin 0 -> 0.25 per condition (3 nights each)
    tot = body["truth_mass_over_time"]
    assert tot["bin_s"] == 15 and tot["human"]["pomcp"] == [[0, pytest.approx(0.25), 6]]
    for name in ("catch", "survival", "truthmass", "ladder"):
        f = client.get(f"/v1/report/figures/{name}.png")
        assert f.status_code == 200 and f.headers["content-type"] == "image/png"
        assert f.content[:4] == b"\x89PNG"
    assert client.get("/v1/report/figures/nope.png").status_code == 404


def test_report_empty_db(client):
    assert client.get("/v1/report").status_code == 200
    assert client.get("/v1/report/figures/catch.png").content[:4] == b"\x89PNG"


def test_logrank_none_when_not_computable():
    assert an.logrank([([1, 2], [False, False]), ([3, 4], [False, False])]) is None
    assert an.logrank([([1, 2], [True, True])]) is None


def test_mcnemar_detail_fields():
    d = an.mcnemar_detail([1, 1, 0, 0], [1, 0, 0, 0])
    assert (d["test"], d["n10"], d["n01"]) == ("exact", 1, 0)
    assert an.mcnemar_detail([1] * 30 + [0] * 5, [0] * 30 + [1] * 5)["test"] == "chi2"


def _post_sim(client, rows):
    r = client.post("/v1/sim", json={"rows": rows}, headers={"X-Api-Key": "a"})
    assert r.status_code == 200, r.text


def _row(brain, seed, catch, commit="c1", t=None):
    return {"experiment": "e1", "gitCommit": commit, "brain": brain, "bot": "wander", "mapId": "m1", "seed": seed,
            "catch": catch, "firstCatchT": t}


def test_ci_matches_its_own_point_estimate(client):
    # 2 players, 1 caught every night: catch rate 0.5, caught-any 1.0
    _post_sim(client, [_row("rule", s, 1, t=10.0) for s in range(10)])
    cell = client.get("/v1/report").json()["sim"]["e1@c1"]["m1"]["wander"]["rule"]
    assert cell["catch_rate"] == pytest.approx(0.5)
    lo, hi = cell["catch_rate_ci95"]
    assert lo <= 0.5 <= hi
    assert cell["caught_any_rate"] == 1.0
    lo, hi = cell["caught_any_ci95"]
    assert lo <= 1.0 <= hi and lo > 0.5


def test_commits_are_not_pooled_or_cross_paired(client):
    # c1: pomcp catches on every seed, rule never. c2 (newer): the reverse.
    _post_sim(client, [_row("rule", s, 0) for s in range(6)] + [_row("pomcp", s, 1, t=5.0) for s in range(6)])
    _post_sim(client, [_row("rule", s, 1, "c2", 5.0) for s in range(6)] + [_row("pomcp", s, 0, "c2") for s in range(6)])
    body = client.get("/v1/report").json()
    assert list(body["sim"]) == ["e1@c2"]  # newest by row id
    assert body["meta"]["sim_available"] == ["e1@c1", "e1@c2"]
    c2 = body["sim"]["e1@c2"]["m1"]["wander"]
    assert c2["pomcp"]["n"] == 6 and c2["pomcp"]["catch_rate"] == 0.0
    assert c2["pomcp"]["mcnemar_vs_rule"]["n01"] == 6 and c2["pomcp"]["mcnemar_vs_rule"]["pairs"] == 6
    old = client.get("/v1/report", params={"experiment": "e1", "commit": "c1"}).json()
    c1 = old["sim"]["e1@c1"]["m1"]["wander"]
    assert c1["pomcp"]["catch_rate"] == 0.5 and c1["pomcp"]["mcnemar_vs_rule"]["n10"] == 6
    assert client.get("/v1/report/figures/catch.png", params={"commit": "c1"}).status_code == 200


def test_holm_hand_value():
    # 0.01*3, then 0.03*2 = 0.06, then 0.04*1 lifted to 0.06 so the order never turns round
    assert an.holm([0.04, 0.01, 0.03]) == pytest.approx([0.06, 0.03, 0.06])
    assert an.holm([0.9, 0.8]) == [1.0, 1.0] and an.holm([]) == []


def test_report_adjusts_p_within_one_question(client):
    # belief beats rule on 6 of 6 nights (exact p = 1/32), pomcp and pomcp+fit tie with it
    _post_sim(client, [_row(b, s, int(b in ("belief", "oracle")), t=5.0 if b in ("belief", "oracle") else None)
                       for b in ("rule", "belief", "pomcp", "pomcp+fit", "oracle") for s in range(6)])
    cell = client.get("/v1/report").json()["sim"]["e1@c1"]["m1"]["wander"]
    assert cell["belief"]["mcnemar_vs_rule"]["p"] == pytest.approx(1 / 32)
    assert cell["belief"]["mcnemar_vs_rule"]["p_holm"] == pytest.approx(2 / 32)  # with pomcp; not pomcp+fit or oracle
    assert cell["oracle"]["mcnemar_vs_rule"]["p_holm"] == pytest.approx(1 / 32)


def test_truth_mass_keeps_the_nights_of_one_commit_apart(client):
    # game-n1 and game-n4 run on the same commit: right about the player on night 1, wrong on night 4
    for name, night, nodes in (("game-n1", 1, (5, 5)), ("game-n4", 4, (7, 7))):
        log = make_log(run_id="sim-c1-m1-pomcp-wander-1", night=night, player_nodes=nodes, gitCommit="c1", mapId="m1")
        body = {"rows": [{**_row("pomcp", 1, 0), "experiment": name}], "logs": [log]}
        assert client.post("/v1/sim", json=body, headers={"X-Api-Key": "a"}).status_code == 200
    for name, mass in (("game-n1", 0.5), ("game-n4", 0.0)):
        rep = client.get("/v1/report", params={"experiment": name}).json()
        assert rep["truth_mass_over_time"]["sim"]["m1"]["pomcp"] == [[0, pytest.approx(mass), 2]]


def test_human_survival_uses_first_down_event(client):
    # make_log: down event at t=0.5, duration 12.5; second log has no down -> censored at its duration
    quiet = make_log(run_id="run-h-quiet", night=1, condition="rule")
    quiet["events"] = []
    hit = make_log(run_id="run-h-hit", night=1, condition="rule", result="Caught")
    v1 = {"nights": [quiet, hit]}
    assert client.post("/v1/nights", json=v1, headers={"X-Api-Key": "g"}).status_code == 200
    body = client.get("/v1/report").json()
    assert body["survival"]["human"]["rule"] == [[0.5, 0.5]]  # first down at 0.5s, not duration 12.5
    assert body["meta"]["survival_human_excluded_untimed"] == 0


def test_human_v1_nights_excluded_from_survival(client, tmp_path):
    import json
    import sqlite3
    from pathlib import Path

    record = json.loads((Path(__file__).parent / "fixtures" / "night_record.json").read_text())
    assert client.post("/v1/nights", json={"nights": [record]}, headers={"X-Api-Key": "g"}).status_code == 200
    con = sqlite3.connect(tmp_path / "t.db")  # only closed-playtest nights count as human play
    con.execute("UPDATE nights SET source = 'closed', hunter_mode = 'experiment'")
    con.commit()
    con.close()
    body = client.get("/v1/report").json()
    assert body["survival"]["human"] == {}
    assert body["meta"]["survival_human_excluded_untimed"] == 1
    assert body["meta"]["human_nights"] == 1


def test_sim_players_come_from_the_row(client):
    _post_sim(client, [dict(_row("rule", s, 3, t=10.0), players=3) for s in range(4)])
    cell = client.get("/v1/report").json()["sim"]["e1@c1"]["m1"]["wander"]["rule"]
    assert cell["catch_rate"] == 1.0  # 3 of 3, not capped at 2 of 2
    r = client.post("/v1/sim", json={"rows": [dict(_row("rule", 9, 3), players=2)]}, headers={"X-Api-Key": "a"})
    assert r.status_code == 422  # catch > players is rejected at the door


def test_catch_over_players_rows_are_counted_not_capped(client):
    from app.db import SimResult

    _post_sim(client, [_row("rule", s, 1, t=10.0) for s in range(4)])
    with client.app.state.Session() as s:  # a row that slipped in some other way
        s.add(SimResult(experiment="e1", git_commit="c1", brain="rule", bot="wander", map_id="m1", seed=99,
                        players=2, catch=5))
        s.commit()
    body = client.get("/v1/report").json()
    assert body["meta"]["sim_rows_catch_gt_players"] == 1
    assert body["sim"]["e1@c1"]["m1"]["wander"]["rule"]["n"] == 4


def test_sim_survival_per_map_censored_at_own_duration(client):
    # m1: seed 0 no catch, night ended at 20 s (quota win); seed 1 caught at 50 s.
    # Censored at 20 s, seed 0 is out of the risk set at 50 s, so S(50) = 0 (not 0.5).
    rows = [dict(_row("rule", 0, 0), duration=20.0), dict(_row("rule", 1, 1, t=50.0), duration=50.0),
            dict(_row("rule", 0, 1, t=5.0), mapId="m2", duration=5.0)]
    _post_sim(client, rows)
    surv = client.get("/v1/report").json()["survival"]
    assert surv["sim"] == {"m1": {"rule": [[50.0, 0.0]]}, "m2": {"rule": [[5.0, 0.0]]}}
    assert set(surv["logrank_p_sim"]) == {"m1", "m2"}
    assert surv["night_length_s"] == 50.0


def test_truth_mass_split_per_map(client):
    _post_sim(client, [dict(_row("pomcp", 0, 0), meanTruthMass=0.2), dict(_row("pomcp", 0, 0), mapId="m2", meanTruthMass=0.4)])
    body = client.get("/v1/report").json()
    assert body["truth_mass_by_map"] == {"m1": {"pomcp": 0.2}, "m2": {"pomcp": 0.4}}
    assert body["truth_mass"]["pomcp"] == pytest.approx(0.3)


def test_report_is_cached_until_new_data(client):
    post = lambda rows: client.post("/v1/sim", json={"rows": rows}, headers={"X-Api-Key": "a"})
    assert post([_sim("rule", 1, 0, None)]).status_code == 200
    first = client.get("/v1/report").json()
    assert client.get("/v1/report").json()["meta"]["generated_at"] == first["meta"]["generated_at"]  # cached
    assert post([_sim("rule", 2, 1, 10.0)]).status_code == 200
    again = client.get("/v1/report").json()
    assert again["meta"]["sim_rows"] == 2 and again["meta"]["generated_at"] != first["meta"]["generated_at"]


def test_main_experiment_is_the_default(client):
    side = dict(_sim("rule", 1, 0, None), experiment="heldout", gitCommit="c2")
    main = dict(_sim("rule", 1, 1, 5.0), experiment="main", gitCommit="c1")
    assert client.post("/v1/sim", json={"rows": [main, side]}, headers={"X-Api-Key": "a"}).status_code == 200
    meta = client.get("/v1/report").json()["meta"]
    assert meta["sim_selected"] == "main@c1"  # the newer heldout rows do not replace it
    assert client.get("/v1/report?experiment=heldout").json()["meta"]["sim_selected"] == "heldout@c2"
    game = dict(_sim("rule", 1, 1, 5.0), experiment="game-n1", gitCommit="c0")
    assert client.post("/v1/sim", json={"rows": [game]}, headers={"X-Api-Key": "a"}).status_code == 200
    assert client.get("/v1/report").json()["meta"]["sim_selected"] == "game-n1@c0"  # the game's own rules come first


def test_report_is_gzipped(client):
    assert client.post("/v1/sim", json={"rows": [_sim("rule", s, s % 2, None) for s in range(1, 40)]}, headers={"X-Api-Key": "a"}).status_code == 200
    r = client.get("/v1/report", headers={"Accept-Encoding": "gzip"})
    assert r.status_code == 200 and r.headers.get("content-encoding") == "gzip"
