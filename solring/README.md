# One land and a Sol Ring: keep or mulligan?

Code, data and charts for our Sol Ring video. Run everything from this folder.

`solring.py` deals you a specific opening seven, then plays it out tens of thousands of times twice:
once kept, once after taking the mulligan. It uses the deck and play rules from the mana curve video
(`../curve/curve.py`) and the keep-vs-mulligan test from the slow hand video (`../slow-hand/slowhand.py`),
so keep the three folders side by side.

```
python3 solring.py hand                         # 1 land + Sol Ring + 5 random cards
python3 solring.py hand --colors                # ... with the color rule (see below)
python3 solring.py hand --cards sol rock        # 1 land + Sol Ring + a 2-mana rock
python3 solring.py hand --cards rock            # 1 land + a 2-mana rock, no Sol Ring
python3 solring.py hand --lands 2               # 2 lands + Sol Ring
python3 solring.py hand --no-sol                # 1 land, nothing named
python3 solring.py hand --already-mulled        # your free mulligan is used up
```

- `--lands`          lands in the hand (default 1)
- `--cards`          nonland cards you name (default `sol`): mana values, or `sol`, `rock`, `dork`, `growth`,
                     `cultivate`, `cantrip`, `draw2`, `draw3`, `engine`, `value`. The rest are random
- `--colors`         turn on the color rule
- `--pips`           colored mana your commander needs with `--colors` (default 2)
- `--already-mulled` mulliganing goes to six cards
- `--deck-lands`, `--ramp`, `--draw`, `--avg`  your deck (default 36 lands, 8 ramp, 10 draw, typical curve)
- `--commander`      your commander's mana value (default 4)

You get keep vs mulligan side by side: when your commander comes down, how often it's out by turn 3,
how often the second land shows up by turns 2 and 3, how often you're still on one land on turn 4,
and mana spent on spells by turns 4, 6, 8, 10 and 12. The verdict uses mana spent by turn 8.

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 2 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### The color rule

Sol Ring makes colorless mana, so the obvious worry with a one-lander is that you can't cast your colored
spells. With `--colors` on, Sol Ring makes colorless and everything else (lands, other rocks, mana dorks)
makes colored. Your commander needs `--pips` colored mana and every other spell needs one. Sol Ring and
other rocks need none. Every experiment in `run_experiments.py` has it on, with a 2-colored-mana commander.
It's a simple rule: it doesn't track which color, so a land of the wrong color still counts.

The rule lives in `../curve/curve.py` (`play(..., colors=True)`) and is off by default, so the earlier
videos' numbers don't change.

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1. When you mulligan, the new seven follows the curve video's keep rule.
- Same play rules as `curve/`: commander as soon as you can afford it, ramp and draw engines first on
  turns 1-4, then the biggest spell that fits, again and again.
- We score mana spent on your commander and real spells. That treats a 6-drop as worth six mana, and it
  counts a spell the same whether it came down on turn 3 or turn 9.
- Goldfish: no opponents, no removal. Someone destroying your Sol Ring early hurts the one-lander far
  more than it hurts a normal hand.
