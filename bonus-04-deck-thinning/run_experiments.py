#!/usr/bin/env python3
"""
Runs every experiment for bonus video 4 and writes data/*.csv.
    python3 run_experiments.py               # 40,000 games per deck
    python3 run_experiments.py --games 5000  # quick draft
Only needs the Python standard library.
"""
import argparse
import csv
import os
from multiprocessing import Pool

from thin import TURNS, deck_test, next_draw_odds, ramp_custom

HERE = os.path.dirname(os.path.abspath(__file__))
DATA = os.path.join(HERE, "data")
KEYS = ["thinned", "land_draws_t1_t6", "land_draws_t1_t12", "spell_draws_t1_t6",
        "spell_draws_t1_t12", "missed_t1_t4", "missed_t1_t8", "cmdr_by_t4", "cmdr_turn",
        "spent_t1_t6", "spent_t1_t8", "spent_t1_t10", "spent_t1_t12", "cast_t1_t12", "mulls"] + \
       [f"land_share_t{t}" for t in range(1, TURNS + 1)] + \
       [f"lands_ok_t{t}" for t in range(1, 7)]


def run(kw):
    tag = kw.pop("tag")
    r = deck_test(**kw)
    out = {"tag": tag}
    for k in ("fetches", "lands", "ramp", "draw", "commander", "ramp_thins", "search",
              "deck_avg", "games"):
        out[k] = int(r[k]) if isinstance(r[k], bool) else r[k]
    for k in ("n_growth", "n_cultivate"):
        out[k] = r.get(k, 0)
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
    # Base: the mana curve video's deck (36 lands, 8 ramp in the typical mix,
    # 10 draw, average 3.17, 4-mana commander). Same seed everywhere, so a
    # fetch deck and the same deck with basics get the same shuffles.
    base = dict(games=g)
    jobs = {}
    # 1. How many of the 36 lands are fetches, 0 to 12.
    jobs["1_fetch_sweep.csv"] = [dict(tag=f"{n} fetches", fetches=n, **base) for n in range(13)]
    # 2. Cutting basics instead (no fetches), to put the thinning in land terms.
    jobs["2_cut_lands.csv"] = [dict(tag=f"{n} lands", lands=n, **base) for n in range(32, 39)]
    # 3. Land ramp: Sol Ring plus 0-8 Cultivates (or Kodama's Reach), with and
    #    without the thinning. The difference is the thinning; the rest is ramp.
    jobs["3_cultivate.csv"] = [
        dict(tag=f"{n} cultivate, {'thins' if th else 'no thinning'}", ramp=ramp_custom(1, cult=n),
             ramp_thins=th, **base)
        for n in (0, 2, 4, 6, 8) for th in (True, False)]
    # 4. The most thinning a real deck could do: 12 fetches, 8 Cultivates and
    #    4 Rampant Growths, against the same deck with basics and no thinning.
    heavy = ramp_custom(1, growth=4, cult=8)
    jobs["4_max_thin.csv"] = [
        dict(tag="max thinning", fetches=12, ramp=heavy, **base),
        dict(tag="same deck, no thinning", fetches=0, ramp=heavy, ramp_thins=False, **base),
        dict(tag="typical deck", **base),
        dict(tag="typical deck, 1 more draw two", draw=11, **base)]
    # 5. The myth: if a fetch took the land you were about to draw. The old
    #    "next basic" search against the real one (a random basic).
    jobs["5_next_or_random.csv"] = [
        dict(tag=f"{n} fetches, {s}", fetches=n, search=s, **base)
        for n in (0, 10) for s in ("random", "next")]

    flat = [(name, kw) for name, lst in jobs.items() for kw in lst]
    with Pool() as pool:
        res = pool.map(run, [kw for _, kw in flat])
    for name in jobs:
        write(name, [r for (n, _), r in zip(flat, res) if n == name])
    # 6. Exact odds your draw is a land, by how many basics are already out.
    rows = []
    for turn in (3, 6, 10):
        for k in (0, 1, 2, 3, 5, 10):
            b, a = next_draw_odds(36, turn, k)
            rows.append({"tag": f"turn {turn}, {k} thinned", "turn": turn, "thinned": k,
                         "land_odds": round(a, 4), "change_pts": round(100 * (a - b), 3)})
    write("6_next_draw_odds.csv", rows)


if __name__ == "__main__":
    main()
