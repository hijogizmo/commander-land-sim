#!/usr/bin/env python3
"""
Runs every experiment for the two-land hand episode and writes data/*.csv.
    python3 run_experiments.py               # 40,000 games per test
    python3 run_experiments.py --games 5000  # quick draft
Only needs the Python standard library.
"""
import argparse
import csv
import os
from multiprocessing import Pool

from twoland import hand_test, policy_test

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
KEYS = ["p_3_lands_t3", "p_4_mana_t4", "p_stuck_on_2_t4",
        "mana_spent_t1_t6", "mana_spent_t1_t8", "spells_seen_t6"]


def run_hand(kw):
    return hand_test(**kw)


def run_policy(kw):
    return policy_test(**kw)


def write(name, header, rows):
    with open(os.path.join(DATA, name), "w", newline="") as f:
        w = csv.writer(f)
        w.writerow(header)
        w.writerows(rows)
    print("wrote", name)


def hand_rows(results, label_fn):
    rows = []
    for r in results:
        for side in ("keep", "mulligan"):
            rows.append(label_fn(r) + [side] +
                        [round(r[side][k], 4) for k in KEYS])
    return rows


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--games", type=int, default=40000)
    g = ap.parse_args().games
    os.makedirs(DATA, exist_ok=True)
    head = KEYS

    with Pool() as pool:
        # 1. Keep or mulligan, by lands in the opening 7 (random rest).
        cfg = [dict(lands=k, games=g) for k in range(0, 8)]
        res = pool.map(run_hand, cfg)
        write("1_by_land_count.csv", ["hand_lands", "choice"] + head,
              hand_rows(res, lambda r: [r["hand"]["lands"]]))

        # 2. Same, but the free mulligan is already used (next is 6 cards).
        cfg = [dict(lands=k, games=g, already_mulled=True)
               for k in range(0, 8)]
        res = pool.map(run_hand, cfg)
        write("2_by_land_count_second_hand.csv",
              ["hand_lands", "choice"] + head,
              hand_rows(res, lambda r: [r["hand"]["lands"]]))

        # 3. Two-land sevens by contents: rocks, draw, cheap spells.
        cfg = []
        for rocks in (0, 1, 2):
            for draw in (0, 1):
                for cheap in range(0, 6 - rocks - draw):
                    cfg.append(dict(lands=2, rocks=rocks, draw=draw,
                                    cheap=cheap, games=g))
        res = pool.map(run_hand, cfg)
        write("3_two_land_contents.csv",
              ["rocks", "draw", "cheap", "choice"] + head,
              hand_rows(res, lambda r: [r["hand"]["rocks"],
                                        r["hand"]["draw"],
                                        r["hand"]["cheap"]]))

        # 4. Random two-land seven, by lands in the deck.
        cfg = [dict(lands=2, deck_lands=n, games=g) for n in range(32, 42)]
        res = pool.map(run_hand, cfg)
        write("4_two_land_by_deck_lands.csv",
              ["deck_lands", "choice"] + head,
              hand_rows(res, lambda r: [r["deck"]["lands"]]))

        # 5. Whole games under each keep rule, 34 / 36 / 38 lands.
        cfg = [dict(rule=rule, deck_lands=n, games=g * 2)
               for n in (34, 36, 38)
               for rule in ("pilot1", "keep2", "keep2help", "keep2rockdraw")]
        res = pool.map(run_policy, cfg)
        write("5_keep_rules.csv", ["deck_lands", "rule"] + head +
              ["avg_mulligans"],
              [[r["deck_lands"], r["rule"]] +
               [round(r[k], 4) for k in head] +
               [round(r["avg_mulligans"], 4)] for r in res])


if __name__ == "__main__":
    main()
