# Is your curve too high?

Code, data and charts for our mana curve video. Run everything from this folder.

`curve.py` plays 12-turn goldfish games of a 99-card Commander deck. You give it your deck's average
mana value and it builds a spell curve to match, then tells you how much mana you spent on real spells
by turns 6, 8, 10 and 12, and how often you cast no real spell in your first four turns.

```
python3 curve.py deck --avg 3.6
python3 curve.py deck --avg 3.8 --lands 38 --ramp 10
python3 curve.py deck --avg 3.4 --turns 8
```

- `--avg`        average mana value of the nonland cards in your 99 (ramp and draw included,
                 commander and lands left out). This is the number most deckbuilding sites show.
- `--lands`      lands in the 99 (default 36)
- `--ramp`       ramp cards in the ramp video's typical mix (default 8)
- `--draw`       draw cards in the card draw video's typical mix (default 10),
                 or set each kind yourself: `--cantrip`, `--draw2`, `--draw3`, `--engine`, `--value`
- `--commander`  your commander's mana value (default 4)
- `--turns`      how many turns to play (default 12)
- `--games`      number of games, default 20,000

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 5 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What this model assumes

- Same table rules and play rules as `card-draw/`: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1. Commander as soon as you can afford it, ramp and draw engines first on turns 1-4,
  then the biggest spell that fits, again and again.
- The "other spells" curve is the earlier videos' typical curve (with an 8+ slot added), tilted toward cheap
  or expensive cards until the deck's average mana value matches `--avg`.
- We score mana spent on your commander and real spells. That treats a 6-drop as worth six mana, and it
  counts a spell the same whether it came down on turn 3 or turn 9.
- Goldfish: no opponents, no removal, no colors. A fast or interactive table punishes slow starts more
  than this does, so if your games end early, lean toward a lower curve.
