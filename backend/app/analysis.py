"""Statistics behind the research report: pure functions plus `build_report(session)`.

Catch rate = fraction of players caught in a night. Simulator: catch / players (both from the
summary row; rows from before `players` existed default to 2). Human nights (source != "sim", not
aborted): (players - survivors) / players for schema-2 nights that report survivors, else 1 - won.

Truth mass (one definition, logs.truth_mass, used for human nights here and for the simulator's
meanTruthMass in sim/experiment.luau): per hunter row with a belief, the probability its top-5
belief nodes put on nodes where a living player is at that time; mean over those rows.
"""

from __future__ import annotations

import io
import math
import re
from collections import defaultdict
from datetime import datetime, timezone

from . import stats as st

SIM_PLAYERS = 2
DEFAULT_NIGHT_S = 180.0
BASELINE = "rule"
FLOOR, CEILING = "random", "oracle"
# Comparisons with rule are adjusted together when they answer one question, per map and over all bots:
# the limits, the player models trained other ways, and (every other brain) the methods themselves.
LIMITS, MODEL_VARIANTS = (FLOOR, CEILING), ("pomcp+fit", "pomcp+heldout")


# ---------------------------------------------------------------- pure statistics

def mcnemar_paired(a: list, b: list) -> tuple[float, float]:
    """McNemar test on paired binary outcomes (pairs by index). Exact two-sided binomial when
    fewer than 25 pairs disagree, otherwise chi-square with continuity correction. (stat, p)."""
    d = mcnemar_detail(a, b)
    return (d["stat"], d["p"])


def mcnemar_detail(a: list, b: list) -> dict:
    """mcnemar_paired plus which test ran ("exact"|"chi2") and the discordant counts n10 / n01."""
    from scipy import stats as sps

    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if y and not x)
    d = n10 + n01
    if d == 0:
        return {"stat": 0.0, "p": 1.0, "test": "exact", "n10": 0, "n01": 0}
    if d < 25:
        return {"stat": float(min(n10, n01)), "p": float(sps.binomtest(min(n10, n01), d, 0.5).pvalue),
                "test": "exact", "n10": n10, "n01": n01}
    stat = (abs(n10 - n01) - 1) ** 2 / d
    return {"stat": stat, "p": float(sps.chi2.sf(stat, 1)), "test": "chi2", "n10": n10, "n01": n01}


def holm(ps: list[float]) -> list[float]:
    """Holm step-down adjusted p values, in the order given."""
    out, worst = [0.0] * len(ps), 0.0
    for rank, i in enumerate(sorted(range(len(ps)), key=ps.__getitem__)):
        worst = max(worst, min(1.0, (len(ps) - rank) * ps[i]))
        out[i] = worst
    return out


def gap_closed(x: float, random: float, oracle: float) -> float | None:
    """Share of the random -> oracle gap a condition closes; None when there is no gap."""
    if oracle == random:
        return None
    return (x - random) / (oracle - random)


def kaplan_meier(times: list[float], events: list[bool]) -> list[tuple[float, float]]:
    """Product-limit estimate: (t, S(t)) at each distinct event time. Censored entries
    (event False) leave the risk set without a drop."""
    pairs = sorted(zip(times, events))
    at_risk = len(pairs)
    s, out, i = 1.0, [], 0
    while i < len(pairs):
        t = pairs[i][0]
        deaths = removed = 0
        while i < len(pairs) and pairs[i][0] == t:
            deaths += bool(pairs[i][1])
            removed += 1
            i += 1
        if deaths:
            s *= 1 - deaths / at_risk
            out.append((t, s))
        at_risk -= removed
    return out


def logrank(groups: list[tuple[list[float], list[bool]]]) -> float | None:
    """Multi-group log-rank test; returns the p-value, or None when it cannot be computed."""
    import numpy as np
    from scipy import stats as sps

    groups = [g for g in groups if len(g[0]) > 0]
    k = len(groups)
    if k < 2:
        return None
    event_times = sorted({t for ts, ev in groups for t, e in zip(ts, ev) if e})
    if not event_times:
        return None
    O = np.zeros(k)
    E = np.zeros(k)
    V = np.zeros((k, k))
    for t in event_times:
        n = np.array([sum(1 for x in ts if x >= t) for ts, _ in groups], float)
        d = np.array([sum(1 for x, e in zip(ts, ev) if e and x == t) for ts, ev in groups], float)
        N, D = n.sum(), d.sum()
        O += d
        E += n * D / N
        if N > 1:
            V += (D * (N - D) / (N * N * (N - 1))) * (N * np.diag(n) - np.outer(n, n))
    diff = (O - E)[:-1]
    cov = V[:-1, :-1]
    try:
        stat = float(diff @ np.linalg.solve(cov, diff))
    except np.linalg.LinAlgError:
        return None
    return float(sps.chi2.sf(stat, k - 1))


def mixed_logit(rows: list[dict]) -> dict:
    """Bayesian mixed logit (statsmodels BinomialBayesMixedGLM, variational Bayes).

    rows: dicts with condition, run_id, caught (caught-any for the night). Fixed effect: condition
    (reference "rule", else the first alphabetically). Random intercept: run_id. Players have no
    persistent identity by design, so the run (a lobby / session) is the grouping unit, not the
    player. Returns {"note": ...} with fewer than 2 conditions or 20 nights, or if the fit fails.
    """
    conditions = sorted({r["condition"] for r in rows})
    if len(conditions) < 2 or len(rows) < 20:
        return {"note": "needs at least 2 conditions and 20 nights", "nights": len(rows)}
    try:
        import pandas as pd
        from statsmodels.genmod.bayes_mixed_glm import BinomialBayesMixedGLM

        ref = BASELINE if BASELINE in conditions else conditions[0]
        df = pd.DataFrame({"caught": [int(bool(r["caught"])) for r in rows],
                           "condition": [r["condition"] for r in rows],
                           "run_id": [r["run_id"] for r in rows]})
        model = BinomialBayesMixedGLM.from_formula(
            f"caught ~ C(condition, Treatment(reference='{ref}'))", {"run": "0 + C(run_id)"}, df)
        fit = model.fit_vb()
        effects = {}
        for name, mean, sd in zip(model.exog_names, fit.fe_mean, fit.fe_sd):
            if "[T." in name:
                cond = name.split("[T.", 1)[1].rstrip("]")
                effects[cond] = {"log_odds": float(mean), "sd": float(sd), "odds_ratio": math.exp(float(mean)),
                                 "ci95": [float(mean) - 1.96 * float(sd), float(mean) + 1.96 * float(sd)]}
        return {"reference": ref, "effects": effects, "run_sd": float(math.exp(fit.vcp_mean[0])), "nights": len(rows)}
    except Exception as e:  # a failed VB fit must not break the report
        return {"note": f"fit failed: {type(e).__name__}", "nights": len(rows)}


def sim_to_real(sim_rows: list[dict], human_rows: list[dict]) -> dict:
    """Mean catch rate per brain (sim, key "brain") and per condition (human, key "condition"),
    plus the Spearman rank correlation over conditions present on both sides (None if < 3)."""
    def means(rows, key):
        g = defaultdict(list)
        for r in rows:
            g[r[key]].append(r["catch_rate"])
        return {k: sum(v) / len(v) for k, v in g.items()}

    sim, hum = means(sim_rows, "brain"), means(human_rows, "condition")
    conditions = {k: {"sim": sim.get(k), "human": hum.get(k)} for k in sorted(set(sim) | set(hum))}
    shared = sorted(set(sim) & set(hum))
    rho = None
    if len(shared) >= 3:
        from scipy import stats as sps

        r = sps.spearmanr([sim[k] for k in shared], [hum[k] for k in shared]).statistic
        rho = None if r != r else float(r)
    return {"conditions": conditions, "shared": shared, "spearman": rho}


# ---------------------------------------------------------------- data loading

def _human_row(n, first_down: float | None, has_log: bool) -> dict:
    payload = n.payload if isinstance(n.payload, dict) else {}
    surv = (payload.get("outcome") or {}).get("survivors") if n.schema == 2 else None
    players = max(n.players, 1)
    if isinstance(surv, (int, float)) and not isinstance(surv, bool) and n.players > 0:
        catches = int(max(0, min(players, players - surv)))
    else:
        catches, players = (0 if n.won else 1), 1  # no survivor count: one binary outcome per night
    rate = catches / players
    # Survival: time of the first down in the night's log; censored at duration when none. Nights
    # without a log (schema 1) cannot be timed and are excluded from survival.
    if has_log:
        surv_t, surv_e = (first_down, True) if first_down is not None else (n.duration_s, False)
    else:
        surv_t = surv_e = None
    return {"condition": n.condition, "run_id": n.run_id, "night": n.night, "catch_rate": rate,
            "catches": catches, "players": players, "caught": catches > 0, "duration_s": n.duration_s,
            "surv_t": surv_t, "surv_e": surv_e}


def _first_down(gz: bytes | None) -> float | None:
    if gz is None:
        return None
    from . import logs as lg

    ts = [e["t"] for e in lg.decompress(gz).get("events", [])
          if isinstance(e, dict) and e.get("kind") in ("down", "catch") and isinstance(e.get("t"), (int, float))]
    return float(min(ts)) if ts else None


def _sim_rows(session, experiment: str, commit: str) -> list[dict]:
    """The simulator rows of one set. A row with catch > players (impossible; /v1/sim rejects it) is kept with
    bad=True so build_report can leave it out and count it, never silently capped."""
    from sqlalchemy import select

    from .db import SimResult as S

    out = []
    # plain columns, not objects: the server is small and a set is thousands of rows
    for r in session.execute(select(S.id, S.brain, S.bot, S.map_id, S.seed, S.catch, S.players, S.first_catch_t, S.duration,
                                    S.mean_truth_mass).where(S.experiment == experiment, S.git_commit == commit).order_by(S.id)):
        n = r.players or SIM_PLAYERS
        out.append({"id": r.id, "experiment": experiment, "commit": commit, "brain": r.brain, "bot": r.bot,
                    "map_id": r.map_id, "seed": r.seed, "catch_rate": r.catch / n, "catches": r.catch, "players": n,
                    "caught": r.catch > 0, "first_catch_t": r.first_catch_t, "duration": r.duration,
                    "mean_truth_mass": r.mean_truth_mass, "bad": r.catch > n})
    return out


def _curve(times, events) -> list[list[float]]:
    return [[t, s] for t, s in kaplan_meier(times, events)]


def _select_sim(session, experiment: str | None, commit: str | None) -> tuple[list[dict], list[str]]:
    """Rows of one (experiment, git_commit): the requested one, else the one with the newest row."""
    from sqlalchemy import func, select

    from .db import SimResult

    keys = {(e, c): newest for e, c, newest in session.execute(
        select(SimResult.experiment, SimResult.git_commit, func.max(SimResult.id)).group_by(SimResult.experiment, SimResult.git_commit))}
    available = [f"{e}@{c[:7]}" for (e, c), _ in sorted(keys.items(), key=lambda kv: kv[1])]
    if experiment is None and commit is None:
        experiment = next((d for d in DEFAULT_EXPERIMENTS if any(e == d for e, _ in keys)), None)
    cands = [k for k in keys if (experiment is None or k[0] == experiment) and (commit is None or k[1].startswith(commit))]
    if not cands:
        return [], available
    return _sim_rows(session, *max(cands, key=lambda k: keys[k])), available


DEFAULT_EXPERIMENTS = ("game-n1", "main")  # shown first: the world with the game's own rules, else the simple one
TM_BIN_S = 15
TM_MAX_LOGS = 400  # ponytail: decompresses up to this many logs per report; cache per commit if it gets slow


def _truth_mass_over_time(session, experiment: str | None, sim_commit: str | None, this_code) -> dict:
    """Mean truth mass per TM_BIN_S-second bin of the night: sim logs of the selected commit by map and
    brain (condition), human nights by condition. [[bin start s, mean, rows], ...]."""
    from sqlalchemy import select

    from . import logs as lg
    from sqlalchemy import and_

    from .db import RESULT_NIGHTS, Night, NightLog

    picked = (Night.source == "sim") & (Night.git_commit == sim_commit)
    night = re.search(r"-n(\d+)$", experiment or "")  # game-n1 and game-n4 share a commit; a log's night tells them apart
    if night:
        picked &= Night.night == int(night.group(1))
    acc = {"sim": defaultdict(lambda: defaultdict(lambda: defaultdict(list))), "human": defaultdict(lambda: defaultdict(list))}
    q = (select(Night.source, Night.map_id, Night.condition, Night.git_commit, NightLog.gz)
         .join(NightLog, NightLog.night_id == Night.id).where(Night.schema == 2, Night.outcome != "aborted")
         # only the logs used below: counted human nights and the selected sim commit
         .where(and_(*RESULT_NIGHTS, this_code) | picked)
         .order_by(Night.id.desc()).limit(TM_MAX_LOGS))
    for source, map_id, cond, commit, gz in session.execute(q).all():
        if source == "sim" and (sim_commit is None or commit != sim_commit):
            continue
        bins = acc["sim"][map_id or "?"][cond] if source == "sim" else acc["human"][cond]
        for t, m in lg.truth_mass_rows(lg.decompress(gz)):
            bins[int(t // TM_BIN_S) * TM_BIN_S].append(m)

    def series(bins):
        return [[b, sum(v) / len(v), len(v)] for b, v in sorted(bins.items())]

    return {"bin_s": TM_BIN_S,
            "sim": {m: {c: series(b) for c, b in sorted(cs.items())} for m, cs in sorted(acc["sim"].items())},
            "human": {c: series(b) for c, b in sorted(acc["human"].items())}}


def _wilson_pair(k: int, n: int) -> list[float]:
    lo, hi = st.wilson(k, n)
    return [lo, hi]


NOTES = [
    "catch_rate = catches / player-nights; its Wilson CI treats players within a night as independent "
    "(they are not: they face the same hunter), so it is somewhat optimistic.",
    "caught_any_rate = share of nights with at least one catch; caught_any_ci95 is Wilson on nights.",
    "human nights are one version of the game (see meta.human_code): versions have different hunters, so they are never pooled.",
    "sim is one experiment@commit (see meta.sim_selected); seeds are paired only inside that cell.",
    "mcnemar_vs_rule.p_holm is Holm-adjusted per map over all bots, in three families: the methods, "
    "the player models trained other ways (pomcp+fit, pomcp+heldout), and the limits (random, oracle).",
    "sim survival is per map (bots pooled); a night with no catch is censored at its own duration "
    "(a collector quota win ends early). logrank_p_sim[map] tests all brains of that map together.",
    "truth mass = per hunter row with a belief, the probability its top-5 belief nodes put on nodes where "
    "a living player is; mean over rows, then over nights (truth_mass pools maps; truth_mass_by_map splits them).",
]


def build_report(session, experiment: str | None = None, commit: str | None = None, code: str | None = None) -> dict:
    from sqlalchemy import func, select

    from .db import RESULT_NIGHTS, Night, NightLog, human_code
    from .logs import roster_entries

    sim, available = _select_sim(session, experiment, commit)
    bad = sum(1 for r in sim if r["bad"])
    sim = [r for r in sim if not r["bad"]]
    # one row per (map, bot, brain, seed): keep the lowest id, count the rest
    seen, dedup, dropped = set(), [], 0
    for r in sorted(sim, key=lambda r: r["id"]):
        k = (r["map_id"], r["bot"], r["brain"], r["seed"])
        if k in seen:
            dropped += 1
            continue
        seen.add(k)
        dedup.append(r)
    sim = dedup
    sim_key = f"{sim[0]['experiment']}@{sim[0]['commit'][:7]}" if sim else None

    human = []
    code, codes, this_code = human_code(session, code)
    q = select(Night, NightLog.gz).outerjoin(NightLog, NightLog.night_id == Night.id).where(*RESULT_NIGHTS, this_code)
    pids: set = set()
    tracked = 0
    for n, gz in session.execute(q).all():
        entries = roster_entries(n.payload)
        tracked += bool(entries)
        pids.update(e["pid"] for e in entries)
        human.append(_human_row(n, _first_down(gz), gz is not None))
    excluded = sum(1 for r in human if r["surv_t"] is None)

    # sim: map x bot x brain
    cells = defaultdict(lambda: defaultdict(list))
    for r in sim:
        cells[(r["map_id"], r["bot"])][r["brain"]].append(r)
    sim_tree: dict = {}
    for (map_id, bot), brains in sorted(cells.items()):
        rate = {b: sum(x["catches"] for x in rs) / sum(x["players"] for x in rs) for b, rs in brains.items()}
        base = {x["seed"]: x["caught"] for x in brains.get(BASELINE, [])}
        for brain, rs in sorted(brains.items()):
            k = sum(x["caught"] for x in rs)
            catches, pn = sum(x["catches"] for x in rs), sum(x["players"] for x in rs)
            entry = {"n": len(rs), "catch_rate": rate[brain], "catch_rate_ci95": _wilson_pair(catches, pn),
                     "caught_any_rate": k / len(rs), "caught_any_ci95": _wilson_pair(k, len(rs))}
            if FLOOR in rate and CEILING in rate:
                entry["gap_closed"] = gap_closed(rate[brain], rate[FLOOR], rate[CEILING])
            if brain != BASELINE and base:
                mine = {x["seed"]: x["caught"] for x in rs}
                seeds = [s for s in mine if s in base]
                if seeds:
                    entry["mcnemar_vs_rule"] = {"pairs": len(seeds),
                                                **mcnemar_detail([mine[s] for s in seeds], [base[s] for s in seeds])}
            sim_tree.setdefault(map_id, {}).setdefault(bot, {})[brain] = entry
    for bots in sim_tree.values():
        families = defaultdict(list)
        for brains in bots.values():
            for brain, entry in brains.items():
                if "mcnemar_vs_rule" in entry:
                    families[(brain in LIMITS, brain in MODEL_VARIANTS)].append(entry["mcnemar_vs_rule"])
        for tests in families.values():
            for test, p in zip(tests, holm([t["p"] for t in tests])):
                test["p_holm"] = p

    hg = defaultdict(list)
    for r in human:
        hg[r["condition"]].append(r)
    human_out = {}
    for cond, rs in sorted(hg.items()):
        k = sum(x["caught"] for x in rs)
        catches, pn = sum(x["catches"] for x in rs), sum(x["players"] for x in rs)
        human_out[cond] = {"nights": len(rs), "runs": len({x["run_id"] for x in rs}),
                           "catch_rate": catches / pn, "catch_rate_ci95": _wilson_pair(catches, pn),
                           "caught_any_rate": k / len(rs), "caught_any_ci95": _wilson_pair(k, len(rs))}

    # survival: per map (bots pooled); a sim night with no catch is censored at its own duration
    # (older rows without one: at the longest night seen)
    timed = [r for r in human if r["surv_t"] is not None]
    night_len = max([r["first_catch_t"] or 0 for r in sim] + [r["duration"] or 0 for r in sim]
                    + [r["duration_s"] for r in human] + [0]) or DEFAULT_NIGHT_S
    sg = defaultdict(lambda: defaultdict(lambda: ([], [])))
    hs = defaultdict(lambda: ([], []))
    for r in sim:
        t = r["first_catch_t"]
        g = sg[r["map_id"]][r["brain"]]
        g[0].append(t if t is not None else (r["duration"] if r["duration"] is not None else night_len))
        g[1].append(t is not None)
    for r in timed:
        hs[r["condition"]][0].append(r["surv_t"])
        hs[r["condition"]][1].append(r["surv_e"])
    survival = {
        "night_length_s": night_len,
        "sim": {m: {b: _curve(*v) for b, v in sorted(bs.items())} for m, bs in sorted(sg.items())},
        "human": {c: _curve(*v) for c, v in sorted(hs.items())},
        "logrank_p_sim": {m: logrank(list(bs.values())) for m, bs in sorted(sg.items())},
        "logrank_p_human": logrank(list(hs.values())),
    }

    tm, tm_map = defaultdict(list), defaultdict(lambda: defaultdict(list))
    over_time = _truth_mass_over_time(session, *((sim[0]["experiment"], sim[0]["commit"]) if sim else (None, None)), this_code)
    for r in sim:
        if r["mean_truth_mass"] is not None:
            tm[r["brain"]].append(r["mean_truth_mass"])
            tm_map[r["map_id"]][r["brain"]].append(r["mean_truth_mass"])

    return {
        "sim": {sim_key: sim_tree} if sim_key else {},
        "human": {"conditions": human_out, "mixed_logit": mixed_logit(human)},
        "sim_to_real": sim_to_real(sim, human),
        "survival": survival,
        "truth_mass": {b: sum(v) / len(v) for b, v in sorted(tm.items())},
        "truth_mass_over_time": over_time,
        "truth_mass_by_map": {m: {b: sum(v) / len(v) for b, v in sorted(bs.items())} for m, bs in sorted(tm_map.items())},
        "meta": {"sim_rows": len(sim), "human_nights": len(human), "human_players": len(pids), "human_nights_tracked": tracked,
                 "human_nights_afk": session.scalar(select(func.count(Night.id)).where(
                     Night.source == "closed", Night.outcome != "aborted", Night.afk.is_(True), this_code)),
                 "human_code": code, "human_codes": codes,
                 "sim_selected": sim_key,
                 "sim_available": available, "sim_duplicate_seeds_dropped": dropped,
                 "sim_rows_catch_gt_players": bad,
                 "survival_human_excluded_untimed": excluded, "notes": NOTES,
                 "generated_at": datetime.now(timezone.utc).isoformat()},
    }


def _flat_sim(report: dict):
    for tree in report["sim"].values():
        for bots in tree.values():
            for brains in bots.values():
                yield from brains.items()


# ---------------------------------------------------------------- figures

FIGURES = ("catch", "survival", "truthmass", "ladder")


def render_figure(name: str, report: dict) -> bytes:
    import matplotlib

    matplotlib.use("Agg")
    from matplotlib.figure import Figure

    fig = Figure(figsize=(7, 4), dpi=100)
    ax = fig.subplots()
    drawn = False
    if name == "catch":
        agg = defaultdict(list)
        for brain, e in _flat_sim(report):
            agg[brain].append(e["catch_rate"])
        sim = {b: sum(v) / len(v) for b, v in agg.items()}
        hum = {c: v["catch_rate"] for c, v in report["human"]["conditions"].items()}
        names = sorted(set(sim) | set(hum))
        if names:
            xs = list(range(len(names)))
            ax.bar([x - 0.2 for x in xs], [sim.get(n, 0) for n in names], 0.4, label="simulated bots")
            ax.bar([x + 0.2 for x in xs], [hum.get(n, 0) for n in names], 0.4, label="real players")
            ax.set_xticks(xs, names)
            ax.set_ylabel("catch rate")
            ax.legend()
            drawn = True
    elif name == "survival":
        styles = ("-", "--", ":", "-.")
        series = [(f"sim {m} {b}", styles[i % len(styles)], pts)
                  for i, (m, bs) in enumerate(report["survival"]["sim"].items()) for b, pts in bs.items()]
        series += [(f"human {c}", "-", pts) for c, pts in report["survival"]["human"].items()]
        for label, style, pts in series:
            if pts:
                ax.step([0] + [p[0] for p in pts], [1] + [p[1] for p in pts], where="post", linestyle=style, label=label)
                drawn = True
        if drawn:
            ax.set_xlabel("seconds")
            ax.set_ylabel("share not yet caught")
            ax.legend(fontsize=7)
    elif name == "truthmass":
        by_map = report.get("truth_mass_by_map") or {}
        brains = sorted({b for bs in by_map.values() for b in bs})
        if brains:
            width = 0.8 / len(by_map)
            for i, (m, bs) in enumerate(by_map.items()):
                xs = [j + (i - (len(by_map) - 1) / 2) * width for j in range(len(brains))]
                ax.bar(xs, [bs.get(b, 0) for b in brains], width, label=m)
            ax.set_xticks(list(range(len(brains))), brains)
            ax.set_ylabel("mean belief mass on living players' nodes")
            ax.legend(fontsize=8)
            drawn = True
    elif name == "ladder":
        g = defaultdict(list)
        for brain, e in _flat_sim(report):
            if e.get("gap_closed") is not None:
                g[brain].append(e["gap_closed"])
        if g:
            ax.bar(list(g), [sum(v) / len(v) for v in g.values()])
            ax.axhline(0, color="grey", lw=0.5)
            ax.axhline(1, color="grey", lw=0.5)
            ax.set_ylabel("gap closed (random=0, oracle=1)")
            drawn = True
    if drawn:
        ax.set_title(name)
    else:
        ax.axis("off")
        ax.text(0.5, 0.5, "no data", ha="center", va="center", fontsize=18)
    buf = io.BytesIO()
    fig.savefig(buf, format="png")
    return buf.getvalue()
