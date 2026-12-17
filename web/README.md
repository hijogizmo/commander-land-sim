# Commander deck simulator (web page)

A web page that runs the sim from the videos in your browser, for anyone who'd rather not
install Python. Type in your lands, ramp, card draw, average mana value and commander's cost,
press Simulate, and you get a table and charts. You can also compare two decks side by side
and copy a link that opens the page with your decks filled in.

It's plain files with no build step, no libraries and no server code:

| File | What it does |
|---|---|
| `index.html` | the page |
| `style.css` | the dark look from the videos |
| `app.js` | reads the form, draws the table and charts, share links |
| `sim.js` | the sim: a line-by-line port of [`curve/curve.py`](../curve/curve.py) |
| `worker.js` | runs `sim.js` in the background so the page doesn't freeze |
| `check_against_python.js` | checks the port against the Python code |

## Same games as the Python code

`sim.js` uses the same random number generator as Python (Mersenne Twister, seeded and
shuffled the way Python's `random` module does it). With the same deck, game count and seed
it plays the exact same games as `curve.py` and gives the exact same numbers, down to the
last decimal. To check:

```
node web/check_against_python.js
```

It runs eight different decks through both and compares every number (113 per deck).

## Putting it on a website

Upload the files in this folder (`index.html`, `style.css`, `app.js`, `sim.js`, `worker.js`)
to any folder on any web host. Nothing runs on the server, so any host that serves plain
files works. You can also open `index.html` straight from your computer.

## What's not in it yet

Colors, tapped lands and fetchlands. They're in the Python code (`missing-color/`, `tapped/`,
`bonus-04-deck-thinning/`) and can be added the same way.
