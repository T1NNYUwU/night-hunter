"""Offline experiment: a conditional-logit player model vs the v2 count table.

Not used by the game. Reads closed-playtest logs (schema 2) saved as JSON files, builds the same
0.5 s ticks the trainer uses, and scores both models on players they never saw (folds split by the
player's pseudonym, else the run id).

Usage: python -m experiments.choice_model <dir with <night id>.json logs>
"""

from __future__ import annotations

import hashlib
import json
import math
import sys
from bisect import bisect_right
from collections import defaultdict
from pathlib import Path

import numpy as np
from scipy.optimize import minimize

from app import opponent_model as om
from app.train import load_graph
from app.train import TICK_S, slot_trajectories_v2, split_key

FOLDS = 5
L2 = 1.0
NEAR_ITEM_STUDS = 4.0  # an objective event this close to a spawned item means that item was taken

FEATURES = [
    # alternative "stay in this node"
    "stay", "stay*moving", "stay*fast", "stay*log_dwell", "stay*item_here", "stay*hunter_here",
    # alternative "move to a neighbour room"
    "toward", "away", "item_closer", "item_farther", "item_closer*hunter_near", "visited",
    # hiding
    "hide", "unhide", "unhide*hunter_dist",
]
IDX = {f: i for i, f in enumerate(FEATURES)}


def room_of(graph_json: dict, x: float, z: float, floor: int) -> int:
    for r in graph_json["rooms"]:
        if r["level"] == floor and r["x1"] <= x <= r["x2"] and r["z1"] <= z <= r["z2"]:
            return r["id"]
    return 0


def tick_rows(log: dict, slot: str, n: int, t0: float) -> list[dict | None]:
    """The player's latest raw row at each tick (state, position)."""
    rows = sorted((p for p in log["players"] if p.get("slot") == slot), key=lambda r: r["t"])
    ts = [r["t"] for r in rows]
    out = []
    for k in range(n):
        t = t0 + k * TICK_S
        i = bisect_right(ts, t) - 1
        out.append(rows[i] if i >= 0 and t - rows[i]["t"] <= TICK_S else None)
    return out


def items_left_by_tick(log: dict, graph_json: dict, n: int, t0: float) -> list[set[int]]:
    """Rooms holding a not-yet-taken item, per tick, and when each item was taken."""
    items = log["run"].get("items") or []
    rooms = [room_of(graph_json, it["x"], it["z"], it.get("floor", 0)) for it in items]
    taken_at = [math.inf] * len(items)
    for e in log["events"]:
        if e["kind"] != "objective":
            continue
        ex, ez = (e.get("extra") or {}).get("x"), (e.get("extra") or {}).get("z")
        if ex is None:
            continue
        best = min(range(len(items)), key=lambda i: (items[i]["x"] - ex) ** 2 + (items[i]["z"] - ez) ** 2, default=None)
        if best is not None and math.hypot(items[best]["x"] - ex, items[best]["z"] - ez) <= NEAR_ITEM_STUDS:
            taken_at[best] = min(taken_at[best], e["t"])
    return [{rooms[i] for i in range(len(items)) if rooms[i] and taken_at[i] > t0 + k * TICK_S} for k in range(n)]


def decisions(log: dict, graph, graph_json: dict):
    """Per slot: list of (candidates, chosen index, feature matrix, v2 context) for every usable tick."""
    hunter = sorted((h for h in log.get("hunter") or [] if isinstance(h.get("node"), int)), key=lambda h: h["t"])
    if not hunter:
        return {}
    t0 = hunter[0]["t"]
    out = {}
    for slot, traj in slot_trajectories_v2(log, graph):
        n = len(traj)
        raw = tick_rows(log, slot, n, t0)
        left = items_left_by_tick(log, graph_json, n, t0)
        dwell, visited, rows = 0, set(), []
        for k in range(n - 1):
            (u, h), (v, _) = traj[k], traj[k + 1]
            if u == 0 or v == 0 or (v != u and v not in graph.neighbors[u]):
                dwell, visited = 0, set()
                continue
            nu = graph.nodes[u]
            visited.add(nu.room)
            r0, r1 = raw[k], raw[k - 2] if k >= 2 else None  # speed over the last second
            speed = math.hypot(r0["x"] - r1["x"], r0["z"] - r1["z"]) / (2 * TICK_S) if r0 and r1 else 0.0
            hd = graph.dist[h][nu.room]
            items = left[k]
            item_d = lambda room: min((graph.dist[room][ir] for ir in items), default=None)  # noqa: E731
            here_d = item_d(nu.room)
            cands = [u] + list(graph.neighbors[u])
            X = np.zeros((len(cands), len(FEATURES)))
            X[0, IDX["stay"]] = 1
            X[0, IDX["stay*moving"]] = speed > 2
            X[0, IDX["stay*fast"]] = bool(r0) and r0.get("state") == "sprint"
            X[0, IDX["stay*log_dwell"]] = math.log1p(dwell * TICK_S)
            X[0, IDX["stay*item_here"]] = here_d == 0 and nu.kind == "room"
            X[0, IDX["stay*hunter_here"]] = hd == 0
            for j, w in enumerate(cands[1:], start=1):
                c = om.category(graph, u, w, h)
                if c in ("toward", "away"):
                    X[j, IDX[c]] = 1
                if c == "hide":
                    X[j, IDX["hide"]] = 1
                if c == "unhide":
                    X[j, IDX["unhide"]] = 1
                    X[j, IDX["unhide*hunter_dist"]] = min(hd, 3)
                if c in ("toward", "away", "side") and here_d is not None:
                    wd = item_d(graph.nodes[w].room)
                    X[j, IDX["item_closer"]] = wd < here_d
                    X[j, IDX["item_farther"]] = wd > here_d
                    X[j, IDX["item_closer*hunter_near"]] = wd < here_d and hd <= 1
                    X[j, IDX["visited"]] = graph.nodes[w].room in visited
            rows.append((u, v, h, cands, cands.index(v), X))
            dwell = dwell + 1 if v == u else 0
        out[slot] = rows
    return out


def nll(theta, data):
    total, grad = 0.0, np.zeros_like(theta)
    for *_, y, X in data:
        s = X @ theta
        s -= s.max()
        p = np.exp(s) / np.exp(s).sum()
        total -= math.log(p[y])
        grad -= X[y] - p @ X
    return total + L2 * theta @ theta / 2, grad + L2 * theta


def fit_logit(data):
    return minimize(nll, np.zeros(len(FEATURES)), args=(data,), jac=True, method="L-BFGS-B").x


def logit_probs(theta, X):
    s = X @ theta
    s -= s.max()
    return np.exp(s) / np.exp(s).sum()


def score(probs_of, data):
    """Mean ln P(actual), and on the ticks where the player changed node: top-1 among moves."""
    ll, hits, moves = [], 0, 0
    for row in data:
        u, v, h, cands, y, X = row
        p = probs_of(row)
        ll.append(math.log(max(p[y], 1e-12)))
        if v != u:
            moves += 1
            hits += int(np.argmax(p[1:]) + 1 == y)
    return float(np.mean(ll)), hits / max(moves, 1), moves


def main() -> None:
    folder = Path(sys.argv[1])
    graph = load_graph()
    graph_json = json.loads((folder / "graph.json").read_text())
    by_key = defaultdict(list)
    for f in sorted(folder.glob("[0-9]*.json")):
        log = json.loads(f.read_text())
        if (log.get("run") or {}).get("mapId") not in (None, "mansion-25"):
            continue
        for slot, rows in decisions(log, graph, graph_json).items():
            by_key[split_key(log, slot, log["run"]["runId"])].extend(rows)
    keys = sorted(by_key)
    fold_of = {k: hashlib.sha256(k.encode()).digest()[0] % FOLDS for k in keys}
    print(f"players/runs: {len(keys)}  ticks: {sum(len(v) for v in by_key.values())}")

    res, hits = defaultdict(list), defaultdict(list)
    for f in range(FOLDS):
        train = [r for k in keys if fold_of[k] != f for r in by_key[k]]
        test = [r for k in keys if fold_of[k] == f for r in by_key[k]]
        if not test:
            continue
        table = om.fit(graph, [[(u, h), (v, h)] for u, v, h, *_ in train], "cv")
        theta = fit_logit(train)

        def table_p(row):
            u, _, h, cands, *_ = row
            nodes, probs = om.choices(table, graph, u, h)
            m = dict(zip(nodes, probs))
            return np.array([m.get(c, 0.0) for c in cands])

        def uni_p(row):
            u, _, h, cands, *_ = row
            nodes, probs = om.choices(om.uniform(), graph, u, h)
            m = dict(zip(nodes, probs))
            return np.array([m.get(c, 0.0) for c in cands])

        for name, fn in (("uniform", uni_p), ("v2 table", table_p), ("logit", lambda r: logit_probs(theta, r[5]))):
            res[name].append((*score(fn, test), len(test)))
            hits[name] += [int(np.argmax(fn(r)[1:]) + 1 == r[4]) for r in test if r[1] != r[0]]

    print(f"{'model':10} {'LL/tick':>8} {'e^LL':>6} {'move top-1':>10}  (pooled over {FOLDS} player folds)")
    for name, rows in res.items():
        n = sum(r[3] for r in rows)
        m = sum(r[2] for r in rows)
        ll = sum(r[0] * r[3] for r in rows) / n
        acc = sum(r[1] * r[2] for r in rows) / max(m, 1)
        print(f"{name:10} {ll:8.3f} {math.exp(ll):6.3f} {acc:10.1%}  moves={m}")

    from app.analysis import mcnemar_detail
    for a, b in (("logit", "v2 table"), ("logit", "uniform")):
        d = mcnemar_detail(hits[a], hits[b])
        print(f"McNemar {a} vs {b} (move top-1): only {a} right {d['n10']}, only {b} right {d['n01']}, p = {d['p']:.4f}")

    theta = fit_logit([r for k in keys for r in by_key[k]])
    print("\nweights fitted on all players (log-odds; + = more likely):")
    for f, w in zip(FEATURES, theta):
        print(f"  {f:26} {w:+.2f}")

    # Does passing a room with an item mean taking it?  Visits = maximal runs of ticks in one room.
    stats = defaultdict(lambda: [0, 0])
    for rows in by_key.values():
        k = 0
        while k < len(rows):
            u, _, h, cands, _, X = rows[k]
            j = k
            while j + 1 < len(rows) and rows[j + 1][0] == u:
                j += 1
            if X[0, IDX["stay*item_here"]]:
                took = any(not rows[i][5][0, IDX["stay*item_here"]] for i in range(k, j + 1))
                near = "ghost within 1 room" if graph.dist[h][graph.nodes[u].room] <= 1 else "ghost 2+ rooms away"
                fast = "running through" if X[0, IDX["stay*fast"]] else "walking/crouching"
                for key in (near, fast):
                    stats[key][0] += 1
                    stats[key][1] += took
            k = j + 1
    print("\nvisits to a room that still has an item -> item taken during that visit:")
    for key, (n, t) in stats.items():
        print(f"  {key:22} {t}/{n} = {t / max(n, 1):.0%}")


if __name__ == "__main__":
    main()
