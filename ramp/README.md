# How much ramp does a Commander deck need?

Code, data and charts for our ramp video. Run everything from this folder.

`ramp.py` plays whole goldfish games of a 99-card Commander deck with ramp in it,
casts your commander from the command zone, and tells you when it came down and how much you got done.

```
python3 ramp.py deck --lands 36 --ramp 10 --commander 4
```

- `--lands`      lands in the 99
- `--ramp`       ramp cards in a typical mix (10 = Sol Ring, 4 rocks, 2 Rampant Growths, 2 Cultivates, 1 mana creature)
- or set each kind yourself instead of `--ramp`:
  `--sol` (0 or 1), `--rocks` (2-mana rocks like Arcane Signet), `--dorks` (1-mana creatures like Llanowar Elves),
  `--growth` (Rampant Growth effects), `--cultivate` (Cultivate and Kodama's Reach)
- `--draw`       2-mana "draw two" spells (default 3)
- `--commander`  your commander's mana value (default 4)
- `--games`      number of games, default 20,000

You get the average turn your commander comes down, the chance it's out by turn 3 and 4,
how often you're stuck on two lands, mana spent on things that aren't ramp for turns 1-6, 1-8 and 1-10,
and how much mana went unused.

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 3 minutes on 4 cores
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What this model assumes

- Same table rules as the other folders: 99-card library, London mulligan, first mulligan free, everyone draws on turn 1.
- Keep rule from the two-land video: first seven with 3-5 lands, or 2 lands plus a ramp card or draw spell.
  Second seven with 2-5 lands.
- Each turn: draw, play a land, then spend mana. Turns 1-4: commander if you can afford it, then ramp, then spells.
  From turn 5: spells first, ramp with what's left. Spells: the biggest that fits, again and again.
- Rampant Growth and Cultivate take a land out of your library. Their lands enter tapped (Cultivate's second land goes to hand).
  Mana creatures tap from the turn after you cast them.
- Goldfish: no opponents, no removal, no board wipes, no colors. The commander is cast once.

### Correction (December 2026)

The video's sim had Rampant Growth and Cultivate take the next land in the library instead of a random one.
`python3 run_experiments.py --random-search --out data_random_search` reruns everything the right way,
and [random_search_check.md](random_search_check.md) compares every number in the video.
Short version: the headline holds and gets stronger, but for 6- and 7-mana commanders the best ramp count tops out around ten, a bit under twice the mana value.
