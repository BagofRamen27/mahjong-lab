"""Tile types, physical tiles and the seeded wall."""

from __future__ import annotations

import random
from dataclasses import dataclass
from enum import Enum


class Suit(Enum):
    CHARACTERS = "characters"
    DOTS = "dots"
    BAMBOO = "bamboo"
    WIND = "wind"
    DRAGON = "dragon"
    FLOWER = "flower"  # the four flowers and the four seasons


@dataclass(frozen=True)
class TileType:
    """What a player sees on a tile face. Carries no physical identity."""

    code: str
    suit: Suit
    rank: int

    @property
    def is_flower(self) -> bool:
        return self.suit is Suit.FLOWER

    @property
    def copies(self) -> int:
        return 1 if self.is_flower else 4


TILE_TYPES: tuple[TileType, ...] = (
    *(
        TileType(f"{rank}{letter}", suit, rank)
        for letter, suit in (("m", Suit.CHARACTERS), ("p", Suit.DOTS), ("s", Suit.BAMBOO))
        for rank in range(1, 10)
    ),
    *(TileType(code, Suit.WIND, i) for i, code in enumerate(("E", "S", "W", "N"), 1)),
    *(TileType(code, Suit.DRAGON, i) for i, code in enumerate(("RD", "GD", "WD"), 1)),
    # F1-F4 plum, orchid, chrysanthemum, bamboo; F5-F8 spring, summer, autumn, winter.
    *(TileType(f"F{i}", Suit.FLOWER, i) for i in range(1, 9)),
)

# Index is the physical tile ID.
_TYPE_BY_ID = tuple(t for t in TILE_TYPES for _ in range(t.copies))
TILE_COUNT = len(_TYPE_BY_ID)


@dataclass(frozen=True, order=True)
class Tile:
    """One physical tile. Serialized as its ID. Never show the ID to a player."""

    id: int

    def __post_init__(self) -> None:
        if type(self.id) is not int or not 0 <= self.id < TILE_COUNT:
            raise ValueError(f"tile ID must be an int in 0..{TILE_COUNT - 1}, got {self.id!r}")

    @property
    def type(self) -> TileType:
        return _TYPE_BY_ID[self.id]

    def __str__(self) -> str:
        return self.type.code


ALL_TILES: tuple[Tile, ...] = tuple(Tile(i) for i in range(TILE_COUNT))


def seeded_rng(seed: int, stream: str) -> random.Random:
    """Return an independent deterministic stream, e.g. "wall" or "bot:0", for a seed."""
    if type(seed) is not int:
        raise TypeError(f"seed must be an int, got {seed!r}")
    return random.Random(f"{stream}:{seed}")


def shuffled_wall(seed: int) -> tuple[Tile, ...]:
    """Normal draws take the first tile; replacement draws take the last."""
    wall = list(ALL_TILES)
    seeded_rng(seed, "wall").shuffle(wall)
    return tuple(wall)
