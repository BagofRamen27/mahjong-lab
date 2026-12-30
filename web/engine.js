// Browser copy of the Python rules engine (mahjongbench/state.py, engine.py, hands.py).
// The Python engine is the authority: tests/test_web_parity.py replays its hands here and
// compares every state and legal action. Change the rules there first, then here.
"use strict";

const Mahjong = (() => {
  // A tile is its physical ID, 0-143. Types 0-26 are suits, 27-33 honours, 34-41 flowers.
  const CODES = [];
  for (const suit of "mps") for (let r = 1; r <= 9; r++) CODES.push(r + suit);
  CODES.push("E", "S", "W", "N", "RD", "GD", "WD");
  for (let i = 1; i <= 8; i++) CODES.push("F" + i);

  const typeOf = (id) => (id < 136 ? id >> 2 : id - 102);
  const isFlower = (id) => id >= 136;
  const sorted = (ids) => [...ids].sort((a, b) => a - b);

  function allGroups(counts) {
    const i = counts.findIndex((n) => n > 0);
    if (i < 0) return true;
    const options = counts[i] >= 3 ? [[i, i, i]] : [];
    if (i < 27 && i % 9 <= 6 && counts[i + 1] && counts[i + 2]) options.push([i, i + 1, i + 2]);
    return options.some((group) => {
      const rest = [...counts];
      for (const j of group) rest[j]--;
      return allGroups(rest);
    });
  }

  function isWinning(hand, meldCount) {
    if (hand.length !== 14 - 3 * meldCount || hand.some(isFlower)) return false;
    const counts = Array(34).fill(0);
    for (const id of hand) counts[typeOf(id)]++;
    return counts.some((n, i) => {
      if (n < 2) return false;
      const rest = [...counts];
      rest[i] -= 2;
      return allGroups(rest);
    });
  }

  function breakWall(tiles, dealer, dice) {
    const total = dice[0] + dice[1];
    const side = (dealer + total - 1) % 4;
    const at = 2 * (((4 - side) % 4) * 18 + total);
    return [...tiles.slice(at), ...tiles.slice(0, at)];
  }

  // Expose one flower and take the last stack's top tile, then its bottom one.
  function replaceFlower(player, wall, alreadyTaken) {
    const flower = player.hand.find(isFlower);
    const hand = player.hand.filter((id) => id !== flower);
    if (wall.length) {
      const at = wall.length - (alreadyTaken % 2 === 0 && wall.length > 1 ? 2 : 1);
      hand.push(wall[at]);
      wall = wall.filter((_, i) => i !== at);
    }
    return [{ ...player, hand: sorted(hand), flowers: [...player.flowers, flower] }, wall];
  }

  const flowerCount = (state) => state.players.reduce((n, p) => n + p.flowers.length, 0);
  const withPlayer = (state, seat, player) =>
    state.players.map((p, i) => (i === seat ? player : p));

  // `tiles` is all 144 IDs in shuffled order.
  function startHand(tiles, dealer, dice) {
    let wall = breakWall(tiles, dealer, dice);
    const hands = [[], [], [], []];
    for (const size of [4, 4, 4, 1])
      for (let i = 0; i < 4; i++) hands[(dealer + i) % 4].push(...wall.splice(0, size));
    hands[dealer].push(wall.shift());
    const state = {
      wall, dealer, dice, active: dealer, phase: "opening_turn", decision: 0,
      players: hands.map((hand) => ({ hand: sorted(hand), melds: [], flowers: [] })),
      discards: [], responses: [], drawn: null, result: null,
    };
    for (let i = 0; i < 4; i++) {
      const seat = (dealer + i) % 4;
      while (state.players[seat].hand.some(isFlower))
        [state.players[seat], state.wall] =
          replaceFlower(state.players[seat], state.wall, flowerCount(state));
    }
    return state;
  }

  function claims(state, seat) {
    const discard = state.discards.at(-1);
    if (seat === discard.seat) return [];
    const player = state.players[seat];
    const out = [];
    if (isWinning([...player.hand, discard.tile], player.melds.length))
      out.push({ seat, kind: "win", tiles: [] });
    if (!state.wall.length) return out;
    const type = typeOf(discard.tile);
    const held = (t) => player.hand.filter((id) => typeOf(id) === t);
    if (held(type).length >= 2)
      out.push({ seat, kind: "claim_pung", tiles: held(type).slice(0, 2) });
    if (seat === (discard.seat + 1) % 4 && type < 27)
      for (const [a, b] of [[-2, -1], [-1, 1], [1, 2]]) {
        const rank = type % 9;
        if (rank + a < 0 || rank + b > 8) continue;
        const [low] = held(type + a), [high] = held(type + b);
        if (low !== undefined && high !== undefined)
          out.push({ seat, kind: "claim_chow", tiles: [low, high] });
      }
    return out;
  }

  function legalActions(state, seat) {
    if ((state.phase === "opening_turn" || state.phase === "discard") && seat === state.active) {
      const { hand, melds } = state.players[seat];
      const firsts = hand.filter((id, i) => !i || typeOf(id) !== typeOf(hand[i - 1]));
      const out = firsts.map((id) => ({ seat, kind: "discard", tiles: [id] }));
      const mayWin = state.phase === "opening_turn" || state.drawn !== null;
      if (mayWin && isWinning(hand, melds.length)) out.unshift({ seat, kind: "win", tiles: [] });
      return out;
    }
    if (state.phase === "claim_window" && state.responses.every((r) => r.seat !== seat)) {
      const out = claims(state, seat);
      return out.length ? [...out, { seat, kind: "pass", tiles: [] }] : out;
    }
    return [];
  }

  const pendingSeats = (state) => [0, 1, 2, 3].filter((s) => legalActions(state, s).length);

  const same = (a, b) =>
    a.seat === b.seat && a.kind === b.kind && a.tiles.join() === b.tiles.join();

  // Returns a new state; the one passed in is never changed.
  function applyAction(state, action) {
    if (!legalActions(state, action.seat).some((a) => same(a, action)))
      throw new Error("illegal action: " + JSON.stringify(action));
    if (action.kind === "win" && state.phase !== "claim_window")
      return end(state, "win_self_draw", action.seat, state.drawn, null);
    if (action.kind === "discard") {
      const player = state.players[action.seat];
      const hand = player.hand.filter((id) => id !== action.tiles[0]);
      state = {
        ...state,
        players: withPlayer(state, action.seat, { ...player, hand }),
        discards: [...state.discards, { seat: action.seat, tile: action.tiles[0] }],
        phase: "claim_window", decision: state.decision + 1, drawn: null,
      };
    } else state = { ...state, responses: [...state.responses, action] };
    return pendingSeats(state).length ? state : closeClaimWindow(state);
  }

  function closeClaimWindow(state) {
    const discard = state.discards.at(-1);
    const wins = state.responses.filter((r) => r.kind === "win").map((r) => r.seat);
    if (wins.length) {
      const turns = (seat) => (seat - discard.seat + 4) % 4;
      const winner = wins.reduce((a, b) => (turns(b) < turns(a) ? b : a));
      const player = state.players[winner];
      state = {
        ...state,
        players: withPlayer(state, winner,
          { ...player, hand: sorted([...player.hand, discard.tile]) }),
        discards: state.discards.slice(0, -1),
      };
      return end(state, "win_discard", winner, discard.tile, discard.seat);
    }
    for (const kind of ["claim_pung", "claim_chow"]) {
      const claim = state.responses.find((r) => r.kind === kind);
      if (claim) return meld(state, claim, discard);
    }
    return draw(state);
  }

  function meld(state, claim, discard) {
    const player = state.players[claim.seat];
    const group = {
      kind: claim.kind.slice(6), tiles: sorted([...claim.tiles, discard.tile]),
      claimed: discard.tile, from: discard.seat,
    };
    return {
      ...state,
      players: withPlayer(state, claim.seat, {
        ...player,
        hand: player.hand.filter((id) => !claim.tiles.includes(id)),
        melds: [...player.melds, group],
      }),
      discards: state.discards.slice(0, -1),
      active: claim.seat, phase: "discard", decision: state.decision + 1, responses: [],
    };
  }

  const end = (state, outcome, winner, tile, discarder) => ({
    ...state, phase: "end", responses: [], drawn: null,
    result: { outcome, winner, tile, discarder },
  });

  function draw(state) {
    if (!state.wall.length) return end(state, "draw", null, null, null);
    const seat = (state.active + 1) % 4;
    const before = state.players[seat];
    let wall = state.wall.slice(1);
    let player = { ...before, hand: sorted([...before.hand, state.wall[0]]) };
    for (let taken = flowerCount(state); player.hand.some(isFlower); taken++)
      [player, wall] = replaceFlower(player, wall, taken);
    const drawn = player.hand.find((id) => !before.hand.includes(id));
    const next = {
      ...state, wall, players: withPlayer(state, seat, player),
      active: seat, phase: "discard", decision: state.decision + 1, responses: [],
    };
    // A flower with no replacement left ends the hand as a draw.
    return drawn === undefined ? end(next, "draw", null, null, null) : { ...next, drawn };
  }

  // The Python HeuristicAgent: win or meld whenever possible, else drop the least
  // connected tile. It is given only its own hand and choices.
  function botChoice(hand, choices) {
    if (choices[0].kind !== "discard") return choices[0];
    const links = (id) => {
      const t = typeOf(id);
      return hand.filter((other) => {
        const o = typeOf(other);
        if (t >= 27) return o === t;
        return o < 27 && Math.floor(o / 9) === Math.floor(t / 9) && Math.abs(o - t) <= 2;
      }).length;
    };
    return choices.reduce((a, b) => (links(b.tiles[0]) < links(a.tiles[0]) ? b : a));
  }

  // For display: the positions of neighbouring tiles that form a pung or chow, in any order.
  function setsIn(ids) {
    const sets = [];
    for (let i = 0; i + 2 < ids.length; i++) {
      const [a, b, c] = sorted(ids.slice(i, i + 3)).map(typeOf);
      const chow = c < 27 && a % 9 <= 6 && b === a + 1 && c === a + 2;
      if ((a === b && b === c) || chow) {
        sets.push(i);
        i += 2;
      }
    }
    return sets;
  }

  return { CODES, typeOf, startHand, legalActions, pendingSeats, applyAction, botChoice, setsIn };
})();

if (typeof module !== "undefined") module.exports = Mahjong;
