# Is card draw worth a slot in your Commander deck?

Code, data and charts for our card draw video. Run everything from this folder.

`draw.py` plays 12-turn goldfish games of a 99-card Commander deck with ramp and card draw,
and tells you how much mana you spent on real spells by turns 6, 8, 10 and 12.

```
python3 draw.py deck --lands 36 --ramp 8 --draw 10
```

- `--lands`      lands in the 99
- `--ramp`       ramp cards in the ramp video's typical mix (default 8)
- `--draw`       draw cards in a typical mix (10 = 3 draw-twos, 2 engines, 2 value creatures, 2 draw-threes, 1 cantrip)
- or set each kind yourself instead of `--draw`:
  `--cantrip` (1 mana, draw one, like Opt), `--draw2` (2 mana, draw two, like Night's Whisper),
  `--draw3` (4 mana, draw three, like Harmonize), `--engine` (3 mana, an extra card every turn, like Phyrexian Arena),
  `--value` (2-mana creature that draws a card, like Wall of Omens)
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

- Same table rules as the other folders: 99-card library, London mulligan, first mulligan free, everyone draws on turn 1.
- Keep rule: first seven with 3-5 lands, or 2 lands plus ramp or a draw card that costs 2 or less.
- Each turn: draw (plus one per engine), play a land, then spend mana. Commander as soon as you can afford it.
  Turns 1-4: ramp and draw engines first. Draw spells go first when you still need a land this turn
  or have nothing to cast; otherwise spells first and draw with what's left. Spells: the biggest that fits.
- Engines draw from the turn after you cast them. Value creatures count as a 2-mana spell and draw a card.
- Hand size seven: discard extra lands first, then the most expensive spell.
- We score mana spent on your commander and real spells. Mana spent on ramp and draw cards doesn't count:
  they're only worth what they turn into.
- Goldfish: no opponents, no removal, no colors. Engines are modeled as one extra card a turn, like Phyrexian Arena.
  Rhystic Study often draws more, so treat the engine numbers as a floor.
  Card selection (scry, tutors) isn't modeled, so cantrips look worse here than they play.
