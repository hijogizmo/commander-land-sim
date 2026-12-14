# Do fetchlands thin your deck?

Bonus video 4 in our "You asked, we answered" series. Two viewers asked versions of the same thing, one on the
land count video and one on the ramp video: when a fetchland or Cultivate pulls a land out of your library,
how much more likely are you to draw spells? Code, data and charts are here. Run everything from this folder,
and keep `../curve/` next to it.

`thin.py` plays goldfish games of a 99-card Commander deck where some of your lands are fetchlands, and
compares it with the same deck and the same shuffles using basics.

```
python3 thin.py deck --fetches 10 --compare        # 10 fetches next to 10 basics
python3 thin.py deck --cult 6 --compare-thin       # 6 Cultivates, with and without the thinning
python3 thin.py odds --lands 36 --turn 6 --thinned 3
```

- `--fetches`   how many of your lands are fetchlands (cracked right away for a basic, untapped)
- `--lands`, `--draw`, `--commander`   lands, draw cards and commander's mana value (default 36, 10, 4)
- `--ramp`      ramp in the typical mix (default 8)
- `--rocks`, `--dorks`, `--growth`, `--cult`   set the ramp yourself (Sol Ring is added)
- `--no-ramp-thin`   what-if: Rampant Growth and Cultivate make their lands instead of taking them from your library
- `odds`        exact chance a given turn's draw is a land, with some basics already pulled out

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 2 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What we found (36 lands, 8 ramp, 10 draw, 4-mana commander, 40,000 games each)

- One fetch makes your next draw less than one percentage point less likely to be a land
  (turn 6: 36.4% to 35.6%).
- With 10 fetches among your 36 lands you crack about 2.6 of them in 12 turns. That adds 0.25 spells drawn by
  turn 12, about one extra spell every four games, and 0.09 by turn 6.
- It feels bigger because it feels like the fetch took the land you were about to draw. It didn't: you shuffle.
  If it did, 10 fetches would add 1.5 spells by turn 12.
- Land math: 10 fetches thin a bit more than cutting one basic (+0.25 vs +0.15 spells by turn 12) and cost less
  early (+0.05 vs +0.11 missed land drops in turns 1-8). Keep counting fetches as lands.
- Cultivate: 8 Cultivates take your commander from 87% to 92% on turn 4. The thinning adds nothing to that, and
  +0.23 spells by turn 12.
- The most thinning a deck can do here (12 fetches, 8 Cultivates, 4 Rampant Growths, about 8 lands pulled out a
  game) adds 0.64 spells by turn 12. Less than one card.

### A fix to the shared sim

`../curve/curve.py` gets fetchlands (`build_deck(..., fetches=N)`) and two options in `play()`:
`ramp_thins=False` (the what-if above) and `search_rng`. When you search your library you shuffle it, so the basic
you take is a random one. Our earlier videos' sims took the next basic in the library instead, which slightly
overstated land ramp late in the game (about half a mana by turn 10 for the typical deck). Nothing early changes
and none of those videos' advice changes. Earlier folders keep the old behaviour so their numbers still match their
videos. This folder uses the random search everywhere.

### What this model assumes

- Same table rules as every earlier video: 99-card library, London mulligan, first mulligan free,
  everyone draws on turn 1.
- Same play rules as `../curve/`. A fetch is played before a basic and cracked right away for a basic that comes in
  untapped. No life cost, no landfall, no graveyard value, no colors.
- Goldfish: no opponents, no removal.
