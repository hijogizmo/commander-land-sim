#!/usr/bin/env python3
"""
Do the earlier videos' answers still hold when you play them together? Plays
every mix of lands, ramp and draw on a grid, for three commanders, and writes
data/1_grid.csv. About 25 minutes on 4 cores.

    python3 grid.py
    python3 grid.py --games 1000   # quick draft
"""
import argparse
import csv
import os
from multiprocessing import Pool

from template import CURVES, HERE, deck_test

LANDS = (33, 35, 37, 39, 41)
RAMP = (2, 4, 6, 8, 10, 12, 14, 16)
DRAW = (4, 7, 10, 13, 16)
COMMANDER = {"fast": 3, "mid": 4, "big": 7}
KEYS = ["avg", "slots", "on_time", "cmdr_turn", "slow", "stuck_5", "missed_6", "spent_6", "spent_8",
        "spent_10", "spent_12", "unused_8"]


def run(job):
    name, kw = job
    return name, deck_test(CURVES[name], commander=COMMANDER[name], **kw)


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=8000)
    a = ap.parse_args()
    jobs = [(name, dict(lands=n, ramp=r, draw=d, games=a.games))
            for name in CURVES for n in LANDS for r in RAMP for d in DRAW]
    with Pool() as pool:
        res = pool.map(run, jobs, chunksize=1)
    os.makedirs(os.path.join(HERE, "data"), exist_ok=True)
    with open(os.path.join(HERE, "data", "1_grid.csv"), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["deck", "commander", "lands", "ramp", "draw", "games"] + KEYS)
        for name, r in res:
            w.writerow([name, r["commander"], r["lands"], r["ramp"], r["draw"], r["games"]]
                       + [round(r[k], 4) for k in KEYS])
    print("wrote 1_grid.csv")
