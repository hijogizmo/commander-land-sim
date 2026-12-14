#!/usr/bin/env python3
"""
Runs every experiment for the five lands episode and writes data/*.csv.
    python3 run_experiments.py               # 40,000 games each way
    python3 run_experiments.py --games 5000  # quick draft
Only needs the Python standard library.
"""
import argparse
import csv
import os
from multiprocessing import Pool

from fivelands import TURNS, hand_test, parse_card

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
KEYS = ["cmdr_turn", "cmdr_by_t4", "cmdr_by_t5", "spent_t1_t4", "spent_t1_t6", "spent_t1_t8",
        "spent_t1_t10", "spent_t1_t12", "cast_t1_t8", "cast_t1_t12", "idle_t2_t8", "empty_t6",
        "empty_t8", "missed_t1_t6", "drawn_t1_t8", "mulls"]
PER_TURN = [f"spent_t{t}" for t in range(1, TURNS + 1)]


def cards(*t):
    return [parse_card(str(x)) for x in t]


def run(kw):
    tag = kw.pop("tag")
    r = hand_test(**kw)
    k, m = r["keep"], r["mulligan"]
    gap = [k[p] - m[p] for p in PER_TURN]
    out = {"tag": tag, "hand_lands": kw.get("lands", 5), "deck_avg": r["deck_avg"],
           "deck_lands": r["deck_lands"], "ramp": r["ramp"], "draw": r["draw"],
           "commander": r["commander"], "free_used": int(r["already_mulled"])}
    for side, d in (("keep", k), ("mull", m)):
        for key in KEYS + PER_TURN:
            out[f"{side}_{key}"] = round(d[key], 4)
    for t, g in zip(range(1, TURNS + 1), gap):
        out[f"gap_t{t}"] = round(g, 4)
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
    # Base deck: the mana curve video's deck. 36 lands, 8 ramp, 10 draw,
    # typical curve (average 3.17), 4-mana commander.
    base = dict(games=g)
    both = (False, True)
    jobs = {}
    # 1. The hand: 5 lands + 2 random cards, kept vs mulliganed, with the
    #    free mulligan and with it used up.
    jobs["1_the_hand.csv"] = [
        dict(tag="5 lands" + (", free used" if u else ""), already_mulled=u, **base)
        for u in both]
    # 2. Lands in the hand, 2 to 6 (the rest random cards).
    jobs["2_land_count.csv"] = [
        dict(tag=f"{n} lands" + (", free used" if u else ""), lands=n, already_mulled=u, **base)
        for u in both for n in (2, 3, 4, 5, 6)]
    # 3. What the two cards are.
    hands = [("2", "3"), ("rock", "draw2"), ("draw2", "draw2"), ("engine", "4"),
             ("draw3", "5"), ("4", "5"), ("5", "6"), ("6", "7")]
    jobs["3_what_cards.csv"] = [
        dict(tag=" ".join(t) + (", free used" if u else ""), cards=cards(*t), already_mulled=u,
             **base) for u in both for t in hands]
    # 4. Card draw in the deck: 0 to 20 draw cards.
    jobs["4_deck_draw.csv"] = [
        dict(tag=f"{d} draw" + (", free used" if u else ""), draw=d, already_mulled=u, **base)
        for u in both for d in (0, 5, 10, 15, 20)]
    # 5. Commander mana value 2-7.
    jobs["5_commander.csv"] = [
        dict(tag=f"commander {c}" + (", free used" if u else ""), commander=c, already_mulled=u,
             **base) for u in both for c in range(2, 8)]
    # 6. Deck's average mana value, and its land count.
    jobs["6_deck.csv"] = (
        [dict(tag=f"avg {a / 10:.1f}" + (", free used" if u else ""), avg=a / 10,
              already_mulled=u, **base) for u in both for a in (26, 30, 34, 38, 42)]
        + [dict(tag=f"{n} deck lands" + (", free used" if u else ""), deck_lands=n,
                already_mulled=u, **base) for u in both for n in (33, 38, 40)])

    flat = [(name, kw) for name, lst in jobs.items() for kw in lst]
    with Pool() as pool:
        res = pool.map(run, [dict(kw) for _, kw in flat])
    for name in jobs:
        write(name, [r for (n, _), r in zip(flat, res) if n == name])


if __name__ == "__main__":
    main()
