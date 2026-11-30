"""Statistics behind the research report: pure functions plus `build_report(session)`.

Catch rate = fraction of players caught in a night. Simulator: catch / players (players = 2 unless
a simulator night log of that experiment says otherwise). Human nights (source != "sim", not
aborted): (players - survivors) / players for schema-2 nights that report survivors, else 1 - won.
"""

from __future__ import annotations

import io
import math
from collections import defaultdict
from datetime import datetime, timezone

from . import stats as st

SIM_PLAYERS = 2
DEFAULT_NIGHT_S = 180.0
BASELINE = "rule"
FLOOR, CEILING = "random", "oracle"


# ---------------------------------------------------------------- pure statistics

def mcnemar_paired(a: list, b: list) -> tuple[float, float]:
    """McNemar test on paired binary outcomes (pairs by index). Exact two-sided binomial when
    fewer than 25 pairs disagree, otherwise chi-square with continuity correction. (stat, p)."""
    from scipy import stats as sps

    n10 = sum(1 for x, y in zip(a, b) if x and not y)
    n01 = sum(1 for x, y in zip(a, b) if y and not x)
    d = n10 + n01
    if d == 0:
        return (0.0, 1.0)
    if d < 25:
        return (float(min(n10, n01)), float(sps.binomtest(min(n10, n01), d, 0.5).pvalue))
    stat = (abs(n10 - n01) - 1) ** 2 / d
    return (stat, float(sps.chi2.sf(stat, 1)))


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


def logrank(groups: list[tuple[list[float], list[bool]]]) -> float:
    """Multi-group log-rank test; returns the p-value (1.0 when it cannot be computed)."""
    import numpy as np
    from scipy import stats as sps

    groups = [g for g in groups if len(g[0]) > 0]
    k = len(groups)
    if k < 2:
        return 1.0
    event_times = sorted({t for ts, ev in groups for t, e in zip(ts, ev) if e})
    if not event_times:
        return 1.0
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
        return 1.0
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

def _human_row(n) -> dict:
    payload = n.payload if isinstance(n.payload, dict) else {}
    surv = (payload.get("outcome") or {}).get("survivors") if n.schema == 2 else None
    if isinstance(surv, (int, float)) and not isinstance(surv, bool) and n.players > 0:
        rate = max(0.0, min(1.0, (n.players - surv) / n.players))
    else:
        rate = 0.0 if n.won else 1.0
    return {"condition": n.condition, "run_id": n.run_id, "night": n.night, "catch_rate": rate,
            "caught": rate > 0, "duration_s": n.duration_s}


def _sim_rows(session) -> list[dict]:
    from sqlalchemy import select

    from .db import Night, SimResult

    # Players per experiment, from simulator night logs whose run id starts with the experiment name.
    sim_nights = session.execute(select(Night.run_id, Night.players).where(Night.source == "sim", Night.players > 0)).all()
    experiments = {e for (e,) in session.execute(select(SimResult.experiment).distinct())}
    found = defaultdict(list)
    for rid, p in sim_nights:
        for e in experiments:
            if rid.startswith(e):
                found[e].append(p)
    players = {e: max(set(ps), key=ps.count) for e, ps in found.items()}
    out = []
    for r in session.scalars(select(SimResult)).all():
        n = players.get(r.experiment, SIM_PLAYERS)
        out.append({"experiment": r.experiment, "brain": r.brain, "bot": r.bot, "map_id": r.map_id, "seed": r.seed,
                    "catch_rate": min(1.0, r.catch / n), "caught": r.catch > 0, "first_catch_t": r.first_catch_t,
                    "mean_truth_mass": r.mean_truth_mass})
    return out


def _curve(times, events) -> list[list[float]]:
    return [[t, s] for t, s in kaplan_meier(times, events)]


def build_report(session) -> dict:
    from sqlalchemy import select

    from .db import HUMAN_NIGHTS, Night

    sim = _sim_rows(session)
    human = [_human_row(n) for n in session.scalars(select(Night).where(*HUMAN_NIGHTS)).all()]

    # sim: per map x bot x brain
    cells = defaultdict(lambda: defaultdict(list))
    for r in sim:
        cells[(r["map_id"], r["bot"])][r["brain"]].append(r)
    sim_out = []
    for (map_id, bot), brains in sorted(cells.items()):
        rate = {b: sum(x["catch_rate"] for x in rs) / len(rs) for b, rs in brains.items()}
        base = {x["seed"]: x["caught"] for x in brains.get(BASELINE, [])}
        for brain, rs in sorted(brains.items()):
            k = sum(x["caught"] for x in rs)
            lo, hi = st.wilson(k, len(rs))
            entry = {"map": map_id, "bot": bot, "brain": brain, "n": len(rs), "catch_rate": rate[brain],
                     "caught_nights": k, "ci95": [lo, hi]}
            if FLOOR in rate and CEILING in rate:
                entry["gap_closed"] = gap_closed(rate[brain], rate[FLOOR], rate[CEILING])
            if brain != BASELINE and base:
                mine = {x["seed"]: x["caught"] for x in rs}
                seeds = [s for s in mine if s in base]
                if seeds:
                    stat, p = mcnemar_paired([mine[s] for s in seeds], [base[s] for s in seeds])
                    entry["mcnemar_vs_rule"] = {"pairs": len(seeds), "stat": stat, "p": p}
            sim_out.append(entry)

    # human: per condition
    hg = defaultdict(list)
    for r in human:
        hg[r["condition"]].append(r)
    human_out = {}
    for cond, rs in sorted(hg.items()):
        k = sum(x["caught"] for x in rs)
        lo, hi = st.wilson(k, len(rs))
        human_out[cond] = {"nights": len(rs), "runs": len({x["run_id"] for x in rs}),
                           "catch_rate": sum(x["catch_rate"] for x in rs) / len(rs),
                           "caught_nights": k, "ci95": [lo, hi]}

    # survival: sim censored at night length when nobody was caught
    night_len = max([r["first_catch_t"] for r in sim if r["first_catch_t"]] + [r["duration_s"] for r in human] + [0]) or DEFAULT_NIGHT_S
    sg, hs = defaultdict(lambda: ([], [])), defaultdict(lambda: ([], []))
    for r in sim:
        t = r["first_catch_t"]
        sg[r["brain"]][0].append(t if t is not None else night_len)
        sg[r["brain"]][1].append(t is not None)
    for r in human:
        hs[r["condition"]][0].append(r["duration_s"])
        hs[r["condition"]][1].append(r["caught"])
    survival = {
        "night_length_s": night_len,
        "sim": {b: _curve(*v) for b, v in sorted(sg.items())},
        "human": {c: _curve(*v) for c, v in sorted(hs.items())},
        "logrank_p_sim": logrank(list(sg.values())) if len(sg) > 1 else None,
        "logrank_p_human": logrank(list(hs.values())) if len(hs) > 1 else None,
    }

    tm = defaultdict(list)
    for r in sim:
        if r["mean_truth_mass"] is not None:
            tm[r["brain"]].append(r["mean_truth_mass"])

    return {
        "sim": sim_out,
        "human": {"conditions": human_out, "mixed_logit": mixed_logit(human)},
        "sim_to_real": sim_to_real(sim, human),
        "survival": survival,
        "truth_mass": {b: sum(v) / len(v) for b, v in sorted(tm.items())},
        "meta": {"sim_rows": len(sim), "human_nights": len(human),
                 "generated_at": datetime.now(timezone.utc).isoformat()},
    }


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
        for e in report["sim"]:
            agg[e["brain"]].append(e["catch_rate"])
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
        for label, curves in (("sim", report["survival"]["sim"]), ("human", report["survival"]["human"])):
            for c, pts in curves.items():
                if pts:
                    ax.step([0] + [p[0] for p in pts], [1] + [p[1] for p in pts], where="post", label=f"{label} {c}")
                    drawn = True
        if drawn:
            ax.set_xlabel("seconds")
            ax.set_ylabel("share not yet caught")
            ax.legend(fontsize=7)
    elif name == "truthmass":
        tm = report["truth_mass"]
        if tm:
            ax.bar(list(tm), list(tm.values()))
            ax.set_ylabel("mean belief mass on true player node")
            drawn = True
    elif name == "ladder":
        g = defaultdict(list)
        for e in report["sim"]:
            if e.get("gap_closed") is not None:
                g[e["brain"]].append(e["gap_closed"])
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
