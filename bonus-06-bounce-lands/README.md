# Are bounce lands worth two lands?

Bonus video 6 in our "You asked, we answered" series. A bounce land (Simic Growth Chamber, Azorius Chancery, Golgari
Rot Farm) enters tapped, returns a land you control to your hand, and taps for two mana. Is it worth two lands, or
some other value? Code, data and charts are here. Run everything from this folder, and keep `../curve/` next to it.

```
python3 bouncelands.py deck --lands 36 --bounces 4 --compare   # against one basic, and two basics, for each
python3 bouncelands.py deck --lands 33 --bounces 4             # cut three lands for them
python3 bouncelands.py hand --basics 1 --bounces 1             # keep or mulligan
```

- `--lands`        all lands, bounce lands included (default 36)
- `--bounces`      how many of them are bounce lands
- `--policy`       when to play one if you hold another land: `smart` (default, when it costs no mana), `asap`, `last`
- `--land-killed`  an opponent destroys your best land at the end of this turn
- `--ramp`, `--draw`, `--commander`   ramp and draw in the earlier videos' typical mix, commander's mana value

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 5 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What we found (8 ramp, 10 draw, 4-mana commander, 40,000 games each)

- A bounce land is worth about 1.7 lands. We put 4 in a 36-land deck and looked for the all-basics deck that misses as
  many land drops. Per bounce land that comes to 1.6 lands over the first 4 turns, 1.7 over 6, and 1.8 over 8 or 10.
- It isn't faster. Commander on turn 4: 94% with 36 basics, 93% with 4 bounce lands, 91% with 10. Plain tapped lands
  cost more: 92% with 4, 88% with 10.
- Big commanders like them. Out on its own turn, 36 basics against 32 basics and 4 bounce lands: 3 mana 98% and 96%,
  5 mana 88% and 89%, 6 mana 81% and 84%, 7 mana 73% and 78%.
- One basic and one bounce land play like three lands for land drops (0.46 missed in turns 1-6, three basics 0.47, two
  basics 1.00). The commander is out by turn 4 in 88% of games, against 93% with three basics, 77% with two, and 91%
  after a free mulligan. The hand still spends more mana by turn 8 than a mulligan (27.9 to 26.6). Without ramp or
  cheap draw in it the hand is a close call (83% by turn 4, 26.8 mana).
- Play it on a turn it costs you no mana. With 8 of them, commander by turn 4: 91%. Always playing it first: 83%.
  Only when you have no other land: 90%.
- 4 bounce lands let you cut 3 lands. 33 lands with 4 of them miss as many drops as 36 basics (0.60), and spend 0.9
  more mana on spells by turn 10. The commander is out on turn 4 less often (90% to 94%). 30 lands with 8 also hits
  its drops, but the commander falls to 86%.
- The risk: if an opponent destroys your best land on turn 5, 36 basics lose 2.0 mana of spells by turn 8, and the deck
  with 4 bounce lands loses 2.7.

### Added to the shared sim

`../curve/curve.py` gets bounce lands: `build_deck(..., bounces=N)` and two options in `play()`: `bounce_policy` and
`land_killed`. A deck without bounce lands plays exactly as before, so every earlier folder's numbers still match
their videos.

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free, everyone draws on
  turn 1. Land searches take a random basic. Games run 12 turns.
- You need another land out before you play a bounce land. You tap your lands for mana first, so the turn it comes down
  costs the same as a tapped land. It returns a basic.
- For mulligans a bounce land is one land, and only counts next to another land. Seven cards with one basic and one
  bounce land are kept with ramp or a cheap draw card, like any two-land hand (`--keep-pair` always keeps them. It
  makes almost no difference to the deck's numbers).
- "Mana on spells" includes your commander, as in most of the earlier videos.
- Goldfish: no opponents (except `--land-killed`), and no colors, so a bounce land gets no credit for making two of
  them.
