# MahjongBench

An experimental platform for comparing AI models through four-player Mahjong, using the [basic general rules](MAHJONG_GENERAL_BASIC.md). No scoring, betting or kongs.

**Status: in development.** Milestones M1 and M2 are done: a seeded hand is set up and played through turns, discards, pungs and chows until the wall runs out. **Winning is not supported yet**, so every hand ends as a draw. Bots, simulation export and a command line are not built yet.

## Develop

Requires Python 3.11+. The engine has no runtime dependencies; pytest (MIT) is used for tests.

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Use

```python
from mahjongbench.engine import apply_action, legal_actions, pending_seats
from mahjongbench.state import start_hand

state = start_hand(seed=42)
while pending := pending_seats(state):
    state = apply_action(state, legal_actions(state, pending[0])[0])
print(state.phase, len(state.discards))
```

- `mahjongbench/tiles.py`: 42 tile types, 144 physical tiles, seeded shuffle and random streams.
- `mahjongbench/state.py`: melds, players, game state and hand setup. Every state checks tile conservation and hand sizes when it is built.
- `mahjongbench/engine.py`: legal actions, claims and turn changes. An illegal action raises `IllegalAction` and leaves the state unchanged.

See [MAHJONG_RULES.md](MAHJONG_RULES.md) for checked rules and approved conventions, and [ENGINE_PLAN.md](ENGINE_PLAN.md) for the architecture.
