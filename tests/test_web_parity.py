"""The browser rules in web/engine.js must match the Python engine exactly."""

import json
import shutil
import subprocess
from pathlib import Path

import pytest

from mahjongbench.agents import HeuristicAgent
from mahjongbench.engine import apply_action, legal_actions, pending_seats
from mahjongbench.observation import observe
from mahjongbench.simulation import state_digest
from mahjongbench.state import start_hand
from mahjongbench.tiles import seeded_rng, shuffled_tiles


def trace(seed, heuristic_share):
    """Play a hand, recording at each state everything the browser engine must agree on."""
    rng, bot = seeded_rng(seed, "parity"), HeuristicAgent(None)
    state, steps = start_hand(seed), []
    hand = {"seed": seed, "dealer": state.dealer, "dice": state.dice, "steps": steps}
    hand["tiles"] = [t.id for t in shuffled_tiles(seed)]
    while True:
        legal = [legal_actions(state, seat) for seat in range(4)]
        picks = [bot.choose(observe(state, seat)) if legal[seat] else None for seat in range(4)]
        step = {
            "state": state_digest(state),
            "legal": [[[a.kind.value, [t.id for t in a.tiles]] for a in acts] for acts in legal],
            "bot": picks,
            "action": None,
        }
        steps.append(step)
        pending = pending_seats(state)
        if not pending:
            return hand
        seat = rng.choice(pending)
        use_bot = rng.random() < heuristic_share
        action = legal[seat][picks[seat]] if use_bot else rng.choice(legal[seat])
        step["action"] = {
            "seat": seat, "kind": action.kind.value, "tiles": [t.id for t in action.tiles],
        }
        state = apply_action(state, action)


@pytest.mark.skipif(shutil.which("node") is None, reason="needs Node.js")
def test_browser_engine_matches_python():
    # Mostly sensible play, so that wins happen, with random moves for odd positions.
    hands = [trace(seed, (0, 0.8, 1)[seed % 3]) for seed in range(150)]
    run = subprocess.run(
        ["node", str(Path(__file__).with_name("web_parity.js"))],
        input=json.dumps(hands), capture_output=True, text=True, timeout=120,
    )
    assert run.returncode == 0, run.stderr
    states = sum(len(h["steps"]) for h in hands)
    assert json.loads(run.stdout) == {"hands": 150, "states": states}
    assert states > 5000
