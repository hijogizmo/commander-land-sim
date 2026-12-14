# Ramp video check: random land search

The published sim had Rampant Growth and Cultivate take the next land down in
the library. A real search takes any land, then you shuffle. Taking the next
land meant the sim also skipped that land as a future draw, so ramp decks drew
a spell in its place more often than they really would. That flattered ramp
decks in the late turns.

This folder can now rerun everything with a random land search
(`--random-search`). It is off by default; with it off, every file in `data/`
comes out byte-identical to what the video used. Same shuffles in both runs,
40,000 games per deck, so the gaps below come from the search alone.

    python3 run_experiments.py --random-search --out data_random_search
    python3 compare_random_search.py

## Verdict

- **"Ramp makes you faster, not bigger" holds, and gets stronger.** Commander
  turns barely move (0.01-0.06 of a turn for a 4-drop). Late-game numbers get
  worse for ramp: 10 ramp ends turn 10 about 1.5 mana behind the no-ramp deck
  (video: 0.6), 20 ramp about 6 behind (video: 4).
- **"Run about twice your commander's mana value in ramp" needs a fix for 6-
  and 7-drops.** For 2- to 5-mana commanders, twice the mana value still lands
  in the best range. For 6- and 7-mana commanders the best range moves down to
  6-10 and 8-12, and 12 or 14 ramp now falls just outside it (0.25 and 0.3 mana
  short by turn 8). The video says all of them land inside. A better line:
  twice the mana value, topping out around ten.
- Smaller shifts in the same direction: for a 4-drop the flat top runs 3-8
  ramp (video: 3-10), and more than 12 ramp now does worse than no ramp by turn
  8 (video: more than 16). Ten Rampant Growths bring a 4-drop down on turn 3.5
  (video: 3.6), level with rocks, though rocks still spend more mana by turn 6.
- Unchanged at the precision shown: opening hand (17% / 90% / Sol Ring turn 2),
  Sol Ring alone +1.0 vs the next nine +0.6, Cultivate at turn 4.2, 10 ramp
  1.5 ahead on turn 6, cutting lands for rocks (about 1 mana less by turn 8,
  stuck on 2 lands 1.7% to 5.9%).

## Every number

| Number in the video | Published | Random land search |
|---|---|---|
| Opening hand, no ramp: commander by T3 | 17% | 17% |
| Opening hand, no ramp: mana on spells T1-6 | 17.8 | 17.9 * |
| Opening hand, 2-mana rock: commander by T3 | 90% | 90% |
| Opening hand, 2-mana rock: mana on spells T1-6 | 18.9 | 18.9 |
| Opening hand, Sol Ring: commander by T3 | 100% | 100% |
| Opening hand, Sol Ring: mana on spells T1-6 | 24.1 | 23.7 * |
| Opening hand, Sol Ring: average commander turn | 2.00 | 2.00 |
| 0 ramp: commander turn | 4.41 | 4.41 |
| 10 ramp: commander turn | 3.51 | 3.50 * |
| 24 ramp: commander turn | 3.14 | 3.13 * |
| 10 ramp: commander by T3 | 51% | 52% * |
| 10 ramp vs none: mana on spells, by T2 | -0.36 | -0.36 |
| 10 ramp vs none: mana on spells, by T3 | -0.02 | -0.01 * |
| 10 ramp vs none: mana on spells, by T6 | +1.53 | +1.57 * |
| 10 ramp vs none: mana on spells, by T8 | +0.91 | +0.66 * |
| 10 ramp vs none: mana on spells, by T10 | -0.62 | -1.47 * |
| 10 ramp: mana unused T1-8 | 8.1 | 9.1 * |
| 20 ramp vs none: mana on spells, by T2 | -0.85 | -0.85 |
| 20 ramp vs none: mana on spells, by T3 | -0.19 | -0.18 * |
| 20 ramp vs none: mana on spells, by T6 | +1.14 | +1.01 * |
| 20 ramp vs none: mana on spells, by T8 | -1.01 | -1.95 * |
| 20 ramp vs none: mana on spells, by T10 | -4.24 | -6.13 * |
| 20 ramp: mana unused T1-8 | 12.4 | 14.6 * |
| Sol Ring alone vs no ramp, T1-6 | +0.95 | +0.95 |
| Next nine ramp on top of Sol Ring, T1-6 | +0.58 | +0.62 * |
| 4-mana commander: best ramp count (T1-8, within 0.2) | 3-10 | 3-8 * |
| 4-mana: ramp counts that do worse than 0 ramp by T8 | 17, 18, 19, 20, 21, 22, 23, 24 | 13, 14, 15, 16, 17, 18, 19, 20, 21, 22, 23, 24 * |
| 2-mana commander: best ramp count | 2-8 | 2-6 * |
| 3-mana commander: best ramp count | 2-8 | 2-6 * |
| 4-mana commander: best ramp count | 4-10 | 4-8 * |
| 5-mana commander: best ramp count | 4-10 | 4-10 |
| 6-mana commander: best ramp count | 8-12 | 6-10 * |
| 7-mana commander: best ramp count | 10-18 | 8-12 * |
| 3-mana commander, 0 ramp: commander turn | 3.10 | 3.10 |
| 3-mana commander, 20 ramp: commander turn | 2.79 | 2.79 |
| 7-mana commander, 0 ramp: commander turn | 9.02 | 9.02 |
| 7-mana commander, 12 ramp: commander turn | 6.89 | 6.64 * |
| Ten slots: no ramp, commander turn | 4.41 | 4.41 |
| Ten slots: no ramp, mana on spells T1-6 | 17.12 | 17.12 |
| Ten slots: 4 more lands, commander turn | 4.23 | 4.23 |
| Ten slots: 4 more lands, mana on spells T1-6 | 17.44 | 17.44 |
| Ten slots: 10 cultivate, commander turn | 4.22 | 4.22 |
| Ten slots: 10 cultivate, mana on spells T1-6 | 16.66 | 16.82 * |
| Ten slots: 10 rampant growth, commander turn | 3.58 | 3.52 * |
| Ten slots: 10 rampant growth, mana on spells T1-6 | 17.43 | 17.90 * |
| Ten slots: 10 rocks, commander turn | 3.52 | 3.52 |
| Ten slots: 10 rocks, mana on spells T1-6 | 18.30 | 18.30 |
| Ten slots: 10 dorks, commander turn | 3.47 | 3.47 |
| Ten slots: 10 dorks, mana on spells T1-6 | 19.48 | 19.48 |
| Ten slots: 10 cultivate, mana on spells T1-10 | 35.34 | 33.88 * |
| Ten slots: 10 rampant growth, stuck on 2 lands T4 | 0% | 0% |
| Cut lands for rock, 37 lands: commander turn | 3.55 | 3.54 * |
| Cut lands for rock, 37 lands: mana on spells T1-8 | 28.07 | 27.93 * |
| Cut lands for rock, 37 lands: stuck on 2 lands T4 | 1.7% | 1.7% |
| Cut lands for rock, 30 lands: commander turn | 3.41 | 3.40 * |
| Cut lands for rock, 30 lands: mana on spells T1-8 | 27.02 | 26.93 * |
| Cut lands for rock, 30 lands: stuck on 2 lands T4 | 5.9% | 5.9% |
| Cut lands for spell, 37 lands: commander turn | 3.55 | 3.54 * |
| Cut lands for spell, 37 lands: mana on spells T1-8 | 28.07 | 27.93 * |
| Cut lands for spell, 37 lands: stuck on 2 lands T4 | 1.7% | 1.7% |
| Cut lands for spell, 30 lands: commander turn | 3.83 | 3.80 * |
| Cut lands for spell, 30 lands: mana on spells T1-8 | 27.15 | 27.27 * |
| Cut lands for spell, 30 lands: stuck on 2 lands T4 | 5.1% | 5.1% |

`*` = differs at the precision shown.

Largest change in any deck, per measure (corrected minus published):

- 1_ramp_sweep.csv cmdr_turn: -0.018 (sweep, 36 lands, 7 ramp, MV 4)
- 1_ramp_sweep.csv spent_t1_t6: -0.258 (sweep, 36 lands, 24 ramp, MV 4)
- 1_ramp_sweep.csv spent_t1_t8: -1.234 (sweep, 36 lands, 24 ramp, MV 4)
- 1_ramp_sweep.csv spent_t1_t10: -2.190 (sweep, 36 lands, 24 ramp, MV 4)
- 2_by_commander_cost.csv cmdr_turn: -0.253 (cmdr, 36 lands, 12 ramp, MV 7)
- 2_by_commander_cost.csv spent_t1_t6: -0.424 (cmdr, 36 lands, 24 ramp, MV 2)
- 2_by_commander_cost.csv spent_t1_t8: -1.463 (cmdr, 36 lands, 24 ramp, MV 2)
- 2_by_commander_cost.csv spent_t1_t10: -2.373 (cmdr, 36 lands, 24 ramp, MV 2)
- 3_ramp_kinds.csv cmdr_turn: -0.064 (10 rampant growth, 36 lands, 10 ramp, MV 4)
- 3_ramp_kinds.csv spent_t1_t6: +0.469 (10 rampant growth, 36 lands, 10 ramp, MV 4)
- 3_ramp_kinds.csv spent_t1_t8: -0.251 (typical mix, 36 lands, 10 ramp, MV 4)
- 3_ramp_kinds.csv spent_t1_t10: -1.465 (10 cultivate, 36 lands, 10 ramp, MV 4)
- 4_lands_vs_ramp.csv cmdr_turn: -0.031 (grid, 30 lands, 8 ramp, MV 4)
- 4_lands_vs_ramp.csv spent_t1_t6: -0.284 (grid, 40 lands, 20 ramp, MV 4)
- 4_lands_vs_ramp.csv spent_t1_t8: -1.202 (grid, 40 lands, 20 ramp, MV 4)
- 4_lands_vs_ramp.csv spent_t1_t10: -2.060 (grid, 40 lands, 20 ramp, MV 4)
- 5_cut_lands_for.csv cmdr_turn: -0.054 (growth, 30 lands, 15 ramp, MV 4)
- 5_cut_lands_for.csv spent_t1_t6: +0.355 (growth, 30 lands, 15 ramp, MV 4)
- 5_cut_lands_for.csv spent_t1_t8: -0.149 (growth, 35 lands, 10 ramp, MV 4)
- 5_cut_lands_for.csv spent_t1_t10: -0.860 (growth, 31 lands, 14 ramp, MV 4)
- 6_opening_hand.csv cmdr_turn: -0.012 (no sol ring in hand, 36 lands, 10 ramp, MV 4)
- 6_opening_hand.csv spent_t1_t6: -0.387 (sol ring in hand, 36 lands, 10 ramp, MV 4)
- 6_opening_hand.csv spent_t1_t8: -0.933 (sol ring in hand, 36 lands, 10 ramp, MV 4)
- 6_opening_hand.csv spent_t1_t10: -1.347 (sol ring in hand, 36 lands, 10 ramp, MV 4)
