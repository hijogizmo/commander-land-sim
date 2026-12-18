#!/usr/bin/env node
/*
 * Checks that the web page's sim (sim.js) plays the same games as the
 * Python sim (curve/curve.py): same deck, same seed, same numbers.
 *
 *     node web/check_against_python.js          # from the repo's top folder
 *
 * Needs Node and Python 3. Exits with an error if any number differs.
 */
"use strict";
const { execFileSync } = require("child_process");
const path = require("path");
const sim = require("./sim.js");

const CURVE = path.join(__dirname, "..", "curve", "curve.py");

const decks = [
  { lands: 36, ramp: 8, draw: 10, commander: 4, avg: null },
  { lands: 36, ramp: 8, draw: 10, commander: 4, avg: 3.0 },
  { lands: 37, ramp: 10, draw: 10, commander: 5, avg: 3.6 },
  { lands: 33, ramp: 14, draw: 12, commander: 3, avg: 2.4 },
  { lands: 40, ramp: 4, draw: 4, commander: 7, avg: 4.2 },
  { lands: 30, ramp: 0, draw: 0, commander: 2, avg: null },
  { lands: 38, ramp: 24, draw: 24, commander: 6, avg: 2.9 },
  { lands: 35, ramp: 9, draw: 7, commander: 5, avg: 3.85 },
];
const GAMES = 3000;

let bad = 0;
for (const d of decks) {
  const args = [CURVE, "deck", "--json", "--games", String(GAMES), "--seed", "1",
    "--lands", String(d.lands), "--ramp", String(d.ramp), "--draw", String(d.draw),
    "--commander", String(d.commander)];
  if (d.avg != null) args.push("--avg", String(d.avg));
  const py = JSON.parse(execFileSync("python3", args, { encoding: "utf8" }));
  const js = sim.deckTest(Object.assign({ games: GAMES, seed: 1 }, d));
  let diffs = [];
  for (const k of Object.keys(py)) {
    const a = py[k], b = js[k];
    const same = typeof a === "number" ? Math.abs(a - b) < 1e-9 : a === b;
    if (!same) diffs.push(`${k}: python ${a}, js ${b}`);
  }
  const label = JSON.stringify(d);
  if (diffs.length) {
    bad++;
    console.log(`DIFFERENT ${label}\n  ` + diffs.slice(0, 10).join("\n  "));
  } else {
    console.log(`same      ${label}  (${Object.keys(py).length} numbers, commander turn ${js.cmdr_turn.toFixed(3)})`);
  }
}
// Test a hand: five-lands/fivelands.py's hand_test, kept and mulliganed.
const FIVE = path.join(__dirname, "..", "five-lands", "fivelands.py");
const hands = [
  { handLands: 5, cards: [] },
  { handLands: 2, cards: ["2", "3"] },
  { handLands: 1, cards: ["sol", "2", "3"], alreadyMulled: true },
  { handLands: 3, cards: ["4", "5", "6", "7"], lands: 38, avg: 3.4, commander: 5 },
  { handLands: 2, cards: ["rock", "growth", "cultivate", "draw2", "engine"], ramp: 12 },
  { handLands: 4, cards: ["cantrip", "draw3", "value"], draw: 0, ramp: 0 },
  { handLands: 0, cards: ["dork", "sol", "1", "2", "8", "9", "draw2"] },
  { handLands: 7, cards: [], lands: 33, commander: 2 },
];
const HAND_GAMES = 1500;
for (const h of hands) {
  const d = Object.assign({ lands: 36, ramp: 8, draw: 10, commander: 4, avg: null,
    alreadyMulled: false, games: HAND_GAMES, seed: 1 }, h);
  const args = [FIVE, "hand", "--json", "--games", String(d.games), "--seed", "1",
    "--lands", String(d.handLands), "--deck-lands", String(d.lands), "--ramp", String(d.ramp),
    "--draw", String(d.draw), "--commander", String(d.commander)];
  if (d.cards.length) args.push("--cards", ...d.cards);
  if (d.avg != null) args.push("--avg", String(d.avg));
  if (d.alreadyMulled) args.push("--already-mulled");
  const py = JSON.parse(execFileSync("python3", args, { encoding: "utf8" }));
  const js = sim.handTest(d);
  const diffs = [];
  for (const side of ["keep", "mulligan"]) {
    for (const k of Object.keys(py[side])) {
      if (Math.abs(py[side][k] - js[side][k]) > 1e-9) diffs.push(`${side}.${k}: python ${py[side][k]}, js ${js[side][k]}`);
    }
  }
  if (Math.abs(py.deck_avg - js.deck_avg) > 1e-9) diffs.push(`deck_avg ${py.deck_avg} vs ${js.deck_avg}`);
  const label = `hand ${d.handLands} lands + ${d.cards.join(" ") || "random"}` + (d.alreadyMulled ? " (mulled)" : "");
  if (diffs.length) {
    bad++;
    console.log(`DIFFERENT ${label}\n  ` + diffs.slice(0, 10).join("\n  "));
  } else {
    console.log(`same      ${label}  (${2 * Object.keys(py.keep).length} numbers, keep ${js.keep.spent_t1_t8.toFixed(2)} vs mull ${js.mulligan.spent_t1_t8.toFixed(2)})`);
  }
}

const total = decks.length + hands.length;
if (bad) {
  console.log(`\n${bad} of ${total} tests differ.`);
  process.exit(1);
}
console.log(`\nAll ${decks.length} decks and ${hands.length} hands match the Python sims exactly.`);
