#!/usr/bin/env python3
"""
Runs every experiment for the ramp episode and writes data/*.csv.
    python3 run_experiments.py               # 40,000 games per deck
    python3 run_experiments.py --games 5000  # quick draft
    python3 run_experiments.py --random-search --out data_random_search
                                             # land searches take a random land
Only needs the Python standard library.
"""
import argparse
import csv
import os
from multiprocessing import Pool

from ramp import RAMP, TURNS, deck_test, ramp_mix

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
KEYS = ["cmdr_turn", "cmdr_by_t3", "cmdr_by_t4", "p_4_mana_t3", "p_5_mana_t4",
        "p_stuck_on_2_t4", "spent_t1_t6", "spent_t1_t8", "spent_t1_t10",
        "wasted_t1_t8", "seen_t6", "mulls"]
DECK = ["lands", "ramp"] + list(RAMP) + ["commander"]


def run(kw):
    tag = kw.pop("tag")
    r = deck_test(**kw)
    r["tag"] = tag
    return r


def write(name, rows, extra=()):
    head = ["tag"] + DECK + KEYS + list(extra)
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(head)
        for r in rows:
            w.writerow([r["tag"]] + [r[k] for k in DECK] +
                       [round(r[k], 4) for k in KEYS] +
                       [round(r[k], 4) for k in extra])
    print("wrote", name)


def only(**k):
    mix = {x: 0 for x in RAMP}
    mix.update(k)
    return mix


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40000)
    ap.add_argument("--random-search", action="store_true",
                    help="Rampant Growth/Cultivate take a random land, not the next one")
    ap.add_argument("--out", default="data", help="output folder (default data)")
    a = ap.parse_args()
    g = a.games
    global DATA
    DATA = os.path.join(HERE, a.out)
    os.makedirs(DATA, exist_ok=True)
    per_turn = [f"spent_t{t}" for t in range(1, TURNS + 1)] + \
               [f"mana_t{t}" for t in range(1, TURNS + 1)]

    jobs = {}
    # 1. How much ramp: 0-24 pieces of a typical mix, 36 lands, 4-drop commander.
    jobs["1_ramp_sweep.csv"] = [dict(tag="sweep", lands=36, ramp=ramp_mix(n), games=g)
                                for n in range(0, 25)]
    # 2. Same sweep for commanders costing 2 to 7.
    jobs["2_by_commander_cost.csv"] = [
        dict(tag="cmdr", lands=36, ramp=ramp_mix(n), commander=c, games=g)
        for c in range(2, 8) for n in range(0, 25, 2)]
    # 3. Ten slots of one kind of ramp vs ten more spells or four more lands.
    jobs["3_ramp_kinds.csv"] = [
        dict(tag=t, lands=l, ramp=m, games=g) for t, l, m in [
            ("no ramp", 36, only()),
            ("4 more lands", 40, only()),
            ("10 rocks", 36, only(rock=10)),
            ("10 dorks", 36, only(dork=10)),
            ("10 rampant growth", 36, only(growth=10)),
            ("10 cultivate", 36, only(cultivate=10)),
            ("typical mix", 36, ramp_mix(10)),
            ("sol ring only", 36, only(sol=1)),
            ("one rock only", 36, only(rock=1)),
        ]]
    # 4. Lands vs ramp grid.
    jobs["4_lands_vs_ramp.csv"] = [
        dict(tag="grid", lands=l, ramp=ramp_mix(n), games=g)
        for l in range(30, 41) for n in range(0, 21, 2)]
    # 5. Cut lands from 37 (with the typical 8 ramp) for a rock, a Rampant
    #    Growth, or another spell.
    swaps = []
    for n in range(0, 8):
        for kind in ("rock", "growth", "spell"):
            mix = ramp_mix(8)
            if kind != "spell":
                mix[kind] += n
            swaps.append(dict(tag=kind, lands=37 - n, ramp=mix, games=g))
    jobs["5_cut_lands_for.csv"] = swaps
    # 6. Typical 10 ramp, sorted by what the kept hand holds: Sol Ring or
    #    not; a 2-mana rock as the only ramp, or no ramp at all.
    jobs["6_opening_hand.csv"] = [
        dict(tag=t, lands=36, ramp=ramp_mix(10), games=g, hand=h)
        for t, h in (("sol ring in hand", "sol"), ("no sol ring in hand", "no-sol"),
                     ("rock in hand", "rock-only"), ("no ramp in hand", "no-ramp"))]

    flat = [(name, kw) for name, lst in jobs.items() for kw in lst]
    if a.random_search:
        for _, kw in flat:
            kw["random_search"] = True
    with Pool() as pool:
        res = pool.map(run, [kw for _, kw in flat])
    for name in jobs:
        rows = [r for (n, _), r in zip(flat, res) if n == name]
        extra = per_turn if name in ("1_ramp_sweep.csv", "3_ramp_kinds.csv") else ()
        write(name, rows, extra)


if __name__ == "__main__":
    main()
