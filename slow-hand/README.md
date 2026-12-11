# Three lands, nothing to cast before turn 4: keep or mulligan?

Code, data and charts for our slow hand video. Run everything from this folder.

`slowhand.py` deals you a specific opening seven, then plays it out tens of thousands of times twice:
once kept, once after taking the mulligan. It uses the deck and play rules from the mana curve video
(`../curve/curve.py`), so keep the two folders side by side.

A "slow" hand is three lands and four cards that all cost 4 or more. Ramp and draw cards that cost 3 or
less count as plays, so they never show up in one.

```
python3 slowhand.py hand                       # 3 lands + 4 random cards costing 4+
python3 slowhand.py hand --cards 4 5 6 7       # 3 lands + exactly these spells
python3 slowhand.py hand --cards 4 4 draw3 6   # draw3 is a 4-mana draw-three
python3 slowhand.py hand --any                 # a normal 3-land hand, any costs
python3 slowhand.py hand --already-mulled      # your free mulligan is used up
```

- `--lands`          lands in the hand (default 3)
- `--cards`          nonland cards you name: mana values, or `draw3`, `engine`, `rock`, `sol`, `cultivate`...
                     Anything you leave out is a random card costing 4 or more
- `--any`            fill the rest with random cards of any cost
- `--already-mulled` mulliganing goes to six cards
- `--deck-lands`, `--ramp`, `--draw`, `--avg`  your deck (default 36 lands, 8 ramp, 10 draw, typical curve)
- `--commander`      your commander's mana value (default 4)

You get keep vs mulligan side by side: when your commander comes down, how often you cast nothing on
turns 2 and 3, and mana spent on spells by turns 4, 6, 8, 10 and 12. The verdict uses mana spent by turn 8.

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 2 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1. When you mulligan, the new seven follows the curve video's keep rule.
- Same play rules as `curve/`: commander as soon as you can afford it, ramp and draw engines first on
  turns 1-4, then the biggest spell that fits, again and again.
- We score mana spent on your commander and real spells. That treats a 6-drop as worth six mana, and it
  counts a spell the same whether it came down on turn 3 or turn 9.
- Goldfish: no opponents, no removal, no colors. A fast or interactive table punishes a slow start more
  than this does.
