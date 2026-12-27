#!/usr/bin/env python3
"""
Plays the decks in the template episode and writes data/2 to 7.
Run grid.py first: it writes data/1, and data/6 replays its best mixes.

    python3 run_experiments.py               # about 20 minutes on 4 cores
    python3 run_experiments.py --games 5000  # quick draft
"""
import argparse
import csv
import os
from multiprocessing import Pool

from template import BASES, CURVES, HERE, SLOTS, TURNS, deck_test, template, usual_curve

DATA = os.path.join(HERE, "data")
KEYS = (["on_time", "cmdr_turn", "slow", "stuck_5", "missed_6", "mulls"]
        + [f"spent_{t}" for t in range(1, TURNS + 1)] + [f"unused_{t}" for t in (6, 8, 10)]
        + [f"cmdr_by_{t}" for t in range(2, TURNS + 1)])

# A first draft: too few lands, ten of them tapped, light on ramp and draw,
# and the usual curve shape with an average mana value of 3.6.
DRAFT = dict(commander=4, lands=33, ramp=5, draw=5, duals=0, tapped_duals=10,
             curve=usual_curve(3.6, 33, 5, 5))
# What each step changes, in the order the video makes them.
STEPS = [("lands", dict(lands=37)),
         ("ramp", dict(ramp=8)),
         ("draw", dict(draw=10)),
         ("curve", dict(curve=CURVES["mid"])),
         ("mana base", dict(tapped_duals=4, duals=12))]
# The three finished decks.
DECKS = {"fast": dict(commander=3, lands=36, ramp=6, draw=6, curve=CURVES["fast"]),
         "mid": dict(commander=4, lands=37, ramp=8, draw=10, curve=CURVES["mid"]),
         "big": dict(commander=7, lands=38, ramp=12, draw=10, curve=CURVES["big"])}
# How long we expect their games to run.
SCORE = {"fast": "spent_6", "mid": "spent_8", "big": "spent_10"}


def jobs(g):
    out = {}
    # 2. The build, one step at a time, then the finished deck with one step
    #    undone, then the draft with only one step made.
    rows, d = [("draft", dict(DRAFT))], dict(DRAFT)
    for name, change in STEPS:
        d = {**d, **change}
        rows.append((f"step: {name}", d))
    done = d
    for name, change in STEPS:
        rows.append((f"undo: {name}", {**done, **{k: DRAFT[k] for k in change}}))
        rows.append((f"only: {name}", {**DRAFT, **change}))
    out["2_steps.csv"] = rows
    # 3. Each finished deck with each commander on top.
    out["3_three_decks.csv"] = [
        (f"{name} deck, {c}-mana commander", {**kw, "commander": c})
        for name, kw in DECKS.items() for c in (3, 4, 7)]
    # 4. Small changes to each finished deck.
    out["4_nudges.csv"] = [
        (f"{name}: {k} {v:+d}", {**kw, k: kw[k] + v})
        for name, kw in DECKS.items()
        for k, v in (("lands", 0), ("lands", -2), ("lands", 2), ("ramp", -4), ("ramp", -2), ("ramp", 2),
                     ("ramp", 4), ("draw", -4), ("draw", 4))]
    # 5. The middle deck in one to five colors.
    out["5_colors.csv"] = [
        (f"{len(c)} colors: {what}", dict(DECKS["mid"], colors=c, tower=b[0], duals=b[1], tapped_duals=b[2],
                                          cmdr_colors=c[:4]))
        for c in ("G", "GU", "GUR", "GURW", "WUBRG")
        for what, b in (("template", BASES[len(c)]), ("basics", (min(1, len(c) - 1), 0, 0)))]
    # Three colors with no untapped duals: the budget version.
    out["5_colors.csv"].append(("3 colors: budget", dict(DECKS["mid"], colors="GUR", tower=1, duals=0,
                                                         tapped_duals=6)))
    # 6. The ten best mixes of lands, ramp and draw on the grid, played again
    #    with more games (the best of 200 is partly luck the first time).
    with open(os.path.join(DATA, "1_grid.csv")) as f:
        grid = list(csv.DictReader(f))
    out["6_best_mixes.csv"] = []
    for name, kw in DECKS.items():
        key = SCORE[name]
        top = sorted((r for r in grid if r["deck"] == name), key=lambda r: -float(r[key]))[:10]
        out["6_best_mixes.csv"] += [(f"{name}: template", kw)] + [
            (f"{name}: best on the grid", {**kw, **{k: int(r[k]) for k in ("lands", "ramp", "draw")}})
            for r in top]
    # 7. The template at every commander cost.
    out["7_every_cost.csv"] = [(f"{c}-mana commander", template(c)) for c in range(2, 10)]
    return {f: [(tag, dict(kw, games=g)) for tag, kw in rs] for f, rs in out.items()}


def run(job):
    tag, kw = job
    return tag, deck_test(**kw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40000)
    ap.add_argument("--only", help="run one file, e.g. 2_steps.csv")
    a = ap.parse_args()
    os.makedirs(DATA, exist_ok=True)
    with Pool() as pool:
        for name, js in jobs(a.games).items():
            if a.only and name != a.only:
                continue
            res = pool.map(run, js, chunksize=1)
            with open(os.path.join(DATA, name), "w", newline="") as f:
                w = csv.writer(f)
                w.writerow(["tag", "commander", "colors", "lands", "ramp", "draw", "slots", "avg", "tower",
                            "duals", "tapped_duals"] + [f"mv{i}" for i in SLOTS] + ["games"] + KEYS)
                for tag, r in res:
                    w.writerow([tag] + [r[k] for k in ("commander", "colors", "lands", "ramp", "draw", "slots",
                                                       "avg", "tower", "duals", "tapped_duals")]
                               + list(r["curve"]) + [r["games"]] + [round(r[k], 4) for k in KEYS])
            print("wrote", name, flush=True)
