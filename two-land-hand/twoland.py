#!/usr/bin/env python3
"""
The two-land hand: keep or mulligan?

Monte Carlo sim for a 99-card Commander library (commander in the command
zone). Same table rules as landsim.py: London mulligan, first mulligan free,
everyone draws on turn 1. New here: nonland cards have a mana value and get
cast, so a hand full of cheap spells can be compared with a hand of big ones.

Card kinds:
  land          one land drop per turn
  rock          2-mana rock that taps for 1 right away (Arcane Signet, Mind Stone)
  draw          2-mana "draw two" (Night's Whisper, Sign in Blood)
  spell N       any other nonland card with mana value N, cast when affordable

Each turn: draw, play a land, cast rocks, then draw spells, then the biggest
spell that fits, again and again until nothing fits. Goldfish: no opponents.

Two ways to use it:
  1. Hand test: you hold a specific 7-card hand on your first draw.
     Keep it, or take the free mulligan? Plays both out many times.
       python3 twoland.py hand --lands 2 --rocks 0 --draw 0 --cheap 2
  2. Policy test: play whole games under a keep rule.
       python3 twoland.py policy --deck-lands 36

Requires only the Python standard library.
"""
import argparse
import json
import random

LAND, ROCK, DRAW, SPELL = "L", "R", "D", "S"
TURNS = 8

# Default deck: 36 lands, 6 rocks, 3 draw-two spells, 54 other spells.
# The spell curve is a typical Commander curve (mana value: count).
DEFAULT_CURVE = {1: 5, 2: 11, 3: 12, 4: 10, 5: 7, 6: 5, 7: 4}


def build_deck(lands=36, rocks=6, draw=3, curve=None):
    curve = dict(curve or DEFAULT_CURVE)
    deck = [(LAND, 0)] * lands + [(ROCK, 2)] * rocks + [(DRAW, 2)] * draw
    spells = []
    for mv in sorted(curve):
        spells += [(SPELL, mv)] * curve[mv]
    # Grow or shrink the spell list so the library is always 99 cards.
    need = 99 - len(deck)
    if need < 0:
        raise ValueError("too many lands, rocks and draw spells")
    rng = random.Random(0)
    while len(spells) > need:
        spells.pop(rng.randrange(len(spells)))
    while len(spells) < need:
        spells.append(spells[rng.randrange(len(spells))])
    return deck + spells


# ---------------------------------------------------------------- keep rules

def count(hand, kind):
    return sum(1 for c in hand if c[0] == kind)


def rule_pilot1(hand, to_bottom):
    """Pilot 1's rule. At 7: 3-5 lands, or 2 lands plus a rock."""
    lands = count(hand, LAND)
    if to_bottom == 0:
        return 3 <= lands <= 5 or (lands == 2 and count(hand, ROCK) >= 1)
    if to_bottom == 1:
        return 2 <= lands <= 6
    return lands >= 1


def rule_keep_two(hand, to_bottom):
    """Keep every 2-land seven. Otherwise the same as pilot 1."""
    lands = count(hand, LAND)
    if to_bottom == 0:
        return 2 <= lands <= 5
    return rule_pilot1(hand, to_bottom)


def rule_two_plus_help(hand, to_bottom):
    """Keep a 2-land seven if it has a rock, a draw spell, or two
    spells costing 2 or less. Otherwise the same as pilot 1."""
    lands = count(hand, LAND)
    if to_bottom == 0 and lands == 2:
        cheap = sum(1 for c in hand if c[0] == SPELL and c[1] <= 2)
        return count(hand, ROCK) + count(hand, DRAW) >= 1 or cheap >= 2
    return rule_pilot1(hand, to_bottom)


def rule_two_with_rock_or_draw(hand, to_bottom):
    """Keep a 2-land seven only with a rock or a draw spell in it.
    Otherwise the same as pilot 1."""
    lands = count(hand, LAND)
    if to_bottom == 0 and lands == 2:
        return count(hand, ROCK) + count(hand, DRAW) >= 1
    return rule_pilot1(hand, to_bottom)


RULES = {"pilot1": rule_pilot1, "keep2": rule_keep_two,
         "keep2help": rule_two_plus_help,
         "keep2rockdraw": rule_two_with_rock_or_draw}


def bottom_cards(hand, k):
    """Bottom k cards: lands above 4 first, then the most expensive spell,
    then draw spells, rocks, lands."""
    hand = list(hand)
    for _ in range(k):
        if count(hand, LAND) > 4:
            pick = (LAND, 0)
        else:
            spells = [c for c in hand if c[0] == SPELL]
            if spells:
                pick = max(spells, key=lambda c: c[1])
            else:
                pick = next(c for c in hand if c[0] in (DRAW, ROCK, LAND))
        hand.remove(pick)
    return hand


def mulligan(deck, rng, rule, mulls=0, free_mull=True):
    """London mulligan from `mulls` mulligans already taken.
    Returns (hand, library, mulls)."""
    while True:
        lib = deck[:]
        rng.shuffle(lib)
        hand, lib = lib[:7], lib[7:]
        to_bottom = max(0, mulls - (1 if free_mull and mulls > 0 else 0))
        if to_bottom >= 4 or rule(hand, to_bottom):
            kept = bottom_cards(hand, to_bottom)
            rest = list(hand)
            for c in kept:
                rest.remove(c)
            return kept, lib + rest, mulls
        mulls += 1


# ---------------------------------------------------------------- one game

def play(hand, lib):
    """Goldfish turns 1-7. Returns per-turn lands, mana, mana spent so far,
    nonland cards seen so far."""
    hand = list(hand)
    pos = 0
    lands = rocks = 0
    spent_total = 0
    seen = sum(1 for c in hand if c[0] != LAND)
    out_lands, out_mana, out_spent, out_seen = [], [], [], []

    def draw(n):
        nonlocal pos, seen
        for _ in range(n):
            if pos < len(lib):
                c = lib[pos]
                pos += 1
                hand.append(c)
                if c[0] != LAND:
                    seen += 1

    for t in range(TURNS):
        draw(1)
        played = False
        if (LAND, 0) in hand:
            hand.remove((LAND, 0))
            lands += 1
            played = True
        avail = lands + rocks
        mana_now = avail
        while avail >= 2 and (ROCK, 2) in hand:
            hand.remove((ROCK, 2))
            rocks += 1
            avail -= 1          # pay 2, the rock taps for 1 right away
            # Rock mana is not counted as "spent": it pays off later as mana.
        while avail >= 2 and (DRAW, 2) in hand:
            hand.remove((DRAW, 2))
            avail -= 2
            spent_total += 2
            draw(2)
            if not played and (LAND, 0) in hand:
                hand.remove((LAND, 0))
                lands += 1
                avail += 1
                mana_now += 1
                played = True
        while True:
            fits = [c for c in hand if c[0] == SPELL and c[1] <= avail]
            if not fits:
                break
            c = max(fits, key=lambda c: c[1])
            hand.remove(c)
            avail -= c[1]
            spent_total += c[1]
        out_lands.append(lands)
        out_mana.append(mana_now)
        out_spent.append(spent_total)
        out_seen.append(seen)
    return out_lands, out_mana, out_spent, out_seen


class Tally:
    """Adds up results over many games."""

    def __init__(self):
        self.n = 0
        self.land3_t3 = 0     # 3 lands on the battlefield by turn 3
        self.land4_t4 = 0
        self.mana4_t4 = 0     # 4+ mana (lands + rocks) on turn 4
        self.stuck_t4 = 0     # still on 2 or fewer lands at end of turn 4
        self.spent_t6 = 0     # mana spent on spells (not rocks), turns 1-6
        self.spent_t8 = 0     # same, turns 1-8
        self.seen_t6 = 0      # nonland cards seen by turn 6
        self.mulls = 0

    def add(self, res, mulls=0):
        lands, mana, spent, seen = res
        self.n += 1
        self.land3_t3 += lands[2] >= 3
        self.land4_t4 += lands[3] >= 4
        self.mana4_t4 += mana[3] >= 4
        self.stuck_t4 += lands[3] <= 2
        self.spent_t6 += spent[5]
        self.spent_t8 += spent[7]
        self.seen_t6 += seen[5]
        self.mulls += mulls

    def result(self):
        n = float(self.n)
        return {
            "games": self.n,
            "p_3_lands_t3": self.land3_t3 / n,
            "p_4_lands_t4": self.land4_t4 / n,
            "p_4_mana_t4": self.mana4_t4 / n,
            "p_stuck_on_2_t4": self.stuck_t4 / n,
            "mana_spent_t1_t6": self.spent_t6 / n,
            "mana_spent_t1_t8": self.spent_t8 / n,
            "spells_seen_t6": self.seen_t6 / n,
            "avg_mulligans": self.mulls / n,
        }


# ---------------------------------------------------------------- hand test

def make_hand(deck, rng, lands, rocks=None, draw=None, cheap=None, size=7):
    """Deal a hand with exactly `lands` lands.
    rocks, draw: exact counts, or None for "whatever you happen to draw".
    cheap=None: other slots are random spells of any cost.
    cheap=k:    exactly k spells cost 1-2, the rest cost 3 or more."""
    pool = list(deck)
    hand = []

    def take(pred, k):
        idx = [i for i, c in enumerate(pool) if pred(c)]
        for i in sorted(rng.sample(idx, k), reverse=True):
            hand.append(pool.pop(i))

    take(lambda c: c[0] == LAND, lands)
    if rocks is None and draw is None and cheap is None:
        take(lambda c: c[0] != LAND, size - len(hand))
        return hand, pool
    take(lambda c: c[0] == ROCK, rocks or 0)
    take(lambda c: c[0] == DRAW, draw or 0)
    rest = size - len(hand)
    if cheap is None:
        take(lambda c: c[0] == SPELL, rest)
    else:
        take(lambda c: c[0] == SPELL and c[1] <= 2, cheap)
        take(lambda c: c[0] == SPELL and c[1] >= 3, rest - cheap)
    return hand, pool


def hand_test(lands=2, rocks=None, draw=None, cheap=None, deck_lands=36,
              deck_rocks=6, deck_draw=3, rule="pilot1", games=20000,
              seed=1, already_mulled=False):
    """Keep this hand, or mulligan it? already_mulled=True means the free
    mulligan is used up, so mulliganing goes down to 6 cards."""
    rng = random.Random(seed)
    deck = build_deck(deck_lands, deck_rocks, deck_draw)
    keep, mull = Tally(), Tally()
    rule_fn = RULES[rule]
    for _ in range(games):
        hand, lib = make_hand(deck, rng, lands, rocks, draw, cheap)
        rng.shuffle(lib)
        keep.add(play(hand, lib))
        start = 2 if already_mulled else 1
        h, l, m = mulligan(deck, rng, rule_fn, mulls=start)
        mull.add(play(h, l), m)
    return {"hand": {"lands": lands, "rocks": rocks, "draw": draw,
                     "cheap": cheap},
            "deck": {"lands": deck_lands, "rocks": deck_rocks,
                     "draw": deck_draw},
            "already_mulled": already_mulled,
            "keep": keep.result(), "mulligan": mull.result()}


# ---------------------------------------------------------------- policy test

def policy_test(rule="pilot1", deck_lands=36, deck_rocks=6, deck_draw=3,
                games=20000, seed=1):
    rng = random.Random(seed)
    deck = build_deck(deck_lands, deck_rocks, deck_draw)
    t = Tally()
    rule_fn = RULES[rule]
    for _ in range(games):
        h, l, m = mulligan(deck, rng, rule_fn)
        t.add(play(h, l), m)
    r = t.result()
    r.update({"rule": rule, "deck_lands": deck_lands,
              "deck_rocks": deck_rocks, "deck_draw": deck_draw})
    return r


def show(label, r):
    print(f"{label:<10} 3 lands T3 {r['p_3_lands_t3']:6.1%}   "
          f"4 mana T4 {r['p_4_mana_t4']:6.1%}   "
          f"stuck on 2 T4 {r['p_stuck_on_2_t4']:6.1%}   "
          f"spent T1-6 {r['mana_spent_t1_t6']:5.1f}   "
          f"T1-8 {r['mana_spent_t1_t8']:5.1f}   "
          f"spells seen T6 {r['spells_seen_t6']:4.1f}")


if __name__ == "__main__":
    ap = argparse.ArgumentParser(description=__doc__,
                                 formatter_class=argparse.RawDescriptionHelpFormatter)
    sub = ap.add_subparsers(dest="mode", required=True)
    h = sub.add_parser("hand", help="keep or mulligan one hand")
    h.add_argument("--lands", type=int, default=2)
    h.add_argument("--rocks", type=int, default=None,
                   help="rocks in the hand (default: random)")
    h.add_argument("--draw", type=int, default=None,
                   help="draw spells in the hand (default: random)")
    h.add_argument("--cheap", type=int, default=None,
                   help="spells costing 1-2 in the hand (rest cost 3+)")
    h.add_argument("--already-mulled", action="store_true",
                   help="free mulligan used: mulligan goes to 6")
    p = sub.add_parser("policy", help="whole games under one keep rule")
    p.add_argument("--rule", choices=sorted(RULES), default="pilot1")
    for s in (h, p):
        s.add_argument("--deck-lands", type=int, default=36)
        s.add_argument("--deck-rocks", type=int, default=6)
        s.add_argument("--deck-draw", type=int, default=3)
        s.add_argument("--games", type=int, default=20000)
        s.add_argument("--seed", type=int, default=1)
        s.add_argument("--json", action="store_true")
    a = ap.parse_args()
    if a.mode == "hand":
        if not (a.rocks is None and a.draw is None and a.cheap is None):
            a.rocks, a.draw = a.rocks or 0, a.draw or 0
        r = hand_test(a.lands, a.rocks, a.draw, a.cheap, a.deck_lands,
                      a.deck_rocks, a.deck_draw, games=a.games, seed=a.seed,
                      already_mulled=a.already_mulled)
        if a.json:
            print(json.dumps(r, indent=2))
        else:
            rnd = lambda v: "random" if v is None else v
            print(f"Hand: {a.lands} lands, rocks {rnd(a.rocks)}, "
                  f"draw {rnd(a.draw)}, cheap spells {rnd(a.cheap)}")
            print(f"Deck: {a.deck_lands} lands, {a.deck_rocks} rocks, "
                  f"{a.deck_draw} draw. {a.games:,} games each way."
                  + (" Free mulligan used." if a.already_mulled else ""))
            k, m = r["keep"], r["mulligan"]
            print(f"\n{'':18}{'Keep':>8}{'Mulligan':>10}")
            for label, key, pct in [("3 lands by T3", "p_3_lands_t3", 1),
                                    ("4 mana on T4", "p_4_mana_t4", 1),
                                    ("Stuck on 2, T4", "p_stuck_on_2_t4", 1),
                                    ("Mana spent T1-6", "mana_spent_t1_t6", 0),
                                    ("Mana spent T1-8", "mana_spent_t1_t8", 0),
                                    ("Spells seen T6", "spells_seen_t6", 0)]:
                f = (lambda v: f"{v:.1%}") if pct else (lambda v: f"{v:.1f}")
                print(f"{label:18}{f(k[key]):>8}{f(m[key]):>10}")
            d = k["mana_spent_t1_t6"] - m["mana_spent_t1_t6"]
            verdict = ("KEEP" if d > 0.15 else "MULLIGAN" if d < -0.15
                       else "COIN FLIP")
            print(f"\nVerdict: {verdict} (mana spent T1-6, "
                  f"{'+' if d >= 0 else ''}{d:.1f} for keeping)")
    else:
        r = policy_test(a.rule, a.deck_lands, a.deck_rocks, a.deck_draw,
                        a.games, a.seed)
        print(json.dumps(r, indent=2) if a.json else "", end="")
        if not a.json:
            show(a.rule, r)
            print(f"Average mulligans per game: {r['avg_mulligans']:.2f}")
