#!/usr/bin/env python3
"""
Runs every experiment for bonus video 6 and writes data/*.csv.
    python3 run_experiments.py               # 40,000 games per deck
    python3 run_experiments.py --games 5000  # quick draft
Only needs the Python standard library.
"""
import argparse
import csv
import os
from multiprocessing import Pool

from bouncelands import TURNS, deck_test, hand_test

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
KEYS = ["bounced", "missed_t1_t4", "missed_t1_t6", "missed_t1_t8", "missed_t1_t10",
        "cmdr_by_t3", "cmdr_by_t4", "cmdr_by_t5", "cmdr_on_time", "cmdr_turn", "spent_t1_t6",
        "spent_t1_t8", "spent_t1_t10", "spent_t1_t12", "cast_t1_t10", "discard_early",
        "discards_t1_t10", "empty_t8", "empty_t10", "mulls"] + \
       [f"lands_t{t}" for t in range(1, TURNS + 1)] + \
       [f"spent_t{t}" for t in range(1, TURNS + 1)]


def run(job):
    kind, kw = job
    kw = dict(kw)
    tag = kw.pop("tag")
    r = (hand_test if kind == "hand" else deck_test)(**kw)
    kw.pop("seed", None)
    out = {"tag": tag, "lands": r["lands"], "bounces": r["bounces"],
           "commander": r["commander"], "games": r["games"]}
    for k in KEYS:
        out[k] = round(r[k], 4)
    return out


def write(name, rows):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0]))
        w.writeheader()
        w.writerows(rows)
    print("wrote", name)


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40000)
    g = ap.parse_args().games
    os.makedirs(DATA, exist_ok=True)

    def deck(tag, **kw):
        return "deck", dict(tag=tag, games=g, **kw)

    def hand(tag, **kw):
        return "hand", dict(tag=tag, games=g, **kw)
    jobs = {
        # 1. Plain basics: the yardstick for what a bounce land is worth.
        "1_basics.csv": [deck(f"{n}", lands=n) for n in range(28, 47)],
        # 2. Still 36 lands, some of them bounce lands, or plain tapped lands.
        "2_swap.csv": [deck(f"{k} bounce", lands=36, bounces=k) for k in (1, 2, 3, 4, 6, 8, 10)]
        + [deck(f"{k} tapped", lands=36, tapped=k) for k in (2, 4, 6, 8, 10)],
        # 3. How many lands can you cut? All lands, bounce lands included.
        "3_cut.csv": [deck(f"{n} with {k}", lands=n, bounces=k)
                      for k, ns in ((4, range(31, 36)), (8, range(28, 36))) for n in ns],
        # 4. When to play it if you hold another land too.
        "4_policy.csv": [deck(f"{k} {p}", lands=36, bounces=k, policy=p)
                         for k in (4, 8) for p in ("asap", "last")],
        # 5. An opponent destroys your best land at the end of turn 3 or 5.
        "5_land_killed.csv": [deck(f"{k} bounce, turn {t}", lands=36, bounces=k, land_killed=t)
                              for t in (3, 5) for k in (0, 4)],
        # 6. Opening hands (36 lands, 4 of them bounce lands).
        "6_hands.csv": [hand(f"{b} basic + {c} bounce", basics=b, bounces=c)
                        for b, c in ((1, 1), (2, 0), (3, 0), (2, 1), (1, 2))]
        + [hand(f"{b} basic + {c} bounce, no help", basics=b, bounces=c, cheap_help=False)
           for b, c in ((1, 1), (2, 0), (3, 0))]
        + [hand("mulligan", mull=True)],
        # 7. Commander cost, 36 basics against 4 bounce lands.
        "7_commander.csv": [deck(f"{c}-mana, {k} bounce", lands=36, bounces=k, commander=c)
                            for c in (3, 5, 6, 7) for k in (0, 4)],
    }
    flat = [(name, j) for name, lst in jobs.items() for j in lst]
    print(f"{len(flat)} decks and hands, {len(flat) * g:,} games")
    with Pool() as pool:
        res = pool.map(run, [j for _, j in flat], chunksize=1)
    for name in jobs:
        write(name, [r for (n, _), r in zip(flat, res) if n == name])


if __name__ == "__main__":
    main()
