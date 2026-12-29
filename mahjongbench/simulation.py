"""Headless hands, batch export and replay checks."""

from __future__ import annotations

import csv
import hashlib
import json
import platform
import time
from collections import Counter
from collections.abc import Sequence
from functools import partial
from multiprocessing import Pool
from pathlib import Path

from . import __version__
from .agents import AGENTS, Agent
from .engine import apply_action, legal_actions, pending_seats
from .observation import observe
from .state import RULESET, Action, ActionKind, GameState, MeldKind, Result, start_hand
from .tiles import Tile, seeded_rng

MAX_ACTIONS = 1000  # far above any real hand: about 110 discards, three answers to each
MAX_INVALID = 3  # invalid answers allowed for one decision before the hand is aborted


class SimulationError(RuntimeError):
    """A hand could not be finished, or a replay does not match its record."""


def play_hand(seed: int, agents: Sequence[Agent]) -> dict:
    """Play one hand and return its private audit record, enough to replay and verify it."""
    state = start_hand(seed)
    record = {
        "ruleset": RULESET,
        "engine_version": __version__,
        "seed": seed,
        "dealer": state.dealer,
        "dice": list(state.dice),
        "start_state": state_digest(state),
        "actions": [],
        "invalid_actions": [],
    }
    while pending := pending_seats(state):
        if len(record["actions"]) >= MAX_ACTIONS:
            raise SimulationError(f"seed {seed}: no result after {MAX_ACTIONS} actions")
        action = _ask(state, pending[0], agents, record["invalid_actions"])
        state = apply_action(state, action)
        record["actions"].append(
            {
                "decision": action.decision,
                "seat": action.seat,
                "kind": action.kind.value,
                "tiles": [str(t) for t in action.tiles],
                "tile_ids": [t.id for t in action.tiles],
                "state": state_digest(state),
            }
        )
    record["result"] = _result(state.result)
    record["melds"] = [[m.kind.value for m in p.melds] for p in state.players]
    record["bonus_tiles"] = [len(p.flowers) for p in state.players]
    return record


def _ask(state: GameState, seat: int, agents: Sequence[Agent], invalid: list) -> Action:
    actions = legal_actions(state, seat)
    observation = observe(state, seat)
    for _ in range(MAX_INVALID):
        answer = agents[seat].choose(observation)
        if type(answer) is int and 0 <= answer < len(actions):
            return actions[answer]
        invalid.append({"decision": state.decision, "seat": seat, "answer": repr(answer)[:200]})
    raise SimulationError(
        f"seat {seat} gave {MAX_INVALID} invalid answers in decision {state.decision}: {invalid}"
    )


def state_digest(state: GameState) -> str:
    """Fingerprint of the full private state, the same on every Python version."""
    fields = [
        [t.id for t in state.wall],
        [
            [
                [t.id for t in p.concealed],
                [
                    [m.kind.value, [t.id for t in m.tiles], m.claimed_tile.id, m.claimed_from]
                    for m in p.melds
                ],
                [t.id for t in p.flowers],
            ]
            for p in state.players
        ],
        [[d.seat, d.tile.id] for d in state.discards],
        [state.dealer, *state.dice, state.active_seat, state.phase.value, state.decision],
        [[r.seat, r.kind.value, [t.id for t in r.tiles]] for r in state.responses],
        state.drawn and state.drawn.id,
        state.result and _result(state.result),
    ]
    return hashlib.sha256(json.dumps(fields).encode()).hexdigest()[:16]


def _result(result: Result) -> dict:
    tile = result.winning_tile
    return {
        "outcome": result.outcome.value,
        "winner": result.winner,
        "winning_tile": None if tile is None else str(tile),
        "discarder": result.discarder,
    }


def verify_replay(record: dict) -> None:
    """Rebuild a hand from its seed and actions, checking every state and the result."""
    seed = record["seed"]
    for name, current in (("ruleset", RULESET), ("engine_version", __version__)):
        if record[name] != current:
            raise SimulationError(f"seed {seed}: recorded {name} {record[name]}, this is {current}")
    state = start_hand(seed)
    if state_digest(state) != record["start_state"]:
        raise SimulationError(f"seed {seed}: the starting state differs")
    for i, a in enumerate(record["actions"]):
        tiles = tuple(Tile(t) for t in a["tile_ids"])
        action = Action(a["decision"], a["seat"], ActionKind(a["kind"]), tiles)
        state = apply_action(state, action)
        if state_digest(state) != a["state"]:
            raise SimulationError(f"seed {seed}: the state differs after action {i}")
    if state.result is None or _result(state.result) != record["result"]:
        raise SimulationError(f"seed {seed}: the result differs")


def verify_file(path: Path, jobs: int | None = None) -> int:
    """Verify every hand in a replay file and return how many there were."""
    count = 0
    with path.open(encoding="utf-8") as lines, Pool(jobs) as pool:
        for _ in pool.imap(_verify_line, lines, chunksize=20):
            count += 1
    if not count:
        raise SimulationError(f"{path} has no hands")
    return count


def _verify_line(line: str) -> None:
    verify_replay(json.loads(line))


def _simulate_one(agent_names: tuple[str, ...], seed: int) -> tuple[dict, float]:
    start = time.perf_counter()
    agents = [AGENTS[name](seeded_rng(seed, f"bot:{i}")) for i, name in enumerate(agent_names)]
    record = play_hand(seed, agents)
    return record, (time.perf_counter() - start) * 1000


def simulate(
    hands: int, first_seed: int, agent_names: Sequence[str], output: Path, jobs: int | None = None
) -> dict:
    """Play independent hands on consecutive seeds and export them to a new directory.

    Writes hands.csv, replay.jsonl (private: it reveals every hidden tile) and
    summary.json. Only duration_ms differs between identical runs.
    """
    if hands < 1:
        raise ValueError("hands must be at least 1")
    if len(agent_names) != 4 or any(name not in AGENTS for name in agent_names):
        raise ValueError(f"need four agents from {', '.join(AGENTS)}")
    output.mkdir(parents=True)  # never overwrite an earlier run

    outcomes: Counter[str] = Counter()
    seats = [Counter() for _ in range(4)]
    invalid = 0
    play = partial(_simulate_one, tuple(agent_names))
    with (
        Pool(jobs) as pool,
        (output / "hands.csv").open("w", newline="", encoding="utf-8") as csv_file,
        (output / "replay.jsonl").open("w", encoding="utf-8") as replay_file,
    ):
        writer = None
        results = pool.imap(play, range(first_seed, first_seed + hands), chunksize=20)
        for game_id, (record, duration) in enumerate(results):
            record = {"experiment_id": output.name, "game_id": game_id,
                      "agents": list(agent_names), **record}
            replay_file.write(json.dumps(record) + "\n")
            row = _row(record, duration)
            if writer is None:
                writer = csv.DictWriter(csv_file, row)
                writer.writeheader()
            writer.writerow(row)

            result = record["result"]
            outcomes[result["outcome"]] += 1
            invalid += row["invalid_actions"]
            if result["winner"] is not None:
                seats[result["winner"]][result["outcome"]] += 1
            if result["discarder"] is not None:
                seats[result["discarder"]]["dealt_in"] += 1

    summary = {
        "experiment_id": output.name,
        "ruleset": RULESET,
        "engine_version": __version__,
        "python": platform.python_version(),
        "hands": hands,
        "first_seed": first_seed,
        "last_seed": first_seed + hands - 1,
        "outcomes": {k: outcomes[k] for k in ("win_self_draw", "win_discard", "draw")},
        "seats": [
            {
                "agent": name,
                "wins": s["win_self_draw"] + s["win_discard"],
                "win_self_draw": s["win_self_draw"],
                "win_discard": s["win_discard"],
                "dealt_in": s["dealt_in"],
            }
            for name, s in zip(agent_names, seats)
        ],
        "invalid_actions": invalid,
    }
    (output / "summary.json").write_text(json.dumps(summary, indent=2) + "\n", encoding="utf-8")
    return summary


def _row(record: dict, duration: float) -> dict:
    result = record["result"]
    kinds = Counter(a["kind"] for a in record["actions"])
    melds = Counter(kind for seat in record["melds"] for kind in seat)
    winner = result["winner"]
    return {
        **{k: record[k] for k in (
            "experiment_id", "game_id", "ruleset", "engine_version", "seed", "dealer")},
        **{f"seat{i}_agent": name for i, name in enumerate(record["agents"])},
        "outcome": result["outcome"],
        "winner": winner,
        "winner_agent": None if winner is None else record["agents"][winner],
        "winning_tile": result["winning_tile"],
        "discarder": result["discarder"],
        "discards": kinds["discard"],
        "actions": len(record["actions"]),
        "pungs": melds[MeldKind.PUNG.value],
        "chows": melds[MeldKind.CHOW.value],
        "bonus_tiles": sum(record["bonus_tiles"]),
        "invalid_actions": len(record["invalid_actions"]),
        "duration_ms": round(duration, 2),
    }
