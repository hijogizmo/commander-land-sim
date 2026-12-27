# How many lands, ramp and draw does your Commander deck need?

Code, data and charts for our deck template video. It takes the answers from the earlier videos (lands, ramp, draw,
curve, tapped lands, colors), builds one deck out of them and plays the whole thing. Run everything from this folder,
and keep `../curve/`, `../missing-color/` and `../colors/` next to it.

```
python3 template.py deck --commander 4                                 # the template for a 4-mana commander
python3 template.py deck --commander 7 --colors WUBRG                  # 7 mana, five colors
python3 template.py deck --commander 4 --lands 33 --ramp 5 --compare   # your numbers next to the template
python3 template.py deck --commander 5 --curve 4 8 5 9 1 10 7 1        # your own curve
```

- `--commander`  your commander's mana value. It picks the template.
- `--colors`     your colors, like `G`, `GU`, `GUR`, `WUBRG` (default `GUR`)
- `--lands`, `--ramp`, `--draw`  your own counts instead of the template's
- `--tower`, `--duals`, `--tapped-duals`  lands that make every color, untapped duals, tapped duals. The rest are basics.
- `--curve`      how many spells cost 1, 2, 3, 4, 5, 6, 7 and 8 or more, without ramp and draw. It's scaled to the
                 slots you have left.
- `--compare`    also plays the plain template
- `--games`      number of games, default 20,000

## The template

| Commander | Lands | Ramp | Draw | Your spells | Spells at 1, 2, 3, 4, 5, 6, 7, 8+ mana |
|---|---|---|---|---|---|
| 3 mana, fast | 36 | 6 | 6 | 51 | 7 16 3 11 9 5 0 0 |
| 4 mana, midrange | 37 | 8 | 10 | 44 | 6 9 6 0 8 8 7 0 |
| 7 mana, big | 38 | 12 | 10 | 39 | 5 7 4 5 7 8 0 3 |

| Colors | Lands that make every color | Untapped duals | Tapped duals | Basics (of 37 lands) |
|---|---|---|---|---|
| 1 | 0 | 0 | 0 | 37 |
| 2 | 1 | 10 | 0 | 26 |
| 3 | 1 | 12 | 4 | 20 |
| 4 | 6 | 12 | 4 | 15 |
| 5 | 8 | 12 | 4 | 13 |

`template.py` fills in the other commander costs with the same rules: ramp is about twice your commander's cost, topping
out at 10 to 12, and the curve is thin at your commander's cost. For a 9-mana commander like The Ur-Dragon, see
`../colors/`: about 18 ramp.

"Your spells" are everything that isn't a land, ramp or card draw: threats, removal, board wipes, protection, synergy.
The sim only sees what they cost. It can tell you how many slots you have, not how to split them.

## Rebuild the video's data and charts

```
python3 grid.py               # data/1: 200 mixes of lands, ramp and draw per deck, about 25 minutes on 4 cores
python3 run_experiments.py    # data/2 to 7, about 20 minutes
pip install matplotlib
python3 make_charts.py        # charts/*.png
```

## What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free, everyone draws on
  turn 1. Commander as soon as you can afford it, ramp and draw engines first on turns 1 to 4. Games run 12 turns.
- Colors on: three colors unless we say otherwise, and the commander needs one mana of each of its colors. Mana bases,
  pips, ramp and draw as in `../colors/`, with the 1-mana card fix (`cap_pips`) on.
- Each turn you cast the combination of spells that uses the most mana, and land searches take a random basic. The ramp
  and card draw videos were made before those two rules, so numbers here differ a little from theirs.
- Ramp and draw come in the earlier videos' typical mixes (Sol Ring first, then mostly 2-mana rocks and Rampant Growth;
  draw-twos, engines, draw-threes, creatures that draw).
- Score: how often your commander is out on its own turn, and mana spent on your commander and spells.
- The first draft is a deck we made up, not an average of real decks.
- Goldfish: no opponents, no removal, no board wipes, and no credit for what your cards do.
