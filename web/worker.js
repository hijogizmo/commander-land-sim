/* Runs the sim off the page's main thread so the page stays responsive. */
importScripts("sim.js");

self.onmessage = function (e) {
  var decks = e.data.decks, results = [];
  try {
    decks.forEach(function (d, i) {
      results.push(CommanderSim.deckTest(d, function (done, games) {
        self.postMessage({ progress: (i + done / games) / decks.length });
      }));
    });
    self.postMessage({ results: results });
  } catch (err) {
    self.postMessage({ error: String(err.message || err) });
  }
};
