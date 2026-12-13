#!/usr/bin/env python3
"""
Checks the ramp video's on-screen numbers against a rerun where Rampant Growth
and Cultivate take a random land from the library (what a real search and
shuffle does) instead of the next land down (what the published sim did).

    python3 run_experiments.py --random-search --out data_random_search
    python3 compare_random_search.py > random_search_check.md

Reads data/ (published) and data_random_search/ (corrected). Same shuffles in
both, so the differences come from the land search alone.
"""
import csv
import os

HERE = os.path.dirname(os.path.abspath(__file__))


def read(folder, name):
    with open(os.path.join(HERE, folder, name)) as f:
        return list(csv.DictReader(f))


def val(rows, key, **match):
    for r in rows:
        if all(r[k] == str(v) for k, v in match.items()):
            return float(r[key])
    raise KeyError(match)


def best_range(by, c):
    rows = [r for r in by if r["commander"] == str(c)]
    m = max(float(r["spent_t1_t8"]) for r in rows)
    ok = sorted(int(r["ramp"]) for r in rows if float(r["spent_t1_t8"]) >= m - 0.2)
    return f"{ok[0]}-{ok[-1]}"


def best_range_4(sweep):
    sp = [float(r["spent_t1_t8"]) for r in sweep]
    m = max(sp)
    ok = [int(r["ramp"]) for r, v in zip(sweep, sp) if v >= m - 0.2]
    return f"{ok[0]}-{ok[-1]}"


def numbers(folder):
    """Every number the script says or a chart labels, keyed by a short name."""
    hand = read(folder, "6_opening_hand.csv")
    sweep = read(folder, "1_ramp_sweep.csv")
    by = read(folder, "2_by_commander_cost.csv")
    kinds = read(folder, "3_ramp_kinds.csv")
    cut = read(folder, "5_cut_lands_for.csv")
    base = sweep[0]
    n = {}
    pct = lambda v: f"{100 * v:.0f}%"
    for tag, lab in (("no ramp in hand", "no ramp"), ("rock in hand", "2-mana rock"),
                     ("sol ring in hand", "Sol Ring")):
        n[f"Opening hand, {lab}: commander by T3"] = pct(val(hand, "cmdr_by_t3", tag=tag))
        n[f"Opening hand, {lab}: mana on spells T1-6"] = f"{val(hand, 'spent_t1_t6', tag=tag):.1f}"
    n["Opening hand, Sol Ring: average commander turn"] = f"{val(hand, 'cmdr_turn', tag='sol ring in hand'):.2f}"
    for k in (0, 10, 24):
        n[f"{k} ramp: commander turn"] = f"{float(sweep[k]['cmdr_turn']):.2f}"
    n["10 ramp: commander by T3"] = pct(float(sweep[10]["cmdr_by_t3"]))
    for k in (10, 20):
        for t in (2, 3, 6, 8, 10):
            d = float(sweep[k][f"spent_t{t}"]) - float(base[f"spent_t{t}"])
            n[f"{k} ramp vs none: mana on spells, by T{t}"] = f"{d:+.2f}"
        n[f"{k} ramp: mana unused T1-8"] = f"{float(sweep[k]['wasted_t1_t8']):.1f}"
    sol = val(kinds, "spent_t1_t6", tag="sol ring only") - val(kinds, "spent_t1_t6", tag="no ramp")
    mix = val(kinds, "spent_t1_t6", tag="typical mix") - val(kinds, "spent_t1_t6", tag="sol ring only")
    n["Sol Ring alone vs no ramp, T1-6"] = f"{sol:+.2f}"
    n["Next nine ramp on top of Sol Ring, T1-6"] = f"{mix:+.2f}"
    n["4-mana commander: best ramp count (T1-8, within 0.2)"] = best_range_4(sweep)
    sp = [float(r["spent_t1_t8"]) for r in sweep]
    n["4-mana: ramp counts that do worse than 0 ramp by T8"] = \
        ", ".join(str(i) for i, v in enumerate(sp) if v < sp[0]) or "none"
    for c in (2, 3, 4, 5, 6, 7):
        n[f"{c}-mana commander: best ramp count"] = best_range(by, c)
    for c, k in ((3, 0), (3, 20), (7, 0), (7, 12)):
        n[f"{c}-mana commander, {k} ramp: commander turn"] = f"{val(by, 'cmdr_turn', commander=c, ramp=k):.2f}"
    for tag in ("no ramp", "4 more lands", "10 cultivate", "10 rampant growth", "10 rocks", "10 dorks"):
        n[f"Ten slots: {tag}, commander turn"] = f"{val(kinds, 'cmdr_turn', tag=tag):.2f}"
        n[f"Ten slots: {tag}, mana on spells T1-6"] = f"{val(kinds, 'spent_t1_t6', tag=tag):.2f}"
    n["Ten slots: 10 cultivate, mana on spells T1-10"] = f"{val(kinds, 'spent_t1_t10', tag='10 cultivate'):.2f}"
    n["Ten slots: 10 rampant growth, stuck on 2 lands T4"] = pct(val(kinds, "p_stuck_on_2_t4", tag="10 rampant growth"))
    for tag in ("rock", "spell"):
        for l in (37, 30):
            n[f"Cut lands for {tag}, {l} lands: commander turn"] = f"{val(cut, 'cmdr_turn', tag=tag, lands=l):.2f}"
            n[f"Cut lands for {tag}, {l} lands: mana on spells T1-8"] = f"{val(cut, 'spent_t1_t8', tag=tag, lands=l):.2f}"
            n[f"Cut lands for {tag}, {l} lands: stuck on 2 lands T4"] = \
                f"{100 * val(cut, 'p_stuck_on_2_t4', tag=tag, lands=l):.1f}%"
    return n


def biggest(name, key):
    pub, fix = read("data", name), read("data_random_search", name)
    best = (0, None)
    for a, b in zip(pub, fix):
        d = float(b[key]) - float(a[key])
        if abs(d) > abs(best[0]):
            best = (d, a)
    return best


def main():
    pub, fix = numbers("data"), numbers("data_random_search")
    print("| Number in the video | Published | Random land search |")
    print("|---|---|---|")
    for k in pub:
        mark = "" if pub[k] == fix[k] else " *"
        print(f"| {k} | {pub[k]} | {fix[k]}{mark} |")
    print("\n`*` = differs at the precision shown.\n")
    print("Largest change in any deck, per measure (corrected minus published):\n")
    for name in ("1_ramp_sweep.csv", "2_by_commander_cost.csv", "3_ramp_kinds.csv",
                 "4_lands_vs_ramp.csv", "5_cut_lands_for.csv", "6_opening_hand.csv"):
        for key in ("cmdr_turn", "spent_t1_t6", "spent_t1_t8", "spent_t1_t10"):
            d, row = biggest(name, key)
            print(f"- {name} {key}: {d:+.3f} ({row['tag']}, {row['lands']} lands, "
                  f"{row['ramp']} ramp, MV {row['commander']})")


if __name__ == "__main__":
    main()
