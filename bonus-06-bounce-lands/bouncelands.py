#!/usr/bin/env python3
"""
Are bounce lands worth two lands?

A viewer question. A bounce land (Simic Growth Chamber, Azorius Chancery and
the rest of the Ravnica cycle) enters tapped, returns a land you control to
your hand, and taps for two mana. One card, two mana, and another land drop
for next turn. So is it worth two lands, or some other value?

Monte Carlo goldfish sim for a 99-card Commander library. It uses the mana
curve episode's deck and play rules (../curve/curve.py). Same table rules as
every earlier video: London mulligan, first mulligan free, everyone draws on
turn 1. Games run 12 turns. Land searches take a random basic.

How a bounce land is played:
  - You need another land out first. On its own it would return itself.
  - You tap your lands for mana before you play it, so the turn it comes down
    costs you the same as a tapped land.
  - It returns a basic (or a tapped land if you have no basic out).
  - If you hold another land too, you play the bounce land unless the other
    land lets you spend more mana this turn (--policy smart). "asap" always
    plays it first, "last" only plays it when it's your only land.
  - For mulligans it counts as one land, and only next to another land.
    --keep-pair also keeps one land plus one bounce land without cheap help.

Every deck of the same size is played with the same shuffles.

    python3 bouncelands.py deck --lands 36 --bounces 4 --compare
    python3 bouncelands.py deck --lands 33 --bounces 3 --compare
    python3 bouncelands.py hand --basics 1 --bounces 1

Requires only the Python standard library.
"""
import argparse
import json
import os
import random
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "curve"))
from curve import (BOUNCE, CHEAP_HELP, LAND, LANDS, ROCK, TURNS,  # noqa: E402
                   Tally, avg_mv, bottom_cards, build_deck, count, draw_mix, keep_rule,
                   play, ramp_mix)


def mulligan(deck, rng, keep_pair=False, mulls=0):
    """The curve episode's London mulligan. keep_pair: always keep seven cards
    with one other land and one bounce land (normally that's a two-land hand,
    so it needs ramp or a cheap draw card).
    mulls=1 starts after the free mulligan."""
    while True:
        lib = deck[:]
        rng.shuffle(lib)
        hand, lib = lib[:7], lib[7:]
        to_bottom = max(0, mulls - 1)
        pair = keep_pair and count(hand, BOUNCE) == 1 and count(hand, *LANDS) == 2
        if to_bottom >= 4 or pair or keep_rule(hand, mulls, to_bottom):
            kept = bottom_cards(hand, to_bottom)
            rest = list(hand)
            for c in kept:
                rest.remove(c)
            return kept, lib + rest, mulls
        mulls += 1


class BounceTally(Tally):
    """The curve tally plus land drops, land mana and the 99's own spells."""

    def game(self, r, mulls):
        super().game(r, mulls)
        a = self.add
        a("bounced", r["bounced"])
        a("cmdr_by_t3", r["cmdr_turn"] <= 3)
        a("cmdr_by_t4", r["cmdr_turn"] <= 4)
        a("cmdr_by_t5", r["cmdr_turn"] <= 5)
        a("missed_t1_t4", r["missed"][3])
        a("missed_t1_t8", r["missed"][7])
        a("missed_t1_t10", r["missed"][9])
        a("discard_early", r["discards"][3])
        for t in range(1, self.turns + 1):
            a(f"lands_t{t}", r["lands"][t - 1])
            a(f"lands_ok_t{t}", r["lands"][t - 1] >= t)


def deck_test(lands=36, bounces=0, tapped=0, ramp=8, draw=10, commander=4, policy="smart",
              keep_pair=False, land_killed=0, games=20000, seed=1, turns=TURNS):
    """Whole games with the mulligan rule. lands: all lands, bounce lands and
    tapped lands included."""
    deck = build_deck(lands, ramp_mix(ramp), draw_mix(draw), tapped=tapped, bounces=bounces)
    rng = random.Random(seed)
    srng = random.Random(seed + 1_000_003)
    t = BounceTally(turns, commander)
    for _ in range(games):
        h, lib, m = mulligan(deck, rng, keep_pair)
        t.game(play(h, lib, commander, turns, search_rng=srng, bounce_policy=policy,
                    land_killed=land_killed), m)
    r = t.result()
    r.update({"lands": lands, "bounces": bounces, "tapped": tapped, "ramp": ramp, "draw": draw,
              "commander": commander, "policy": policy, "keep_pair": keep_pair,
              "land_killed": land_killed, "deck_avg": round(avg_mv(deck), 3)})
    return r


def hand_test(basics=1, bounces=1, rocks=0, lands=36, deck_bounces=4, ramp=8, draw=10,
              commander=4, mull=False, cheap_help=True, games=20000, seed=1, turns=TURNS):
    """Keep one kind of opening seven (these lands, the rest random nonland
    cards; rocks: how many of those are 2-mana rocks, exactly), or take the
    free mulligan (mull=True). cheap_help=False: no ramp and no cheap draw
    card among the random ones."""
    deck = build_deck(lands, ramp_mix(ramp), draw_mix(draw), bounces=deck_bounces)
    rng = random.Random(seed)
    srng = random.Random(seed + 1_000_003)
    t = BounceTally(turns, commander)
    fixed = [(LAND, 0)] * basics + [(BOUNCE, 0)] * bounces + [(ROCK, 2)] * rocks
    for _ in range(games):
        if mull:
            h, lib, m = mulligan(deck, rng, mulls=1)
        else:
            pool = deck[:]
            for c in fixed:
                pool.remove(c)
            rng.shuffle(pool)
            h, lib = list(fixed), []
            for c in pool:
                if len(h) < 7 and c[0] not in LANDS and c != (ROCK, 2) and (
                        cheap_help or c[0] not in CHEAP_HELP):
                    h.append(c)
                else:
                    lib.append(c)
            rng.shuffle(lib)
            m = 0
        t.game(play(h, lib, commander, turns, search_rng=srng), m)
    r = t.result()
    r.update({"basics": basics, "hand_bounces": bounces, "rocks": rocks, "lands": lands,
              "bounces": deck_bounces, "commander": commander, "mull": mull,
              "cheap_help": cheap_help})
    return r


ROWS = [("Bounce lands played", "bounced", "{:.2f}"),
        ("Missed land drops, turns 1-6", "missed_t1_t6", "{:.2f}"),
        ("Missed land drops, turns 1-8", "missed_t1_t8", "{:.2f}"),
        ("Mana your lands make, turn 6", "lands_t6", "{:.2f}"),
        ("Commander out by turn 4", "cmdr_by_t4", "{:.1%}"),
        ("Mana on spells, turns 1-6", "spent_t1_t6", "{:.1f}"),
        ("Mana on spells, turns 1-8", "spent_t1_t8", "{:.1f}"),
        ("Mana on spells, turns 1-10", "spent_t1_t10", "{:.1f}"),
        ("Cards discarded, turns 1-10", "discards_t1_t10", "{:.2f}"),
        ("Mulligans", "mulls", "{:.2f}")]


def table(cols):
    print(f"{'':32}" + "".join(f"{h:>18}" for h, _ in cols))
    for label, key, fmt in ROWS:
        print(f"{label:32}" + "".join(f"{fmt.format(r[key]):>18}" for _, r in cols))


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    d = sub.add_parser("deck", help="play whole games with one deck")
    h = sub.add_parser("hand", help="keep or mulligan a hand with a bounce land")
    for p, b, what in ((d, 4, "bounce lands in the deck"), (h, 1, "bounce lands in the hand")):
        p.add_argument("--lands", type=int, default=36,
                       help="all lands in the deck, bounce lands included (default 36)")
        p.add_argument("--bounces", type=int, default=b, help=f"{what} (default {b})")
        p.add_argument("--ramp", type=int, default=8)
        p.add_argument("--draw", type=int, default=10)
        p.add_argument("--commander", type=int, default=4)
        p.add_argument("--games", type=int, default=20000)
        p.add_argument("--seed", type=int, default=1)
        p.add_argument("--json", action="store_true")
    d.add_argument("--policy", choices=("smart", "asap", "last"), default="smart",
                   help="when to play a bounce land if you hold another land too")
    d.add_argument("--keep-pair", action="store_true",
                   help="always keep one land plus one bounce land")
    d.add_argument("--land-killed", type=int, default=0, metavar="TURN",
                   help="an opponent destroys your best land at the end of this turn")
    d.add_argument("--compare", action="store_true",
                   help="also play the deck with basics instead, and with two basics per bounce land")
    h.add_argument("--basics", type=int, default=1, help="other lands in the hand (default 1)")
    h.add_argument("--rocks", type=int, default=0, help="2-mana rocks in the hand")
    h.add_argument("--no-help", action="store_true",
                   help="no ramp or cheap draw among the other cards")
    h.add_argument("--deck-bounces", type=int, default=4)
    a = ap.parse_args()
    kw = dict(ramp=a.ramp, draw=a.draw, commander=a.commander, games=a.games, seed=a.seed)
    if a.mode == "deck":
        kw["land_killed"] = a.land_killed
        cols = [("This deck", deck_test(a.lands, a.bounces, policy=a.policy,
                                        keep_pair=a.keep_pair, **kw))]
        if a.compare and a.bounces:
            cols.append(("1 basic each", deck_test(a.lands, 0, **kw)))
            cols.append(("2 basics each", deck_test(a.lands + a.bounces, 0, **kw)))
        head = (f"Deck: {a.lands} lands, {a.bounces} of them bounce lands, {a.ramp} ramp, "
                f"{a.draw} draw, {a.commander}-mana commander.")
    else:
        hk = dict(lands=a.lands, deck_bounces=a.deck_bounces, **kw)
        cols = [("Keep", hand_test(a.basics, a.bounces, a.rocks, cheap_help=not a.no_help, **hk)),
                ("Free mulligan", hand_test(mull=True, **hk))]
        head = (f"Hand: {a.basics} basics, {a.bounces} bounce lands, {a.rocks} rocks. Deck: "
                f"{a.lands} lands, {a.deck_bounces} of them bounce lands.")
    if a.json:
        print(json.dumps({n: c for n, c in cols}, indent=2))
        sys.exit()
    print(f"{head} {a.games:,} games, {TURNS} turns.\n")
    table(cols)
