"""Markdown tables from one or more experiment summaries (out/<name>/summary.csv), one map.

    backend/.venv/Scripts/python tools/sim_tables.py out/game-n1/summary.csv [out/main/summary.csv ...] [--map mansion-25]

Per bot: catch % [Wilson 95%] per brain, McNemar vs rule at night level (someone caught or not, paired by
seed), and for collector the win % (crates collected) when the summary has the win column.
"""
import csv
import sys
from collections import defaultdict
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "backend"))
from app.analysis import gap_closed, mcnemar_detail  # noqa: E402
from app.stats import wilson  # noqa: E402

args = sys.argv[1:]
mapid = "mansion-25"
if "--map" in args:
    i = args.index("--map")
    mapid = args[i + 1]
    del args[i : i + 2]

for path in args:
    rows = [r for r in csv.DictReader(open(path, encoding="utf-8")) if r["mapId"] == mapid]
    cell = defaultdict(list)
    for r in rows:
        cell[(r["bot"], r["brain"])].append(r)
    brains = list(dict.fromkeys(r["brain"] for r in rows))
    bots = list(dict.fromkeys(r["bot"] for r in rows))
    print(f"\n### {rows[0]['experiment']} @ {rows[0]['gitCommit'][:7]} ({mapid}, dirty={rows[0]['dirty']}, {len(rows)} nights)\n")
    print("| bot | " + " | ".join(brains) + " |")
    print("|---|" + "---|" * len(brains))
    rate = {}
    for bot in bots:
        out = []
        for b in brains:
            rs = cell[(bot, b)]
            k, n = sum(int(r["catch"]) for r in rs), sum(int(r["players"]) for r in rs)
            lo, hi = wilson(k, n)
            rate[(bot, b)] = k / n
            out.append(f"{100 * k / n:.1f} [{100 * lo:.1f}, {100 * hi:.1f}]")
        print(f"| {bot} | " + " | ".join(out) + " |")
    if "random" in brains and "oracle" in brains:
        smart = [b for b in brains if b not in ("random", "oracle")]
        print("\ngap_closed\n\n| bot | " + " | ".join(smart) + " |\n|---|" + "---|" * len(smart))
        for bot in bots:
            g = [gap_closed(rate[(bot, b)], rate[(bot, "random")], rate[(bot, "oracle")]) for b in smart]
            print(f"| {bot} | " + " | ".join("-" if x is None else f"{100 * x:.0f}%" for x in g) + " |")
    if "rule" in brains:
        print("\nMcNemar vs rule (night: someone caught)\n\n| bot | brain | n10 | n01 | p |\n|---|---|---|---|---|")
        for bot in bots:
            base = {r["seed"]: int(r["catch"]) > 0 for r in cell[(bot, "rule")]}
            for b in brains:
                if b in ("rule", "random", "oracle"):
                    continue
                other = {r["seed"]: int(r["catch"]) > 0 for r in cell[(bot, b)]}
                seeds = sorted(set(base) & set(other), key=int)
                d = mcnemar_detail([other[s] for s in seeds], [base[s] for s in seeds])
                mark = " **" if d["p"] < 0.05 else ""
                print(f"| {bot} | {b} | {d['n10']} | {d['n01']} | {d['p']:.2g}{mark} |")
    if rows and "win" in rows[0] and any(r["win"] for r in rows):
        print("\ncollector win % (crates collected)\n\n| " + " | ".join(brains) + " |\n|" + "---|" * len(brains))
        print("| " + " | ".join(f"{100 * sum(int(r['win'] or 0) for r in cell[('collector', b)]) / max(1, len(cell[('collector', b)])):.0f}" for b in brains) + " |")
