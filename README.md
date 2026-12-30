# MahjongBench

**[Play it in your browser](https://mahjong-lab.vercel.app)**: you against three bots.

An experimental platform for comparing AI models through four-player Mahjong, using the [basic general rules](MAHJONG_GENERAL_BASIC.md). No scoring, betting or kongs.

**Status:** the basic engine, two baseline bots, simulation, export and replay checks are built (milestones M1 to M4). No AI models are connected yet. See [BASELINE.md](BASELINE.md) for results.

## Develop

Requires Python 3.11+. The engine has no runtime dependencies; pytest (MIT) is used for tests.

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Play in a browser

`web/` is a playable game against three `heuristic` bots. Serve it locally, then open http://localhost:8000:

```bash
python -m http.server --directory web
```

`web/engine.js` is a JavaScript copy of the rules. The Python engine stays the authority: `tests/test_web_parity.py` replays Python hands through the copy and compares every state, legal action and bot choice. That test needs Node.js and is skipped without it.

## Simulate

Play 1,000 hands. `--seed` is the first hand's seed, and each later hand uses the next number. The output directory must not exist yet.

```bash
python -m mahjongbench.cli simulate --hands 1000 --seed 2026 --agents heuristic,random,heuristic,random --output runs/example
```

Replay every hand from its seed and recorded actions, checking each state and the result:

```bash
python -m mahjongbench.cli replay runs/example/replay.jsonl
```

Agents are listed for seats 0 to 3:

- `random` picks any legal choice with equal probability, and can even decline a win. This is the default.
- `heuristic` wins or melds whenever it can, and otherwise discards its least connected tile.

Each run writes:

- `hands.csv`: one row per hand, for analysis.
- `replay.jsonl`: every action and state fingerprint. **Private:** it reveals hidden tiles, so never show it to an agent.
- `summary.json`: settings and totals.

Hands are independent: the dealer is random and nothing carries over. Identical options give identical files, except for `duration_ms` in `hands.csv`. Replays only verify on the engine version that recorded them.

## Use from Python

```python
from mahjongbench.engine import apply_action, legal_actions, pending_seats
from mahjongbench.state import start_hand

state = start_hand(seed=42)
while pending := pending_seats(state):
    state = apply_action(state, legal_actions(state, pending[0])[0])
print(state.result)
```

- `mahjongbench/tiles.py`: 42 tile types, 144 physical tiles, seeded shuffle and random streams.
- `mahjongbench/state.py`: melds, players, game state and hand setup. Every state checks tile conservation and hand sizes when it is built.
- `mahjongbench/hands.py`: checks for four pungs or chows plus a pair.
- `mahjongbench/engine.py`: legal actions, claims, turn changes and results. An illegal action raises `IllegalAction` and leaves the state unchanged.
- `mahjongbench/observation.py`: the only view of a hand that an agent gets.
- `mahjongbench/agents.py`: the baseline bots. An agent receives an `Observation` and returns the index of its choice. Three invalid answers to one decision abort the run; each one is recorded.
- `mahjongbench/simulation.py` and `mahjongbench/cli.py`: hand runner, export and replay checks.

See [MAHJONG_RULES.md](MAHJONG_RULES.md) for checked rules and approved conventions, and [ENGINE_PLAN.md](ENGINE_PLAN.md) for the architecture.
