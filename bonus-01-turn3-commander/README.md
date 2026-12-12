# Can you cast a 5-drop commander on turn 3?

Bonus video 1 in our "You asked, we answered" series: a viewer question from the land count video.
Code, data and charts are here. Run everything from this folder, and keep `../curve/` next to it.

`t3cmdr.py` plays goldfish games of a 99-card Commander deck and tells you how often your commander
comes down by turns 3, 4 and 5, and how much mana you spend on real spells by turns 8 and 10.

```
python3 t3cmdr.py deck                          # typical deck, 5-mana commander
python3 t3cmdr.py deck --ramp 16                # more ramp, the earlier videos' typical mix
python3 t3cmdr.py deck --dorks 10 --rocks 3     # build the ramp yourself (Sol Ring is always in)
python3 t3cmdr.py deck --dorks 10 --rocks 3 --hunt
python3 t3cmdr.py lands --deck-lands 37         # chance of hitting each land drop on time
```

- `--lands`, `--draw`     lands and draw cards in the 99 (default 36 and 10)
- `--ramp`                ramp in the typical mix (default 8: Sol Ring, 3 rocks, 2 Rampant Growth, 1 Cultivate, 1 dork)
- `--dorks`, `--rocks`, `--growth`, `--cult`   set the ramp yourself: 1-mana dorks, 2-mana rocks,
                          Rampant Growth, Cultivate. Sol Ring is added unless you pass `--no-sol`
- `--hunt`                spend the free mulligan on any first seven with no turn 3 start
- `--commander`, `--pips` commander's mana value (default 5) and colored mana it needs (default 2)

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about a minute on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What we found (36 lands, 10 draw, 5-mana commander, 40,000 games each)

- Typical deck (8 ramp): commander out by turn 3 in 12% of games, turn 4 in 52%, turn 5 in 87%.
- More of the usual ramp barely moves turn 3: 24 ramp gets you 25%. It moves turn 4 a lot (91%).
- Five mana on turn 3 means three land drops plus two extra mana by turn 3. A 2-mana rock on turn 2 gives
  you one. You need 1-mana ramp on turn 1: Sol Ring, or a mana dork followed by another ramp card.
- Same 14 ramp, rocks swapped for 1-mana dorks: 9% with no dorks, 37% with 13.
- Hunting (free mulligan on any seven with no turn 3 start): 10 dorks goes from 35% to 45%.
  20 dorks goes from 65% to 78%.
- The cost: mana on real spells by turn 10 falls from 36.4 (typical) to 33.1 (10 dorks, hunting)
  and 26.6 (20 dorks, hunting).
- Land drops: at 36 lands, the fifth land by turn 5 comes 78% of the time. Count ramp and five mana on
  turn 5 comes 86%. 80% takes 37 lands with lands alone, or 33 lands plus 8 ramp.

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1.
- Same play rules as `../curve/`: commander as soon as you can afford it, ramp first on turns 1-4,
  then the biggest spell that fits. Mana dorks can't tap the turn they come down.
- The Sol Ring video's color rule is on: Sol Ring makes colorless mana, everything else makes colored,
  your commander needs two colored mana.
- Ramp is the five kinds from the ramp video. No Moxes, rituals or other fast mana: that's bonus video 2.
- Goldfish: no opponents, no removal. Dorks die to sweepers in real games.
