/*
 * Commander deck simulator, in the browser.
 *
 * A line-by-line JavaScript port of curve/curve.py (the mana curve episode's
 * sim, which builds on the land, ramp and card draw episodes). It even uses
 * the same random number generator as Python, so with the same deck, game
 * count and seed it plays the exact same games and gives the exact same
 * numbers as:
 *
 *     python3 curve.py deck --avg 3.4 --lands 37 --ramp 10 --draw 10 --commander 5
 *
 * web/check_against_python.js runs both and compares them.
 *
 * Works in a browser (window.CommanderSim / Web Worker) and in Node (require).
 */
(function (root) {
  "use strict";

  // ------------------------------------------------ Python's random module
  // MT19937, seeded the way random.Random(int) seeds it, with shuffle() and
  // randrange() done the way Python does them (_randbelow with getrandbits).

  function PyRandom(seed) {
    this.mt = new Uint32Array(624);
    this.mti = 625;
    var a = Math.abs(Math.floor(seed));
    var key = [];
    while (a > 0) {
      key.push(a % 4294967296);
      a = Math.floor(a / 4294967296);
    }
    if (!key.length) key.push(0);
    this.initByArray(key);
  }

  PyRandom.prototype.initGenrand = function (s) {
    var mt = this.mt;
    mt[0] = s >>> 0;
    for (var i = 1; i < 624; i++) {
      var prev = mt[i - 1] ^ (mt[i - 1] >>> 30);
      // 1812433253 * prev + i, mod 2^32, without losing precision
      mt[i] = ((((prev & 0xffff0000) >>> 16) * 1812433253) << 16) +
              (prev & 0x0000ffff) * 1812433253 + i;
    }
    this.mti = 624;
  };

  PyRandom.prototype.initByArray = function (key) {
    var mt = this.mt;
    this.initGenrand(19650218);
    var i = 1, j = 0, n = 624;
    var k = n > key.length ? n : key.length;
    for (; k; k--) {
      var s = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = (mt[i] ^ (((((s & 0xffff0000) >>> 16) * 1664525) << 16) +
              ((s & 0x0000ffff) * 1664525))) + key[j] + j;
      i++; j++;
      if (i >= n) { mt[0] = mt[n - 1]; i = 1; }
      if (j >= key.length) j = 0;
    }
    for (k = n - 1; k; k--) {
      var s2 = mt[i - 1] ^ (mt[i - 1] >>> 30);
      mt[i] = (mt[i] ^ (((((s2 & 0xffff0000) >>> 16) * 1566083941) << 16) +
              (s2 & 0x0000ffff) * 1566083941)) - i;
      i++;
      if (i >= n) { mt[0] = mt[n - 1]; i = 1; }
    }
    mt[0] = 0x80000000;
  };

  PyRandom.prototype.uint32 = function () {
    var mt = this.mt, y, kk;
    if (this.mti >= 624) {
      for (kk = 0; kk < 624 - 397; kk++) {
        y = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
        mt[kk] = mt[kk + 397] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
      }
      for (; kk < 623; kk++) {
        y = (mt[kk] & 0x80000000) | (mt[kk + 1] & 0x7fffffff);
        mt[kk] = mt[kk + (397 - 624)] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
      }
      y = (mt[623] & 0x80000000) | (mt[0] & 0x7fffffff);
      mt[623] = mt[396] ^ (y >>> 1) ^ (y & 1 ? 0x9908b0df : 0);
      this.mti = 0;
    }
    y = mt[this.mti++];
    y ^= y >>> 11;
    y ^= (y << 7) & 0x9d2c5680;
    y ^= (y << 15) & 0xefc60000;
    y ^= y >>> 18;
    return y >>> 0;
  };

  PyRandom.prototype.randbelow = function (n) {
    var k = 32 - Math.clz32(n);         // n.bit_length()
    var r = this.uint32() >>> (32 - k);
    while (r >= n) r = this.uint32() >>> (32 - k);
    return r;
  };

  PyRandom.prototype.choice = function (seq) {
    return seq[this.randbelow(seq.length)];
  };

  // random.sample(population, k), same draws as Python's.
  PyRandom.prototype.sample = function (population, k) {
    var n = population.length, result = new Array(k), i, j;
    if (k < 0 || k > n) throw new Error("Sample larger than population or is negative");
    var setsize = 21;
    if (k > 5) setsize += Math.pow(4, Math.ceil(Math.log(k * 3) / Math.log(4)));
    if (n <= setsize) {
      var pool = population.slice();
      for (i = 0; i < k; i++) {
        j = this.randbelow(n - i);
        result[i] = pool[j];
        pool[j] = pool[n - i - 1];
      }
    } else {
      var selected = {};
      for (i = 0; i < k; i++) {
        j = this.randbelow(n);
        while (selected[j]) j = this.randbelow(n);
        selected[j] = true;
        result[i] = population[j];
      }
    }
    return result;
  };

  PyRandom.prototype.shuffle = function (x) {
    for (var i = x.length - 1; i > 0; i--) {
      var j = this.randbelow(i + 1);
      var t = x[i]; x[i] = x[j]; x[j] = t;
    }
  };

  // ------------------------------------------------------------- the cards
  // A card is a number: kind * 16 + mana value. Same cards, same order as
  // curve.py's (kind, cost) tuples.

  var LAND = 0, SPELL = 1, SOL = 2, ROCK = 3, DORK = 4, GROWTH = 5, CULT = 6,
      CANTRIP = 7, DRAW2 = 8, DRAW3 = 9, ENGINE = 10, VALUE = 11;
  var NAMES = ["land", "spell", "sol", "rock", "dork", "growth", "cultivate",
               "cantrip", "draw2", "draw3", "engine", "value"];
  var RAMP = [SOL, DORK, ROCK, GROWTH, CULT];
  var DRAWS = [CANTRIP, DRAW2, DRAW3, ENGINE, VALUE];
  var DRAW_SPELLS = [CANTRIP, DRAW2, DRAW3];
  var COST = {}; COST[SOL] = 1; COST[DORK] = 1; COST[ROCK] = 2; COST[GROWTH] = 2;
  COST[CULT] = 3; COST[CANTRIP] = 1; COST[DRAW2] = 2; COST[DRAW3] = 4;
  COST[ENGINE] = 3; COST[VALUE] = 2;
  var CARDS = {}; CARDS[CANTRIP] = 1; CARDS[DRAW2] = 2; CARDS[DRAW3] = 3; CARDS[VALUE] = 1;
  var TURNS = 12, RAMP_FIRST_UNTIL = 4, HAND_LIMIT = 7;

  var DEFAULT_CURVE = { 1: 5, 2: 11, 3: 12, 4: 10, 5: 7, 6: 5, 7: 4 };
  var SHAPE = { 1: 5, 2: 11, 3: 12, 4: 10, 5: 7, 6: 5, 7: 3, 8: 1 };
  var RAMP_ORDER = [SOL, ROCK, GROWTH, ROCK, CULT, ROCK, GROWTH, DORK, CULT, ROCK,
                    ROCK, GROWTH, CULT, ROCK, DORK, GROWTH, ROCK, CULT, ROCK, GROWTH,
                    DORK, ROCK, CULT, GROWTH];
  var DRAW_ORDER = [DRAW2, ENGINE, VALUE, DRAW2, DRAW3, VALUE, DRAW2, ENGINE, DRAW3,
                    CANTRIP, VALUE, DRAW2, CANTRIP, ENGINE, DRAW3, VALUE, DRAW2,
                    CANTRIP, VALUE, DRAW3, ENGINE, DRAW2, CANTRIP, VALUE];

  function card(kind, mv) { return kind * 16 + mv; }
  function kindOf(c) { return c >> 4; }
  function mvOf(c) { return c & 15; }
  var LAND_CARD = card(LAND, 0);

  function mix(order, kinds, n) {
    if (n > order.length) throw new Error("goes up to " + order.length);
    var m = [];
    kinds.forEach(function (k) { m.push([k, 0]); });
    for (var i = 0; i < n; i++) {
      for (var j = 0; j < m.length; j++) if (m[j][0] === order[i]) m[j][1]++;
    }
    return m;   // [kind, count] pairs, in Python's dict order
  }
  function rampMix(n) { return mix(RAMP_ORDER, RAMP, n); }
  function drawMix(n) { return mix(DRAW_ORDER, DRAWS, n); }

  function curveSpells(curve) {
    var spells = [];
    Object.keys(curve).map(Number).sort(function (a, b) { return a - b; })
      .forEach(function (mv) { for (var i = 0; i < curve[mv]; i++) spells.push(card(SPELL, mv)); });
    return spells;
  }

  function buildDeck(lands, ramp, draw, curve) {
    var deck = [], i;
    for (i = 0; i < lands; i++) deck.push(LAND_CARD);
    ramp.concat(draw).forEach(function (p) {
      for (var i = 0; i < p[1]; i++) deck.push(card(p[0], COST[p[0]]));
    });
    var spells = curveSpells(curve || DEFAULT_CURVE);
    var need = 99 - deck.length;
    if (need < 0) throw new Error("more than 99 lands, ramp and draw");
    if (need <= spells.length) {
      var step = need ? spells.length / need : 0, picked = [];
      for (i = 0; i < need; i++) picked.push(spells[Math.floor(i * step)]);
      spells = picked;
    } else {
      var rng = new PyRandom(0);
      while (spells.length < need) spells.push(spells[rng.randbelow(spells.length)]);
    }
    return deck.concat(spells);
  }

  function tilt(k, n) {
    var mvs = [1, 2, 3, 4, 5, 6, 7, 8], w = {}, tot = 0, raw = {}, out = {}, left = n;
    mvs.forEach(function (mv) { w[mv] = SHAPE[mv] * Math.exp(k * mv); tot += w[mv]; });
    mvs.forEach(function (mv) {
      raw[mv] = n * w[mv] / tot;
      out[mv] = Math.floor(raw[mv]);
      left -= out[mv];
    });
    // Python's sorted() is stable, so ties keep mana value order.
    var order = mvs.slice().sort(function (a, b) {
      var d = (raw[b] - out[b]) - (raw[a] - out[a]);
      return d !== 0 ? d : a - b;
    });
    for (var i = 0; i < left; i++) out[order[i]]++;
    return out;
  }

  function totalMv(c) {
    var s = 0;
    for (var mv in c) s += Number(mv) * c[mv];
    return s;
  }

  function curveFor(avg, lands, ramp, draw) {
    var nfix = 0, mvfix = 0;
    ramp.concat(draw).forEach(function (p) { nfix += p[1]; mvfix += COST[p[0]] * p[1]; });
    var nspell = 99 - lands - nfix;
    var want = avg * (99 - lands) - mvfix;
    var lo = -4.0, hi = 4.0;
    for (var i = 0; i < 60; i++) {
      var mid = (lo + hi) / 2;
      if (totalMv(tilt(mid, nspell)) < want) lo = mid; else hi = mid;
    }
    var a = tilt(lo, nspell), b = tilt(hi, nspell);
    var best = Math.abs(totalMv(b) - want) < Math.abs(totalMv(a) - want) ? b : a;
    for (;;) {
      var gap = want - totalMv(best);
      if (Math.abs(gap) <= 0.5) break;   // curve.py: exactly 0.5 cannot get closer
      var step = gap > 0 ? 1 : -1, pick = null;
      for (var mv = 1; mv <= 8; mv++) {
        if (best[mv] && mv + step >= 1 && mv + step <= 8 &&
            (pick === null || best[mv] > best[pick])) pick = mv;
      }
      if (pick === null) throw new Error("that average can't be reached with these cards");
      best[pick]--;
      best[pick + step]++;
    }
    var out = {};
    for (var m = 1; m <= 8; m++) if (best[m]) out[m] = best[m];
    return out;
  }

  function avgMv(deck) {
    var s = 0, n = 0;
    deck.forEach(function (c) { if (kindOf(c) !== LAND) { s += mvOf(c); n++; } });
    return s / n;
  }

  // -------------------------------------------------------------- mulligans

  function count(hand, kinds) {
    var n = 0;
    for (var i = 0; i < hand.length; i++) if (kinds.indexOf(kindOf(hand[i])) >= 0) n++;
    return n;
  }
  var CHEAP_HELP = RAMP.concat([CANTRIP, DRAW2, VALUE]);
  var LANDS = [LAND];

  function keepRule(hand, mulls, toBottom) {
    var lands = count(hand, LANDS);
    if (mulls === 0) return (lands >= 3 && lands <= 5) || (lands === 2 && count(hand, CHEAP_HELP) > 0);
    if (toBottom === 0) return lands >= 2 && lands <= 5;
    if (toBottom === 1) return lands >= 2 && lands <= 6;
    return lands >= 1;
  }

  function remove(arr, c) { arr.splice(arr.indexOf(c), 1); }

  // First card with the highest mana value (Python's max() keeps the first).
  function firstMax(cards) {
    var best = cards[0];
    for (var i = 1; i < cards.length; i++) if (mvOf(cards[i]) > mvOf(best)) best = cards[i];
    return best;
  }

  function bottomCards(hand, k) {
    hand = hand.slice();
    for (var n = 0; n < k; n++) {
      var pick;
      if (count(hand, LANDS) > 4) {
        pick = LAND_CARD;
      } else {
        var spells = hand.filter(function (c) { return kindOf(c) === SPELL; });
        var others = hand.filter(function (c) { return kindOf(c) !== LAND; });
        if (spells.length) pick = firstMax(spells);
        else if (others.length) pick = firstMax(others);
        else pick = LAND_CARD;
      }
      remove(hand, pick);
    }
    return hand;
  }

  // mulls: mulligans already taken (the hand test starts at 1, the free one).
  function mulligan(deck, rng, mulls) {
    mulls = mulls || 0;
    for (;;) {
      var lib = deck.slice();
      rng.shuffle(lib);
      var hand = lib.slice(0, 7);
      lib = lib.slice(7);
      var toBottom = Math.max(0, mulls - 1);
      if (toBottom >= 4 || keepRule(hand, mulls, toBottom)) {
        var kept = bottomCards(hand, toBottom);
        var rest = hand.slice();
        kept.forEach(function (c) { remove(rest, c); });
        return { hand: kept, lib: lib.concat(rest), mulls: mulls };
      }
      mulls++;
    }
  }

  // --------------------------------------------------------------- one game
  // curve.py's play() with colors off, no tapped lands and no fetchlands
  // (the defaults the core videos used). searchRng: land search takes a
  // random basic (curve.py's search_rng, used by the hand videos).

  function play(hand, lib, commander, turns, searchRng) {
    hand = hand.slice();
    lib = lib.slice();
    var st = { pos: 0, lands: 0, rocks: 0, dorksReady: 0, dorksNew: 0, engines: 0,
               enginesNew: 0, cmdr: null, spent: 0, other: 0, wasted: 0, drawn: 0,
               discards: 0, missed: 0, played: false, avail: 0, t: 0, cast: 0 };
    var out = { lands: [], mana: [], spent: [], wasted: [], drawn: [], gas: [],
                discards: [], missed: [], empty: [], cast: [], idle: [], dead: [] };

    function draw(n) {
      for (var i = 0; i < n; i++) {
        if (st.pos < lib.length) { hand.push(lib[st.pos]); st.pos++; st.drawn++; }
      }
    }
    function fetchLand() {
      if (searchRng) {
        var basics = [];
        for (var b = st.pos; b < lib.length; b++) if (lib[b] === LAND_CARD) basics.push(b);
        if (!basics.length) return false;
        lib.splice(searchRng.choice(basics), 1);
        return true;
      }
      for (var i = st.pos; i < lib.length; i++) {
        if (lib[i] === LAND_CARD) { lib.splice(i, 1); return true; }
      }
      return false;
    }
    function landDrop() {
      if (st.played) return;
      var i = hand.indexOf(LAND_CARD);
      if (i < 0) return;
      hand.splice(i, 1);
      st.played = true;
      st.lands++;
      st.avail++;
    }
    function canPay(cost) { return st.avail >= cost; }
    function pay(c) { remove(hand, c); st.avail -= mvOf(c); }

    function tryCommander() {
      if (st.cmdr === null && canPay(commander)) {
        st.avail -= commander;
        st.spent += commander;
        st.cmdr = st.t;
        return true;
      }
      return false;
    }
    function tryRamp() {
      for (var i = 0; i < RAMP.length; i++) {
        var k = RAMP[i], c = card(k, COST[k]);
        if (hand.indexOf(c) >= 0 && canPay(COST[k])) {
          pay(c);
          st.other += COST[k];
          if (k === SOL) { st.rocks += 2; st.avail += 2; }
          else if (k === ROCK) { st.rocks += 1; st.avail += 1; }
          else if (k === DORK) { st.dorksNew += 1; }
          else {
            if (fetchLand()) st.lands += 1;            // enters tapped
            if (k === CULT && fetchLand()) { hand.push(LAND_CARD); landDrop(); }
          }
          return true;
        }
      }
      return false;
    }
    function tryEngine() {
      var c = card(ENGINE, COST[ENGINE]);
      if (hand.indexOf(c) >= 0 && canPay(COST[ENGINE])) {
        pay(c); st.other += COST[ENGINE]; st.enginesNew++;
        return true;
      }
      return false;
    }
    function castableSpells() {
      return hand.filter(function (c) {
        var k = kindOf(c);
        return (k === SPELL || k === VALUE) && canPay(mvOf(c));
      });
    }
    function tryDrawSpell() {
      var best = null;
      for (var i = 0; i < hand.length; i++) {
        var c = hand[i], k = kindOf(c);
        if (DRAW_SPELLS.indexOf(k) < 0 || !canPay(mvOf(c))) continue;
        // max by (cards drawn, -cost), first one wins ties
        if (best === null || CARDS[k] > CARDS[kindOf(best)] ||
            (CARDS[k] === CARDS[kindOf(best)] && mvOf(c) < mvOf(best))) best = c;
      }
      if (best === null) return false;
      pay(best);
      st.other += mvOf(best);
      draw(CARDS[kindOf(best)]);
      landDrop();
      return true;
    }
    function trySpell() {
      var fits = castableSpells();
      if (!fits.length) return false;
      var best = fits[0];
      for (var i = 1; i < fits.length; i++) {
        var c = fits[i];
        // max by (cost, is value creature)
        if (mvOf(c) > mvOf(best) ||
            (mvOf(c) === mvOf(best) && kindOf(c) === VALUE && kindOf(best) !== VALUE)) best = c;
      }
      pay(best);
      st.spent += mvOf(best);
      st.cast++;
      if (kindOf(best) === VALUE) { draw(1); landDrop(); }
      return true;
    }
    function needCards() { return !st.played || !castableSpells().length; }

    for (var t = 1; t <= turns; t++) {
      st.t = t;
      st.dorksReady += st.dorksNew;
      st.engines += st.enginesNew;
      st.dorksNew = st.enginesNew = 0;
      st.played = false;
      draw(1 + st.engines);
      st.avail = st.lands + st.rocks + st.dorksReady;
      var before = st.spent + st.other;
      var early = t <= RAMP_FIRST_UNTIL;

      landDrop();
      var manaNow = st.lands + st.rocks + st.dorksReady;
      for (;;) {
        if (tryCommander()) continue;
        if (early && (tryRamp() || tryEngine())) continue;
        if (needCards() && tryDrawSpell()) continue;
        if (trySpell()) continue;
        if (tryDrawSpell()) continue;
        if ((!early && tryRamp()) || tryEngine()) continue;
        break;
      }

      if (!st.played) st.missed++;
      out.idle.push(st.spent + st.other === before && t >= 2);
      var dead = 0, nonland = 0, i;
      for (i = 0; i < hand.length; i++) {
        var k = kindOf(hand[i]);
        if ((k === SPELL || k === VALUE) && mvOf(hand[i]) > manaNow + 1) dead++;
        if (k !== LAND) nonland++;
      }
      out.dead.push(dead);
      st.wasted += st.avail;
      out.empty.push(nonland === 0);
      while (hand.length > HAND_LIMIT) {
        if (count(hand, LANDS) > 2) {
          remove(hand, LAND_CARD);
        } else {
          var nl = hand.filter(function (c) { return kindOf(c) !== LAND; });
          remove(hand, nl.length ? firstMax(nl) : LAND_CARD);
        }
        st.discards++;
      }
      nonland = 0;
      for (i = 0; i < hand.length; i++) if (kindOf(hand[i]) !== LAND) nonland++;
      out.lands.push(st.lands);
      out.mana.push(manaNow);
      out.spent.push(st.spent);
      out.wasted.push(st.wasted);
      out.drawn.push(st.drawn);
      out.gas.push(nonland);
      out.discards.push(st.discards);
      out.missed.push(st.missed);
      out.cast.push(st.cast);
    }
    out.cmdrTurn = st.cmdr || turns + 1;
    return out;
  }

  // ------------------------------------------------------------- the tally
  // Same keys as curve.py's Tally, plus a few extras for the web page
  // (per-turn mana and lands, commander turn spread).

  function Tally(turns, cmdrTurn) {
    this.turns = turns;
    this.cmdrTurn = cmdrTurn;
    this.n = 0;
    this.s = {};
    this.cmdrHist = new Array(turns + 2).fill(0);
    this.mana = new Array(turns).fill(0);
    this.lands = new Array(turns).fill(0);
  }
  Tally.prototype.add = function (k, v) { this.s[k] = (this.s[k] || 0) + Number(v); };
  Tally.prototype.game = function (r, mulls) {
    this.n++;
    var a = this.add.bind(this), T, t;
    a("cmdr_turn", r.cmdrTurn);
    a("cmdr_on_time", r.cmdrTurn <= this.cmdrTurn);
    a("mulls", mulls);
    a("stuck_t4", r.lands[3] <= 2);
    a("missed_t1_t6", r.missed[5]);
    a("no_spell_t1_t4", r.cast[3] === 0);
    a("cast_t1_t4", r.cast[3]);
    // five-lands/fivelands.py's extras (FloodTally)
    a("cmdr_by_t4", r.cmdrTurn <= 4);
    a("cmdr_by_t5", r.cmdrTurn <= 5);
    var idle = 0;
    for (t = 1; t < 8; t++) idle += r.idle[t] ? 1 : 0;
    a("idle_t2_t8", idle);
    [3, 4, 5].forEach(function (T) { a("spent_t1_t" + T, r.spent[T - 1]); });
    [6, 8, 10, 12].forEach(function (T) {
      if (T <= this.turns) {
        a("spent_t1_t" + T, r.spent[T - 1]);
        a("wasted_t1_t" + T, r.wasted[T - 1]);
        a("discards_t1_t" + T, r.discards[T - 1]);
        a("drawn_t1_t" + T, r.drawn[T - 1]);
        a("cast_t1_t" + T, r.cast[T - 1]);
      }
    }, this);
    for (t = 0; t < this.turns; t++) {
      a("spent_t" + (t + 1), r.spent[t]);
      a("gas_t" + (t + 1), r.gas[t]);
      a("empty_t" + (t + 1), r.empty[t]);
      a("idle_t" + (t + 1), r.idle[t]);
      a("dead_t" + (t + 1), r.dead[t]);
      a("wasted_t" + (t + 1), r.wasted[t] - (t ? r.wasted[t - 1] : 0));
      this.mana[t] += r.mana[t];
      this.lands[t] += r.lands[t];
    }
    this.cmdrHist[r.cmdrTurn]++;
  };
  Tally.prototype.result = function () {
    var n = this.n, out = { games: n };
    for (var k in this.s) out[k] = this.s[k] / n;
    out.mana_by_turn = this.mana.map(function (v) { return v / n; });
    out.lands_by_turn = this.lands.map(function (v) { return v / n; });
    // cmdr_by_turn[t-1]: share of games with the commander out by turn t
    var acc = 0;
    out.cmdr_by_turn = [];
    for (var t = 1; t <= this.turns; t++) { acc += this.cmdrHist[t]; out.cmdr_by_turn.push(acc / n); }
    out.cmdr_turn_share = this.cmdrHist.slice(1).map(function (v) { return v / n; });
    return out;
  };

  // ------------------------------------------------------------- deck test
  // opts: lands, ramp, draw, commander, games, seed, turns, avg (null = the
  // typical curve). onProgress(done, games) is called now and then.

  function deckTest(opts, onProgress) {
    var lands = opts.lands, commander = opts.commander;
    var games = opts.games || 20000, turns = opts.turns || TURNS;
    var ramp = rampMix(opts.ramp), draw = drawMix(opts.draw);
    var avg = opts.avg == null ? null : opts.avg;
    var rng = new PyRandom(opts.seed == null ? 1 : opts.seed);
    var curve = avg == null ? null : curveFor(avg, lands, ramp, draw);
    var deck = buildDeck(lands, ramp, draw, curve);
    var tally = new Tally(turns, commander);
    while (tally.n < games) {
      var m = mulligan(deck, rng);
      tally.game(play(m.hand, m.lib, commander, turns), m.mulls);
      if (onProgress && tally.n % 2000 === 0) onProgress(tally.n, games);
    }
    var r = tally.result();
    r.lands = lands; r.commander = commander; r.turns = turns;
    r.avg = Math.round(avgMv(deck) * 1000) / 1000;
    r.target = avg;
    var parts = [];
    for (var mv = 1; mv <= 8; mv++) {
      parts.push(mv + ":" + deck.filter(function (c) { return c === card(SPELL, mv); }).length);
    }
    r.curve = parts.join(" ");
    r.ramp = opts.ramp;
    draw.forEach(function (p) { r[NAMES[p[0]]] = p[1]; });
    r.draw = opts.draw;
    r.ramp_mix = {};
    ramp.forEach(function (p) { r.ramp_mix[NAMES[p[0]]] = p[1]; });
    return r;
  }

  // ------------------------------------------------------------- hand test
  // five-lands/fivelands.py's hand_test: deal a given opening seven many
  // times, play it kept, and play a mulligan from the same deck.

  var CARD_NAMES = {};
  NAMES.forEach(function (n, k) { CARD_NAMES[n] = k; });

  // "3" -> a 3-mana spell, "rock" -> a 2-mana rock, as in fivelands.py.
  function parseCard(tok) {
    if (/^[0-9]+$/.test(tok)) return card(SPELL, parseInt(tok, 10));
    var k = CARD_NAMES[tok];
    if (k == null || COST[k] == null) throw new Error("unknown card " + tok);
    return card(k, COST[k]);
  }

  function deal(deck, rng, lands, cards, size) {
    var pool = deck.slice(), hand = [];
    function take(pred, k) {
      var idx = [];
      for (var i = 0; i < pool.length; i++) if (pred(pool[i])) idx.push(i);
      if (idx.length < k) throw new Error("the deck doesn't have those cards");
      rng.sample(idx, k).sort(function (a, b) { return b - a; })
        .forEach(function (i) { hand.push(pool.splice(i, 1)[0]); });
    }
    take(function (c) { return kindOf(c) === LAND; }, lands);
    cards.forEach(function (c) {
      if (pool.indexOf(c) < 0) {
        // Not in this deck: it replaces a random spell, so the deck stays 99.
        var spells = [];
        for (var i = 0; i < pool.length; i++) if (kindOf(pool[i]) === SPELL) spells.push(i);
        pool[rng.choice(spells)] = c;
      }
      take(function (x) { return x === c; }, 1);
    });
    take(function (c) { return kindOf(c) !== LAND; }, size - hand.length);
    rng.shuffle(pool);
    return { hand: hand, lib: pool };
  }

  // opts: handLands, cards (["2", "rock", ...]), lands (deck), ramp, draw,
  // avg, commander, games, seed, alreadyMulled, turns.
  function handTest(opts, onProgress) {
    var games = opts.games || 20000, turns = opts.turns || TURNS, commander = opts.commander;
    var seed = opts.seed == null ? 1 : opts.seed;
    var rng = new PyRandom(seed), search = new PyRandom(seed + 7919);
    var ramp = rampMix(opts.ramp), draw = drawMix(opts.draw);
    var avg = opts.avg == null ? null : opts.avg;
    var deck = buildDeck(opts.lands, ramp, draw, avg == null ? null : curveFor(avg, opts.lands, ramp, draw));
    var cards = (opts.cards || []).map(parseCard);
    if (opts.handLands + cards.length > 7) throw new Error("more than seven cards");
    var keep = new Tally(turns, commander), mull = new Tally(turns, commander);
    var start = opts.alreadyMulled ? 2 : 1;
    for (var g = 0; g < games; g++) {
      var d = deal(deck, rng, opts.handLands, cards, 7);
      keep.game(play(d.hand, d.lib, commander, turns, search), 0);
      var m = mulligan(deck, rng, start);
      mull.game(play(m.hand, m.lib, commander, turns, search), m.mulls);
      if (onProgress && (g + 1) % 1000 === 0) onProgress(g + 1, games);
    }
    return { deck_avg: Math.round(avgMv(deck) * 1000) / 1000, deck_lands: opts.lands,
             ramp: opts.ramp, draw: opts.draw, commander: commander,
             already_mulled: !!opts.alreadyMulled, games: games,
             keep: keep.result(), mulligan: mull.result() };
  }

  var api = { PyRandom: PyRandom, deckTest: deckTest, handTest: handTest, curveFor: curveFor,
              rampMix: rampMix, drawMix: drawMix, buildDeck: buildDeck, avgMv: avgMv,
              typicalAvg: function (lands, ramp, draw) {
                return avgMv(buildDeck(lands, rampMix(ramp), drawMix(draw), null));
              },
              MAX_RAMP: RAMP_ORDER.length, MAX_DRAW: DRAW_ORDER.length, TURNS: TURNS };
  if (typeof module !== "undefined" && module.exports) module.exports = api;
  else root.CommanderSim = api;
})(typeof self !== "undefined" ? self : this);
