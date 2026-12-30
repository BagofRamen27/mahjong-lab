// Replays hands from stdin through web/engine.js. Run by test_web_parity.py.
"use strict";
const crypto = require("node:crypto");
const M = require("../web/engine.js");

// The same text as Python's json.dumps, so both sides hash alike.
const dump = (v) =>
  Array.isArray(v) ? `[${v.map(dump).join(", ")}]`
  : v && typeof v === "object"
    ? `{${Object.entries(v).map(([k, x]) => `"${k}": ${dump(x)}`).join(", ")}}`
  : JSON.stringify(v);

function digest(s) {
  const fields = [
    s.wall,
    s.players.map((p) => [p.hand, p.melds.map((m) => [m.kind, m.tiles, m.claimed, m.from]), p.flowers]),
    s.discards.map((d) => [d.seat, d.tile]),
    [s.dealer, ...s.dice, s.active, s.phase, s.decision],
    s.responses.map((r) => [r.seat, r.kind, r.tiles]),
    s.drawn,
    s.result && {
      outcome: s.result.outcome,
      winner: s.result.winner,
      winning_tile: s.result.tile === null ? null : M.CODES[M.typeOf(s.result.tile)],
      discarder: s.result.discarder,
    },
  ];
  return crypto.createHash("sha256").update(dump(fields)).digest("hex").slice(0, 16);
}

// Sets are marked on neighbours only, in any order, never across suits or honours.
const ids = (codes) => codes.split(" ").map((c, i) => M.CODES.indexOf(c) * 4 + (i % 4));
for (const [codes, want] of [
  ["1m 2m 3m 5p 5p 5p E", "0,3"], ["4s 2s 3s", "0"], ["9m 7m 8m 1p", "0"], ["2m 2m 3m 4m", "1"],
  ["8m 9m 1p", ""], ["E S W", ""], ["RD GD WD", ""], ["7s 8s E 9s", ""], ["5p 5p", ""],
])
  if (M.setsIn(ids(codes)).join() !== want) throw new Error("setsIn: " + codes);

const hands = JSON.parse(require("node:fs").readFileSync(0, "utf8"));
let states = 0;
for (const hand of hands) {
  const check = (what, got, want) => {
    if (JSON.stringify(got) !== JSON.stringify(want))
      throw new Error(`seed ${hand.seed}, state ${states}: ${what}\n js ${JSON.stringify(got)}\n py ${JSON.stringify(want)}`);
  };
  let s = M.startHand(hand.tiles, hand.dealer, hand.dice);
  for (const step of hand.steps) {
    check("state", digest(s), step.state);
    const legal = [0, 1, 2, 3].map((seat) => M.legalActions(s, seat));
    check("legal actions", legal.map((l) => l.map((a) => [a.kind, a.tiles])), step.legal);
    check("bot choices",
      legal.map((l, seat) => (l.length ? l.indexOf(M.botChoice(s.players[seat].hand, l)) : null)),
      step.bot);
    if (step.action) s = M.applyAction(s, step.action);
    states++;
  }
  check("end", s.phase, "end");
}
console.log(JSON.stringify({ hands: hands.length, states }));
