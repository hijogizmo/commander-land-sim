/* The page: reads the form, runs the sim (in a Web Worker when it can),
   draws the table and charts. No libraries, no network calls. */
(function () {
  "use strict";
  var Sim = window.CommanderSim;
  var COLORS = { A: "#338ced", B: "#e76624" };
  var NAMES = { A: "Your deck", B: "Second deck" };
  var $ = function (s, el) { return (el || document).querySelector(s); };
  var form = $("#form"), compare = $("#compare"), gamesSel = $("#games");
  var deckEls = { A: $('fieldset[data-deck="A"]'), B: $('fieldset[data-deck="B"]') };
  var last = null;   // last results, for redraw on resize

  // ------------------------------------------------------------ form

  function readDeck(id) {
    var el = deckEls[id], v = function (n) { return el.querySelector('[name="' + n + '"]').value.trim(); };
    var avg = v("avg");
    return {
      lands: parseInt(v("lands"), 10), ramp: parseInt(v("ramp"), 10), draw: parseInt(v("draw"), 10),
      commander: parseInt(v("commander"), 10), avg: avg === "" ? null : parseFloat(avg),
    };
  }

  function writeDeck(id, d) {
    var el = deckEls[id];
    ["lands", "ramp", "draw", "commander", "avg"].forEach(function (k) {
      if (d[k] != null && !isNaN(d[k])) el.querySelector('[name="' + k + '"]').value = d[k];
    });
  }

  function problem(d) {
    if ([d.lands, d.ramp, d.draw, d.commander].some(isNaN)) return "fill in every box";
    if (d.lands < 20 || d.lands > 50) return "lands should be between 20 and 50";
    if (d.ramp < 0 || d.ramp > Sim.MAX_RAMP) return "ramp goes from 0 to " + Sim.MAX_RAMP;
    if (d.draw < 0 || d.draw > Sim.MAX_DRAW) return "card draw goes from 0 to " + Sim.MAX_DRAW;
    if (d.commander < 1 || d.commander > 12) return "commander's mana value should be 1 to 12";
    if (d.lands + d.ramp + d.draw > 90) return "lands, ramp and draw add up to more than 90 of your 99";
    if (d.avg != null) {
      if (isNaN(d.avg)) return "average mana value should be a number like 3.2";
      try { Sim.curveFor(d.avg, d.lands, Sim.rampMix(d.ramp), Sim.drawMix(d.draw)); }
      catch (e) {
        var r = avgRange(d);
        return "an average mana value of " + d.avg + " can't be built with these cards. Try something from " +
          r[0].toFixed(2) + " to " + r[1].toFixed(2);
      }
    }
    return null;
  }

  // Lowest and highest average the curve builder can reach for this deck.
  function avgRange(d) {
    var ok = [];
    for (var i = 100; i <= 800; i += 5) {
      try { Sim.curveFor(i / 100, d.lands, Sim.rampMix(d.ramp), Sim.drawMix(d.draw)); ok.push(i / 100); }
      catch (e) { /* out of reach */ }
    }
    return ok.length ? [ok[0], ok[ok.length - 1]] : [0, 0];
  }

  function updateHints() {
    ["A", "B"].forEach(function (id) {
      var d = readDeck(id), hint = deckEls[id].querySelector('[data-hint="avg"]');
      if ([d.lands, d.ramp, d.draw].some(isNaN) || d.lands + d.ramp + d.draw > 90 ||
          d.ramp > Sim.MAX_RAMP || d.draw > Sim.MAX_DRAW || d.ramp < 0 || d.draw < 0) {
        hint.textContent = ""; return;
      }
      var typ = Sim.typicalAvg(d.lands, d.ramp, d.draw);
      hint.textContent = d.avg == null ? "Blank uses a typical curve (" + typ.toFixed(2) + " for this deck)."
                                       : "A typical curve here would be " + typ.toFixed(2) + ".";
    });
  }

  compare.addEventListener("change", function () {
    deckEls.B.hidden = !compare.checked;
    deckEls.B.querySelectorAll("input").forEach(function (i) { i.disabled = !compare.checked; });
  });
  deckEls.B.querySelectorAll("input").forEach(function (i) { i.disabled = true; });
  form.addEventListener("input", updateHints);

  // ------------------------------------------------------------ running

  var worker = null;
  try { worker = new Worker("worker.js"); } catch (e) { worker = null; }

  function run(decks, done, progress, fail) {
    if (worker) {
      worker.onmessage = function (e) {
        if (e.data.progress != null) progress(e.data.progress);
        else if (e.data.error) fail(e.data.error);
        else done(e.data.results);
      };
      worker.onerror = function () {
        // Some browsers block workers on pages opened straight from disk.
        worker = null;
        run(decks, done, progress, fail);
      };
      worker.postMessage({ decks: decks });
      return;
    }
    setTimeout(function () {
      try { done(decks.map(function (d) { return Sim.deckTest(d); })); }
      catch (err) { fail(String(err.message || err)); }
    }, 30);
  }

  form.addEventListener("submit", function (e) {
    e.preventDefault();
    simulate();
  });

  function simulate() {
    var ids = compare.checked ? ["A", "B"] : ["A"];
    var games = parseInt(gamesSel.value, 10);
    var err = $("#error"), decks = [];
    for (var i = 0; i < ids.length; i++) {
      var d = readDeck(ids[i]), p = problem(d);
      if (p) {
        err.textContent = (ids.length > 1 ? NAMES[ids[i]] + ": " : "") + p.charAt(0).toUpperCase() + p.slice(1) + ".";
        err.hidden = false;
        return;
      }
      d.games = games; d.seed = 1;
      decks.push(d);
    }
    err.hidden = true;
    var go = $("#go"), bar = $("#progress");
    go.disabled = true; go.textContent = "Simulating...";
    bar.hidden = false; bar.firstElementChild.style.width = "0%";
    run(decks, function (results) {
      go.disabled = false; go.textContent = "Simulate";
      bar.hidden = true;
      last = { ids: ids, decks: decks, results: results };
      $("#results").hidden = false;     // before drawing, so charts can measure their width
      render(last);
      try { history.replaceState(null, "", shareUrl()); } catch (e) { /* some embeds block it */ }
      $("#results").scrollIntoView({ behavior: "smooth", block: "start" });
    }, function (p) {
      bar.firstElementChild.style.width = Math.round(p * 100) + "%";
    }, function (msg) {
      go.disabled = false; go.textContent = "Simulate"; bar.hidden = true;
      err.textContent = "Something went wrong: " + msg; err.hidden = false;
    });
  }

  // ------------------------------------------------------------ results

  var ROWS = [
    { label: "Commander cast on turn (average)", key: "cmdr_turn", fmt: 2, better: -1,
      tip: "Games where it never comes down count as turn 13." },
    { label: "Commander out on curve", key: "cmdr_on_time", pct: true, better: 1,
      sub: function (r) { return "by turn " + r.commander; } },
    { label: "Mana spent on real spells, turns 1-6", key: "spent_t1_t6", fmt: 1, better: 1 },
    { label: "Mana spent on real spells, turns 1-8", key: "spent_t1_t8", fmt: 1, better: 1 },
    { label: "Mana spent on real spells, turns 1-10", key: "spent_t1_t10", fmt: 1, better: 1 },
    { label: "Spells cast, turns 1-8", key: "cast_t1_t8", fmt: 1, better: 1,
      sub: function () { return "not counting your commander, ramp and draw"; } },
    { label: "No spell cast in turns 1-4", key: "no_spell_t1_t4", pct: true, better: -1 },
    { label: "Missed land drops, turns 1-6", key: "missed_t1_t6", fmt: 2, better: -1 },
    { label: "Cards drawn, turns 1-12", key: "drawn_t1_t12", fmt: 1, better: 1 },
    { label: "Hand empty after turn 12", key: "empty_t12", pct: true, better: -1 },
    { label: "Mana left unused, turns 1-12", key: "wasted_t1_t12", fmt: 1, better: -1 },
    { label: "Mulligans per game", key: "mulls", fmt: 2, better: -1 },
  ];

  function fmt(row, v) {
    return row.pct ? (v * 100).toFixed(1) + "%" : v.toFixed(row.fmt);
  }

  function esc(s) {
    return String(s).replace(/[&<>"]/g, function (c) {
      return { "&": "&amp;", "<": "&lt;", ">": "&gt;", '"': "&quot;" }[c];
    });
  }

  function render(state) {
    var rs = state.results, two = rs.length > 1;
    var html = "<thead><tr><th></th>" + state.ids.map(function (id) {
      return '<th scope="col"><span class="swatch ' + id.toLowerCase() + '"></span> ' + NAMES[id] + "</th>";
    }).join("") + (two ? '<th scope="col">Difference</th>' : "") + "</tr></thead><tbody>";
    ROWS.forEach(function (row) {
      var sub = row.sub && !two ? ' <span class="note">(' + row.sub(rs[0]) + ")</span>" :
                row.sub && row.key !== "cmdr_on_time" ? ' <span class="note">(' + row.sub(rs[0]) + ")</span>" : "";
      if (row.key === "cmdr_on_time" && two) sub = ' <span class="note">(by the turn that matches its mana value)</span>';
      html += '<tr><th scope="row"' + (row.tip ? ' title="' + esc(row.tip) + '"' : "") + ">" + row.label + sub + "</th>";
      rs.forEach(function (r) { html += "<td>" + fmt(row, r[row.key]) + "</td>"; });
      if (two) {
        var d = rs[1][row.key] - rs[0][row.key];
        var shown = row.pct ? (d * 100).toFixed(1) : d.toFixed(row.fmt);
        var zero = Number(shown) === 0;
        var cls = zero ? "same" : (d * row.better > 0 ? "better" : "worse");
        var word = zero ? "" : (d * row.better > 0 ? " better" : " worse");
        html += '<td class="' + cls + '">' + (zero ? "same" : (d > 0 ? "+" : "") + shown + (row.pct ? " pts" : "") + word) + "</td>";
      }
      html += "</tr>";
    });
    $("#stats").innerHTML = html + "</tbody>";

    $("#decknote").innerHTML = rs.map(function (r, i) {
      return (two ? "<b>" + NAMES[state.ids[i]] + ":</b> " : "") + describe(r);
    }).join("<br>") + "<br>" + rs[0].games.toLocaleString("en-US") + " games per deck.";

    var series = function (fn) {
      return rs.map(function (r, i) { return { id: state.ids[i], values: fn(r) }; });
    };
    lineChart($("#chart-mana"), series(function (r) { return r.mana_by_turn; }), { fmt: function (v) { return v.toFixed(1); } });
    lineChart($("#chart-cmdr"), series(function (r) { return r.cmdr_by_turn; }),
      { max: 1, pct: true, fmt: function (v) { return Math.round(v * 100) + "%"; } });
    lineChart($("#chart-spent"), series(function (r) {
      var out = []; for (var t = 1; t <= r.turns; t++) out.push(r["spent_t" + t]); return out;
    }), { fmt: function (v) { return v.toFixed(1); } });

    turnTable(state);
    $("#cmdline").textContent = rs.map(function (r, i) { return cli(state.decks[i]); }).join("\n");
  }

  function plural(n, one, many) { return n + " " + (n === 1 ? one : many); }

  function describe(r) {
    var rm = r.ramp_mix, parts = [];
    if (rm.sol) parts.push("Sol Ring");
    if (rm.rock) parts.push(plural(rm.rock, "2-mana rock", "2-mana rocks"));
    if (rm.dork) parts.push(plural(rm.dork, "mana dork", "mana dorks"));
    if (rm.growth) parts.push(plural(rm.growth, "Rampant Growth", "Rampant Growths"));
    if (rm.cultivate) parts.push(plural(rm.cultivate, "Cultivate", "Cultivates"));
    var dr = [];
    if (r.draw2) dr.push(plural(r.draw2, "draw-two spell", "draw-two spells"));
    if (r.engine) dr.push(plural(r.engine, "draw engine", "draw engines"));
    if (r.value) dr.push(plural(r.value, "creature that draws", "creatures that draw"));
    if (r.draw3) dr.push(plural(r.draw3, "draw-three spell", "draw-three spells"));
    if (r.cantrip) dr.push(plural(r.cantrip, "cantrip", "cantrips"));
    var curve = r.curve.split(" ").filter(function (p) { return !/:0$/.test(p); })
      .map(function (p) { var x = p.split(":"); return x[1] + "×" + (x[0] === "8" ? "8+" : x[0]); }).join(", ");
    return r.lands + " lands. Ramp: " + (parts.join(", ") || "none") + ". Draw: " + (dr.join(", ") || "none") +
      ". Other spells by mana value: " + curve + ". Average mana value " + r.avg.toFixed(2) +
      ", commander " + r.commander + ".";
  }

  function cli(d) {
    return "python3 curve/curve.py deck --lands " + d.lands + " --ramp " + d.ramp + " --draw " + d.draw +
      " --commander " + d.commander + (d.avg != null ? " --avg " + d.avg : "") + " --games " + d.games;
  }

  function turnTable(state) {
    var rs = state.results, two = rs.length > 1;
    var cols = [["Mana", function (r, t) { return r.mana_by_turn[t].toFixed(2); }],
                ["Lands", function (r, t) { return r.lands_by_turn[t].toFixed(2); }],
                ["Commander out", function (r, t) { return (r.cmdr_by_turn[t] * 100).toFixed(1) + "%"; }],
                ["Spent so far", function (r, t) { return r["spent_t" + (t + 1)].toFixed(1); }],
                ["Cards in hand", function (r, t) { return r["gas_t" + (t + 1)].toFixed(2); }]];
    var h = "<thead><tr><th>Turn</th>";
    cols.forEach(function (c) {
      state.ids.forEach(function (id) { h += "<th>" + c[0] + (two ? " (" + (id === "A" ? "yours" : "second") + ")" : "") + "</th>"; });
    });
    h += "</tr></thead><tbody>";
    for (var t = 0; t < rs[0].turns; t++) {
      h += "<tr><td>" + (t + 1) + "</td>";
      cols.forEach(function (c) { rs.forEach(function (r) { h += "<td>" + c[1](r, t) + "</td>"; }); });
      h += "</tr>";
    }
    $("#turntable").innerHTML = h + "</tbody>";
  }

  // ------------------------------------------------------------ charts

  var SVGNS = "http://www.w3.org/2000/svg";
  function el(name, attrs, parent) {
    var e = document.createElementNS(SVGNS, name);
    for (var k in attrs) e.setAttribute(k, attrs[k]);
    if (parent) parent.appendChild(e);
    return e;
  }

  // Top of the y axis: four gridline steps of a round size (like 1, 2, 2.5, 5 x 10^n).
  function niceMax(v) {
    var raw = v / 4, steps = [1, 1.5, 2, 2.5, 3, 4, 5, 6, 8, 10], p = Math.pow(10, Math.floor(Math.log10(raw)));
    for (var i = 0; i < steps.length; i++) if (steps[i] * p >= raw) return 4 * steps[i] * p;
    return 40 * p;
  }

  function lineChart(fig, series, opt) {
    var legend = $(".legend", fig), plot = $(".plot", fig);
    legend.innerHTML = series.length > 1 ? series.map(function (s) {
      return '<span><i style="background:' + COLORS[s.id] + '"></i>' + NAMES[s.id] + "</span>";
    }).join("") : "";
    plot.innerHTML = "";
    var W = Math.max(300, plot.clientWidth || 480), H = 240;
    var m = { l: 40, r: 12, t: 10, b: 30 }, iw = W - m.l - m.r, ih = H - m.t - m.b;
    var n = series[0].values.length;
    var top = opt.max || niceMax(Math.max.apply(null, series.map(function (s) { return Math.max.apply(null, s.values); })) * 1.05);
    var x = function (i) { return m.l + (n === 1 ? iw / 2 : i * iw / (n - 1)); };
    var y = function (v) { return m.t + ih - v / top * ih; };
    var svg = el("svg", { viewBox: "0 0 " + W + " " + H, role: "img",
      "aria-label": $("figcaption b", fig).textContent + ", turns 1 to " + n + ". Numbers are in the turn by turn table below." }, plot);
    var g = el("g", { "class": "grid" }, svg), ax = el("g", { "class": "axis" }, svg);
    for (var k = 0; k <= 4; k++) {
      var v = top * k / 4;
      el("line", { x1: m.l, x2: W - m.r, y1: y(v), y2: y(v) }, g);
      var tx = el("text", { x: m.l - 8, y: y(v) + 4, "text-anchor": "end" }, ax);
      tx.textContent = opt.pct ? Math.round(v * 100) + "%" : (Math.round(v * 10) / 10);
    }
    for (var i = 0; i < n; i++) {
      var lb = el("text", { x: x(i), y: H - 10, "text-anchor": "middle" }, ax);
      lb.textContent = i + 1;
    }
    var sg = el("g", { "class": "series" }, svg);
    series.forEach(function (s) {
      var d = s.values.map(function (v, i) { return (i ? "L" : "M") + x(i).toFixed(1) + " " + y(v).toFixed(1); }).join("");
      el("path", { d: d, stroke: COLORS[s.id] }, sg);
    });
    // hover: crosshair + tooltip
    var cross = el("line", { "class": "cross", y1: m.t, y2: m.t + ih, visibility: "hidden" }, svg);
    var dots = series.map(function (s) { return el("circle", { r: 5, fill: COLORS[s.id], visibility: "hidden" }, sg); });
    var tip = document.createElement("div");
    tip.className = "tip"; tip.hidden = true; plot.appendChild(tip);
    var hit = el("rect", { x: m.l - 10, y: 0, width: iw + 20, height: H, fill: "transparent" }, svg);
    function show(evt) {
      var r = svg.getBoundingClientRect(), scale = W / r.width;
      var px = ((evt.touches ? evt.touches[0].clientX : evt.clientX) - r.left) * scale;
      var i = Math.max(0, Math.min(n - 1, Math.round((px - m.l) / iw * (n - 1))));
      cross.setAttribute("x1", x(i)); cross.setAttribute("x2", x(i)); cross.setAttribute("visibility", "visible");
      series.forEach(function (s, j) {
        dots[j].setAttribute("cx", x(i)); dots[j].setAttribute("cy", y(s.values[i]));
        dots[j].setAttribute("visibility", "visible");
      });
      tip.innerHTML = "<b>Turn " + (i + 1) + "</b>" + series.map(function (s) {
        return '<br><i style="background:' + COLORS[s.id] + '"></i>' + (series.length > 1 ? NAMES[s.id] + ": " : "") + opt.fmt(s.values[i]);
      }).join("");
      tip.hidden = false;
      var left = x(i) / scale + 12, tw = tip.offsetWidth;
      if (left + tw > r.width) left = x(i) / scale - tw - 12;
      tip.style.left = left + "px";
      tip.style.top = (y(Math.max.apply(null, series.map(function (s) { return s.values[i]; }))) / scale - 10) + "px";
    }
    function hide() {
      tip.hidden = true; cross.setAttribute("visibility", "hidden");
      dots.forEach(function (d) { d.setAttribute("visibility", "hidden"); });
    }
    hit.addEventListener("mousemove", show);
    hit.addEventListener("touchstart", show, { passive: true });
    hit.addEventListener("touchmove", show, { passive: true });
    hit.addEventListener("mouseleave", hide);
  }

  var resizeTimer;
  window.addEventListener("resize", function () {
    clearTimeout(resizeTimer);
    resizeTimer = setTimeout(function () { if (last) render(last); }, 150);
  });

  // ------------------------------------------------------------ share links
  // ?a=lands,ramp,draw,commander,avg&b=...&g=games

  function pack(d) { return [d.lands, d.ramp, d.draw, d.commander, d.avg == null ? "" : d.avg].join(","); }
  function unpack(s) {
    var p = String(s).split(",");
    return { lands: parseInt(p[0], 10), ramp: parseInt(p[1], 10), draw: parseInt(p[2], 10),
             commander: parseInt(p[3], 10), avg: p[4] ? parseFloat(p[4]) : null };
  }
  function shareUrl() {
    var q = "?a=" + pack(readDeck("A"));
    if (compare.checked) q += "&b=" + pack(readDeck("B"));
    q += "&g=" + gamesSel.value;
    return location.pathname + q;
  }

  $("#copylink").addEventListener("click", function () {
    var url = location.origin + shareUrl(), done = function () {
      var c = $("#copied"); c.hidden = false; setTimeout(function () { c.hidden = true; }, 2000);
    };
    if (navigator.clipboard) navigator.clipboard.writeText(url).then(done, function () { prompt("Copy this link:", url); });
    else prompt("Copy this link:", url);
  });

  var q = new URLSearchParams(location.search);
  if (q.get("a")) {
    writeDeck("A", unpack(q.get("a")));
    if (q.get("b")) {
      compare.checked = true;
      compare.dispatchEvent(new Event("change"));
      writeDeck("B", unpack(q.get("b")));
    }
    if (q.get("g") && $('option[value="' + parseInt(q.get("g"), 10) + '"]', gamesSel)) gamesSel.value = parseInt(q.get("g"), 10);
    updateHints();
    simulate();
  } else {
    updateHints();
  }
})();
