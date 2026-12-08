# Should you keep a two-land hand?

Code, data and charts for our two-land hand video. Run everything from this folder.

`twoland.py` is the code behind our two-land hand video. It deals you a specific opening hand,
then plays it out tens of thousands of times twice: once kept, once after taking the mulligan.

```
python3 twoland.py hand --lands 2 --rocks 1
```

- `--lands`  lands in your opening seven
- `--rocks`  2-mana rocks in the hand (Arcane Signet, Mind Stone)
- `--draw`   2-mana "draw two" spells in the hand (Night's Whisper)
- `--cheap`  other spells costing 1 or 2 in the hand (the rest cost 3 or more)
- `--already-mulled`  your free mulligan is used up, so mulliganing goes to 6 cards
- `--deck-lands`, `--deck-rocks`, `--deck-draw`  your deck (default 36 / 6 / 3)

Leave out `--rocks`, `--draw` and `--cheap` to test a random hand with that many lands.
You get keep vs mulligan side by side: land drops, mana on turn 4, how often you're stuck on two lands,
mana spent on spells in turns 1-6 and 1-8, and spells seen. The verdict uses mana spent in turns 1-6.

To compare whole keep rules over full games:

```
python3 twoland.py policy --rule keep2rockdraw --deck-lands 36
```

Rebuild the video's data and charts:

```
python3 run_experiments.py      # data/*.csv, about 4 minutes
pip install matplotlib
python3 make_charts.py          # charts/*.png
```

### What this model assumes

- Same table rules as `landsim.py`: 99-card library, London mulligan, first mulligan free, everyone draws on turn 1.
- Spells have a mana value and get cast: rocks first, then draw spells, then the biggest spell that fits.
- Goldfish: no opponents and no colors. The commander itself is not cast.
- Sol Ring, land ramp and mana creatures are not modeled yet.
