#!/usr/bin/env python3
"""
The Python behind the web page's "Test a deck" tab.

The page (web/sim.js) plays the exact same games as this script, so you can
check any number it shows:

    python3 web/websim.py deck --lands 36 --ramp 8 --draw 10 --commander 4
    python3 web/websim.py deck --tapped 8 --fetches 4
    python3 web/websim.py deck --colors GUR --duals 1 --two-color 9 --tapped 4 --commander 5
    python3 web/websim.py deck --colors GUR --pips CC
    python3 web/websim.py deck --curve 6 9 6 0 9 8 7 0

It uses the videos' code, nothing new:
  - No colors: curve/curve.py (the mana curve video), with tapped lands from
    the tapped lands video and fetchlands from the deck thinning video.
  - Colors: the mana base and pips from colors/fixing.py (the lands in 2 to 5
    colors video), played by missing-color/colorsim.py.
  - A curve by mana value: curve-shape/shape.py (the curve shape video), with
    its casting rule: each turn, cast the combination of spells that uses the
    most mana (--fit best). Without a curve you cast the biggest spell that
    fits, as in the earlier videos (--fit biggest).
So these give the same numbers as the videos' own scripts:

    websim.py deck --curve 6 9 6 0 9 8 7 0      = shape.py deck --curve 6 9 6 0 9 8 7 0
    websim.py deck --colors GUR --duals 1 --two-color 9 --tapped 3 --commander 5
        = fixing.py deck --colors GUR --tower 1 --duals 6 --tapped-duals 3

(A few of the color video's decks have a two-color card that costs 1 and needs
two mana. Here it needs one, so those decks come out up to about 0.1 mana
apart. See cap_pips in fixing.py.)

Land search takes a random basic, as in the hand videos. Same table rules as
every video: London mulligan, first mulligan free, everyone draws on turn 1,
12 turns of goldfish.

The "Test a hand" tab uses five-lands/fivelands.py (no colors) and
missing-color/missingcolor.py (colors) directly.

Requires only the Python standard library.
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curve"))
sys.path.insert(0, os.path.join(HERE, "..", "missing-color"))
sys.path.insert(0, os.path.join(HERE, "..", "colors"))
import curve  # noqa: E402
import colorsim  # noqa: E402
import fixing  # noqa: E402
from missingcolor import ColorTally  # noqa: E402

# Random(seed + this) picks land searches: 7919 in the hand and color videos,
# 1000 in the curve shape video.
SEARCH_SEED = {"biggest": 7919, "best": 1000}


def deck_test(lands=36, ramp=8, draw=10, avg=None, commander=4, tapped=0, fetches=0,
              colors="", duals=0, two_color=0, pips="normal", by_cost=None, fit=None,
              games=20000, seed=1, turns=curve.TURNS):
    """duals: lands that make all your colors. two_color: lands that make two of
    them. tapped: how many lands enter tapped (two-color ones first, then the
    ones that make all your colors, then basics). by_cost: eight numbers, how
    many spells cost 1, 2, ... 7 and 8+ (instead of avg)."""
    rm, dm = curve.ramp_mix(ramp), curve.draw_mix(draw)
    if by_cost:
        slots = 99 - lands - ramp - draw
        if len(by_cost) != 8 or min(by_cost) < 0 or sum(by_cost) != slots:
            raise ValueError(f"the curve needs eight numbers that add up to {slots}")
        cv = {mv: n for mv, n in enumerate(by_cost, 1) if n}
    else:
        cv = curve.curve_for(avg, lands, rm, dm) if avg is not None else None
    fit = fit or ("best" if by_cost else "biggest")
    rng = random.Random(seed)
    search = random.Random(seed + SEARCH_SEED[fit])
    if colors:
        two_tapped = min(tapped, two_color) if len(colors) > 1 else 0
        deck = fixing.color_deck(curve.build_deck(lands, rm, dm, cv), colors=colors, tower=duals,
                                 duals=two_color - two_tapped, tapped_duals=two_tapped,
                                 more_tapped=tapped - two_tapped, fetches=fetches, pips=pips,
                                 cap_pips=True)
        t = ColorTally(turns, commander)
        for _ in range(games):
            h, lib, m = colorsim.mulligan(deck, rng, 0)
            t.game(colorsim.play(h, lib, commander, cmdr_colors=colors, deck_colors=colors,
                                 turns=turns, search_rng=search, fit=fit), m)
        plain = [c[:2] for c in deck]
    else:
        deck = curve.build_deck(lands, rm, dm, cv, tapped=tapped, fetches=fetches)
        t = curve.Tally(turns, commander)
        for _ in range(games):
            h, lib, m = curve.mulligan(deck, rng)
            t.game(curve.play(h, lib, commander, turns, search_rng=search, fit=fit), m)
        plain = deck
    r = t.result()
    r.update({"lands": lands, "ramp": ramp, "draw": draw, "commander": commander,
              "tapped": tapped, "fetches": fetches, "colors": colors, "duals": duals,
              "two_color": two_color, "pips": pips, "fit": fit,
              "avg": round(curve.avg_mv(plain), 3)})
    return r


ROWS = [("Commander cast on turn", "cmdr_turn", "{:.2f}"),
        ("Commander out on curve", "cmdr_on_time", "{:.1%}"),
        ("Mana on spells, turns 1-6", "spent_t1_t6", "{:.1f}"),
        ("Mana on spells, turns 1-8", "spent_t1_t8", "{:.1f}"),
        ("Mana on spells, turns 1-10", "spent_t1_t10", "{:.1f}"),
        ("Spells cast, turns 1-8", "cast_t1_t8", "{:.1f}"),
        ("No spell cast in turns 1-4", "no_spell_t1_t4", "{:.1%}"),
        ("Missed land drops, turns 1-6", "missed_t1_t6", "{:.2f}"),
        ("Mulligans per game", "mulls", "{:.2f}")]
COLOR_ROWS = [("All your colors by turn 3", "colors_by_t3", "{:.1%}"),
              ("All your colors by turn 4", "colors_by_t4", "{:.1%}"),
              ("Cards stuck (wrong colors), T4", "color_stuck_t4", "{:.2f}")]


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    d = sub.add_parser("deck", help="play whole games with one deck")
    d.add_argument("--lands", type=int, default=36)
    d.add_argument("--ramp", type=int, default=8)
    d.add_argument("--draw", type=int, default=10)
    d.add_argument("--avg", type=float, default=None,
                   help="average mana value of your nonland cards (default: the typical curve)")
    d.add_argument("--commander", type=int, default=4)
    d.add_argument("--tapped", type=int, default=0, help="lands that enter tapped")
    d.add_argument("--fetches", type=int, default=0, help="lands that are fetchlands")
    d.add_argument("--colors", default="", help="your colors, like GU or WUBRG (default: no colors)")
    d.add_argument("--duals", type=int, default=0,
                   help="with --colors: lands that make all your colors")
    d.add_argument("--two-color", type=int, default=0,
                   help="with --colors: lands that make two of your colors")
    d.add_argument("--pips", choices=fixing.PIPS, default="normal",
                   help="with --colors: how many colored pips your spells need (see colors/fixing.py)")
    d.add_argument("--curve", type=int, nargs=8, default=None,
                   metavar=("N1", "N2", "N3", "N4", "N5", "N6", "N7", "N8"),
                   help="how many spells cost 1, 2, 3, 4, 5, 6, 7 and 8+ (instead of --avg)")
    d.add_argument("--fit", choices=("biggest", "best"), default=None,
                   help="which spells to cast (default: best with --curve, biggest without)")
    d.add_argument("--games", type=int, default=20000)
    d.add_argument("--seed", type=int, default=1)
    d.add_argument("--json", action="store_true")
    a = ap.parse_args()
    try:
        r = deck_test(a.lands, a.ramp, a.draw, a.avg, a.commander, a.tapped, a.fetches,
                      a.colors.upper(), a.duals, a.two_color, a.pips, a.curve, a.fit,
                      a.games, a.seed)
    except ValueError as e:
        ap.error(str(e))
    if a.json:
        print(json.dumps(r, indent=2))
        sys.exit()
    print(f"Deck: {a.lands} lands ({a.tapped} tapped, {a.fetches} fetchlands"
          + (f", {a.duals} make all of {r['colors']}, {a.two_color} make two of them" if r["colors"] else "") + f"), {a.ramp} ramp, "
          f"{a.draw} draw, average mana value {r['avg']:.2f}, {a.commander}-mana commander. "
          f"{a.games:,} games.\n")
    for label, key, fmt in ROWS + (COLOR_ROWS if r["colors"] else []):
        print(f"{label:34}{fmt.format(r[key]):>8}")
