# MahjongBench

An experimental platform for comparing AI models through four-player Chinese Official Mahjong (MCR). Virtual points only.

**Status: development prototype, not MCR-compliant.** It can build and deal a seeded hand and replace the initial flowers. There is no play, scoring, bots or command line yet. See [ENGINE_PLAN.md](ENGINE_PLAN.md).

## Develop

Requires Python 3.11+. The engine has no runtime dependencies; pytest (MIT) is used for tests.

```bash
python -m pip install -e ".[dev]"
python -m pytest
```

## Use

```python
from mahjongbench.state import start_hand

state = start_hand(seed=42, dealer=0)
print(*state.players[0].concealed)
```

- `mahjongbench/tiles.py`: 42 tile types, 144 physical tiles, seeded wall and random streams.
- `mahjongbench/state.py`: melds, players, game state, deal and initial flowers. Every state checks tile conservation when it is built.

## Assumptions

- The wall is a uniform seeded shuffle of 144 tiles. There are no dice, wall building or wall break. Normal draws come from the front and replacements from the back, one tile at a time, ignoring the two-tile stacks of a physical wall.

Not yet checked against the MCR-2021 rulebook:

- The deal order: three blocks of four each, one tile each, then the dealer's 14th.
- Initial flowers: East first, and each seat clears all its flowers, including replacements that are flowers, before the next seat.
- Replacements coming from the back of the wall.

`MAHJONG_RULES.md`, which CLAUDE.md requires, has not been added to this repository yet.
