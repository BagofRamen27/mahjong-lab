# MahjongBench

An experimental platform for comparing AI models through four-player Mahjong, using the [basic general rules](MAHJONG_GENERAL_BASIC.md). No scoring, betting or kongs.

**Status: in development.** Milestone M1 is done: it sets up a seeded hand, with a random dealer, dice, wall break, deal and flower replacement. Play, winning hands, bots and a command line are not built yet.

## Develop

Requires Python 3.11+. The engine has no runtime dependencies; pytest (MIT) is used for tests.

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Use

```python
from mahjongbench.state import start_hand

state = start_hand(seed=42)
print(state.dealer, state.dice)
print(*state.players[state.dealer].concealed)
```

- `mahjongbench/tiles.py`: 42 tile types, 144 physical tiles, seeded shuffle and random streams.
- `mahjongbench/state.py`: melds, players, game state and hand setup. Every state checks tile conservation and hand sizes when it is built.

See [MAHJONG_RULES.md](MAHJONG_RULES.md) for checked rules and approved conventions, and [ENGINE_PLAN.md](ENGINE_PLAN.md) for the architecture.
