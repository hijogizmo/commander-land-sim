#!/usr/bin/env python3
"""
How many lands, ramp and draw does your Commander deck need?

One deck template built from the earlier videos' answers, played as a whole.
Monte Carlo goldfish sim for a 99-card Commander deck in one to five colors.
It uses the deck builder and mana bases from ../colors/fixing.py, the colored
mana from ../missing-color/colorsim.py and the play rules from
../curve/curve.py, with the later fixes switched on:

  - each turn you cast the combination of spells that uses the most mana
    (the curve shape episode's rule)
  - land searches take a random basic, then you shuffle
  - no 1-mana card needs two colored pips

Same table rules as every earlier video: London mulligan, first mulligan
free, everyone draws on turn 1. Games run 12 turns.

    python3 template.py deck --commander 4              # the template, played
    python3 template.py deck --commander 7 --colors WUBRG
    python3 template.py deck --commander 4 --lands 33 --ramp 5 --compare
    python3 template.py deck --commander 5 --curve 5 9 8 6 2 7 6 2

What you don't set comes from the template. --compare plays the template next
to your version. "Spells" are all the slots left over: threats, removal, board
wipes, protection, synergy. The sim only sees their mana cost, so it can tell
you how many slots you have left, not how to split them.

Requires only the Python standard library.
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "colors"))
from fixing import (TURNS, avg_mv, build_deck, color_deck, curve_for, draw_mix,  # noqa: E402
                    mulligan, play, ramp_mix)

SLOTS = range(1, 9)
# Spells at 1, 2, 3, 4, 5, 6, 7 and 8+ mana, out of 45. They get scaled to
# the slots you have. Each one is thin at its own commander's cost.
CURVES = {
    "fast": (6, 14, 3, 10, 8, 4, 0, 0),       # 3-mana commander, cheap spells
    "mid": (6, 9, 6, 0, 9, 8, 7, 0),          # 4-mana commander, from the curve shape video
    "big": (6, 8, 5, 6, 8, 9, 0, 3),          # 7-mana commander
}
# Lands, ramp, draw and curve by your commander's mana value. 3, 4 and 7 are
# the video's three decks. The others follow the same rules: ramp is about twice
# your commander's cost, topping out at 10 to 12, and the curve is thin at your commander's cost.
TEMPLATE = {
    2: (36, 4, 6, (6, 4, 10, 10, 8, 5, 2, 0)),
    3: (36, 6, 6, CURVES["fast"]),
    4: (37, 8, 10, CURVES["mid"]),
    5: (37, 10, 10, (4, 8, 5, 9, 1, 10, 7, 1)),
    6: (38, 10, 10, (4, 8, 7, 9, 9, 0, 6, 2)),
    7: (38, 12, 10, CURVES["big"]),
}
# Mana bases by number of colors: (any-color lands, untapped duals, tapped duals).
BASES = {1: (0, 0, 0), 2: (1, 10, 0), 3: (1, 12, 4), 4: (6, 12, 4), 5: (8, 12, 4)}


def template(commander=4, colors="GUR"):
    """The template for this commander, as keyword arguments for deck_test."""
    lands, ramp, draw, curve = TEMPLATE[min(max(commander, 2), 7)]
    tower, duals, tapped = BASES[len(colors)]
    return dict(curve=curve, commander=commander, lands=lands, ramp=ramp, draw=draw,
                colors=colors, tower=tower, duals=duals, tapped_duals=tapped)


def fill(shares, n):
    """Whole cards per slot that add up to n, as close to the shares as possible."""
    tot = sum(shares)
    raw = [n * s / tot for s in shares]
    out = [int(x) for x in raw]
    order = sorted(range(len(raw)), key=lambda i: raw[i] - out[i], reverse=True)
    for i in order[:n - sum(out)]:
        out[i] += 1
    return tuple(out)


def usual_curve(avg, lands, ramp, draw):
    """The earlier videos' usual curve at this average, as eight numbers."""
    c = curve_for(avg, lands, ramp_mix(ramp), draw_mix(draw))
    return tuple(c.get(mv, 0) for mv in SLOTS)


def deck_test(curve, commander=4, lands=37, ramp=8, draw=10, colors="GUR", tower=1,
              duals=12, tapped_duals=4, games=20000, seed=1, cmdr_colors=None):
    """Whole games with the mulligan rule. curve: eight numbers, scaled to the
    spell slots that lands, ramp and draw leave. Per turn t (1 to 12):
      spent_t    mana spent on your commander and spells so far
      unused_t   mana you had and didn't use so far
      cmdr_by_t  share of games with your commander out
    slow: share of games with no spell cast in turns 1 to 4 (your commander,
    ramp and draw don't count). stuck_5: cards in hand on turn 5 that you have
    the wrong colors for."""
    slots = 99 - lands - ramp - draw
    if slots < 1:
        raise ValueError("no room left for spells")
    curve = fill(curve, slots)
    if len(colors) == 1:
        tower = duals = tapped_duals = 0
    deck = color_deck(build_deck(lands, ramp_mix(ramp), draw_mix(draw),
                                 {mv: n for mv, n in zip(SLOTS, curve) if n}),
                      colors=colors, tower=tower, duals=duals, tapped_duals=tapped_duals,
                      cap_pips=True)
    cmdr_colors = (colors if cmdr_colors is None else cmdr_colors)[:commander]
    rng, search = random.Random(seed), random.Random(seed + 7919)
    s = {}

    def add(k, v):
        s[k] = s.get(k, 0) + v
    for _ in range(games):
        hand, lib, mulls = mulligan(deck, rng, 0)
        r = play(hand, lib, commander, cmdr_colors=cmdr_colors, deck_colors=colors,
                 search_rng=search, fit="best")
        for t in range(1, TURNS + 1):
            add(f"spent_{t}", r["spent"][t - 1])
            add(f"unused_{t}", r["wasted"][t - 1])
            add(f"cmdr_by_{t}", r["cmdr_turn"] <= t)
        add("slow", r["cast"][3] == 0)
        add("cmdr_turn", r["cmdr_turn"])
        add("stuck_5", r["stuck"][4])
        add("missed_6", r["missed"][5])
        add("sq_8", r["spent"][7] ** 2)
        add("mulls", mulls)
    out = {k: v / games for k, v in s.items()}
    out["on_time"] = out[f"cmdr_by_{commander}"]
    out.update(curve=curve, commander=commander, lands=lands, ramp=ramp, draw=draw,
               slots=slots, colors=colors, tower=tower, duals=duals,
               tapped_duals=tapped_duals, games=games,
               avg=round(avg_mv([c[:2] for c in deck]), 3))
    return out


def show(r):
    print(f"Deck: {r['lands']} lands, {r['ramp']} ramp, {r['draw']} draw, {r['slots']} spells. "
          f"{r['commander']}-mana commander, {r['colors']}.")
    print(f"      Lands: {r['tower']} any-color, {r['duals']} untapped duals, {r['tapped_duals']} tapped "
          f"duals, {r['lands'] - r['tower'] - r['duals'] - r['tapped_duals']} basics.")
    print(f"      Spells at 1 to 8+ mana: {' '.join(map(str, r['curve']))}. "
          f"Average mana value {r['avg']:.1f}.")


def main():
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    d = sub.add_parser("deck", help="play whole games with the template, or your version of it")
    d.add_argument("--commander", type=int, default=4, help="your commander's mana value")
    d.add_argument("--colors", default="GUR", help="your colors, e.g. G, GU, WUBRG")
    for k, h in (("lands", "lands in the 99"), ("ramp", "ramp cards"), ("draw", "card draw"),
                 ("tower", "lands that make every color, untapped"),
                 ("duals", "untapped lands that make two of your colors"),
                 ("tapped-duals", "tapped lands that make two of your colors")):
        d.add_argument(f"--{k}", type=int, help=h)
    d.add_argument("--curve", type=int, nargs=8, metavar=tuple(f"N{i}" for i in SLOTS),
                   help="how many spells cost 1, 2, 3, 4, 5, 6, 7 and 8+ (scaled to your slots)")
    d.add_argument("--compare", action="store_true", help="also play the plain template")
    d.add_argument("--games", type=int, default=20000)
    d.add_argument("--seed", type=int, default=1)
    d.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.commander < 1:
        ap.error("--commander is a mana value, 1 or more")
    if not 1 <= len(a.colors) <= 5 or len(set(a.colors)) != len(a.colors) or set(a.colors) - set("WUBRG"):
        ap.error("--colors is one to five of W U B R G, like GUR")
    base = template(a.commander, a.colors)
    mine = {k: getattr(a, k) for k in ("lands", "ramp", "draw", "tower", "duals", "tapped_duals", "curve")}
    mine = {**base, **{k: v for k, v in mine.items() if v is not None}}
    runs = [("yours" if a.compare else "deck", mine)] + ([("template", base)] if a.compare else [])
    try:
        res = [(name, deck_test(games=a.games, seed=a.seed, **kw)) for name, kw in runs]
    except ValueError as e:
        ap.error(str(e))
    if a.json:
        print(json.dumps([dict(deck=name, **r) for name, r in res], indent=2))
        return
    for name, r in res:
        if a.compare:
            print(f"[{name}]")
        show(r)
    c = min(a.commander, TURNS)
    rows = [(f"Commander out by turn {t}", f"cmdr_by_{t}", "{:.0%}") for t in (c, min(c + 1, TURNS))]
    rows += [(f"Mana on spells, turns 1-{t}", f"spent_{t}", "{:.1f}") for t in (6, 8, 10)]
    rows += [("No spell cast in turns 1-4", "slow", "{:.0%}"),
             ("Cards stuck by color, turn 5", "stuck_5", "{:.2f}")]
    rows = list(dict((r[1], r) for r in rows).values())
    print(f"\n{a.games:,} games." + (" " * 22 + "".join(f"{n:>10}" for n, _ in res) if a.compare else ""))
    for label, key, fmt in rows:
        print(f"{label:34}" + "".join(f"{fmt.format(r[key]):>10}" for _, r in res))


if __name__ == "__main__":
    main()
