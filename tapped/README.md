# How many tapped lands is too many?

Code, data and charts for our tapped lands video. Run everything from this folder.

`tapped.py` plays whole goldfish games with your deck, where some of your lands enter the battlefield tapped
(guildgates, gain lands, tri-lands). It uses the deck and play rules from the mana curve video
(`../curve/curve.py`), so keep the two folders side by side.

```
python3 tapped.py deck --tapped 10 --compare        # 10 of 36 lands tapped, next to none tapped
python3 tapped.py deck --tapped 6 --lands 38 --ramp 12 --commander 5 --compare
python3 tapped.py deck --tapped 10 --play tapped_first
```

- `--tapped`     how many of your lands enter tapped (default 8)
- `--compare`    also play the same deck with no tapped lands, with the same shuffles
- `--play`       which land you play when you hold both kinds:
                 `smart` (default: the tapped one, unless the untapped one lets you cast more this turn),
                 `tapped_first`, `untapped_first`
- `--lands`, `--ramp`, `--draw`, `--avg`, `--commander`  your deck (default 36 lands, 8 ramp, 10 draw,
                 typical curve, 4-mana commander)

You get: when your commander comes down, how often it's out by turn 4 and 5, how often you cast nothing in
turns 1-4, and mana spent on spells by turns 4, 6, 8, 10 and 12.

## Rebuild the video's data and charts

```
python3 run_experiments.py        # data/*.csv, 40,000 games per deck, a few minutes
pip install matplotlib
python3 make_charts.py            # charts/*.png
```

## What the model assumes

- Same as the earlier videos: 99-card library, London mulligan, first mulligan free, everyone draws on turn 1.
  Tapped lands count as lands for mulligans.
- Every deck size uses the same shuffles, so the only thing that changes is which lands come in tapped.
- A tapped land gives no mana the turn you play it and works like any land after that. Lands fetched by
  Rampant Growth and Cultivate are basics.
- It doesn't give tapped lands credit for what they do well: fixing colors, life, scry, or a bounce land's
  extra mana. Shock lands (pay 2 life) count as untapped. Goldfish: no opponents.
