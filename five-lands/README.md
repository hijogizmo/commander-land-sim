# Five lands in your opening hand: keep or mulligan?

Code, data and charts for our five lands video. Run everything from this folder.

`fivelands.py` deals you a specific opening seven, then plays it out tens of thousands of times twice:
once kept, once after taking the mulligan. It uses the deck and play rules from the mana curve video
(`../curve/curve.py`), so keep the two folders side by side.

```
python3 fivelands.py hand                        # 5 lands + 2 random cards
python3 fivelands.py hand --cards 2 3            # 5 lands + a 2-drop and a 3-drop
python3 fivelands.py hand --cards engine 4       # engine = a 3-mana draw engine (Rhystic Study)
python3 fivelands.py hand --lands 6              # 6 lands + 1 random card
python3 fivelands.py hand --already-mulled       # your free mulligan is used up
```

- `--lands`          lands in the hand (default 5)
- `--cards`          nonland cards you name: mana values, or `draw2`, `draw3`, `engine`, `rock`, `sol`,
                     `cultivate`... Anything you leave out is a random nonland card from the deck
- `--already-mulled` mulliganing goes to six cards
- `--deck-lands`, `--ramp`, `--draw`, `--avg`  your deck (default 36 lands, 8 ramp, 10 draw, typical curve)
- `--commander`      your commander's mana value (default 4)

You get keep vs mulligan side by side: when your commander comes down, mana spent on spells by turns 4, 6,
8, 10 and 12, spells cast, turns with nothing to do, and how often your hand is out of spells by turns 6 and 8.
The verdict uses mana spent by turn 8, like the slow hand video.

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 5 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1. When you mulligan, the new seven follows the curve video's keep rule.
- Same play rules as `curve/`: commander as soon as you can afford it, ramp and draw engines first on
  turns 1-4, then the biggest spell that fits, again and again.
- Land search (Rampant Growth, Cultivate) takes a random basic from your library, as it does in a real
  game. Earlier folders took the next basic; their outputs are unchanged.
- We score mana spent on your commander and real spells. That treats a 6-drop as worth six mana, and it
  counts a spell the same whether it came down on turn 3 or turn 9.
- Goldfish: no opponents, no removal, no colors. Five lands often fix your colors, which this sim
  doesn't give credit for.
