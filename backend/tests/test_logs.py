import gzip
import json

import pytest

from app import logs as lg


def make_log(run_id="run-v2-0001", night=1, result="Survived", hunter_top=((5, 0.5), (6, 0.5)), player_nodes=(5, 7), **run):
    header = {
        "runId": run_id, "source": "closed", "mode": "experiment", "condition": "pomcp", "night": night,
        "mapId": "mansion-25", "players": 1, "gitCommit": "abc123", "configHash": "h", "startedAt": 1_700_000_000,
        "schema": 2, "playerHz": 2,
    }
    header.update(run)
    return {
        "run": header,
        "hunter": [
            {"t": 0.0, "node": 1, "obs": {"noises": [], "quiet": [], "checked": []},
             "belief": {"top": [list(x) for x in hunter_top], "entropy": 1.0},
             "decision": {"target": 5, "reason": "plan", "sims": 200, "bestQ": 1.0, "ms": 2}},
            {"t": 1.0, "node": 2, "obs": {"noises": [], "quiet": [], "checked": []},
             "belief": {"top": [list(x) for x in hunter_top], "entropy": 1.0},
             "decision": {"target": 5, "reason": "plan", "sims": 200, "bestQ": 1.0, "ms": 4}},
        ],
        "players": [
            {"t": 0.0, "slot": "p1", "x": 0, "z": 0, "floor": 1, "yaw": 0, "node": player_nodes[0], "state": "walk", "light": False},
            {"t": 1.0, "slot": "p1", "x": 0, "z": 0, "floor": 1, "yaw": 0, "node": player_nodes[1], "state": "walk", "light": False},
        ],
        "events": [{"t": 0.5, "kind": "down", "who": "p1", "node": 5, "extra": {}}],
        "outcome": {"result": result, "duration": 12.5},
    }


def gz(obj):
    return gzip.compress(json.dumps(obj).encode())


def test_truth_mass_hand_computed():
    # Hunter row 1: player on node 5 -> mass 0.5. Row 2: player on node 7 (not in top) -> 0. Mean 0.25.
    assert lg.truth_mass(make_log()) == pytest.approx(0.25)


def test_truth_mass_ignores_downed_players_and_rows_without_belief():
    log = make_log()
    log["players"][0]["state"] = "down"
    assert lg.truth_mass(log) == pytest.approx(0.0)
    for h in log["hunter"]:
        h["belief"] = None
    assert lg.truth_mass(log) is None


def test_truth_mass_uses_nearest_player_row_not_after_t():
    log = make_log(player_nodes=(7, 5))  # at t=1.0 the player is on 5, at t=0 on 7
    assert lg.truth_mass(log) == pytest.approx(0.25)
    log["players"][1]["t"] = 1.2  # a row after the hunter row (t + 0.05) must not count
    assert lg.truth_mass(log) == pytest.approx(0.0)


def test_decode_gzip_cap():
    body = gzip.compress(b"[" + b"0," * 100 + b"0]")
    assert lg.decode_body(body, "gzip") == [0] * 101
    with pytest.raises(lg.LogError) as e:
        lg.decode_body(body, "gzip", limit=50)
    assert e.value.status == 413
    with pytest.raises(lg.LogError) as e:
        lg.decode_body(b"nope", "gzip")
    assert e.value.status == 400


def test_decode_gzip_without_content_encoding_header():
    body = gzip.compress(json.dumps({"a": 1}).encode())
    assert lg.decode_body(body, None) == {"a": 1}
    assert lg.decode_body(body, "identity") == {"a": 1}
    assert lg.decode_body(b'{"a": 2}', None) == {"a": 2}  # plain JSON still plain
