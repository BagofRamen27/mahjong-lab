"""Baseline agents. An agent sees an Observation and returns the index of its choice."""

from __future__ import annotations

import random
from collections.abc import Callable
from typing import Protocol

from .observation import Observation


class Agent(Protocol):
    def choose(self, observation: Observation) -> int: ...


class RandomAgent:
    """Picks any legal choice with equal probability, so it may decline a win."""

    def __init__(self, rng: random.Random) -> None:
        self._rng = rng

    def choose(self, observation: Observation) -> int:
        return self._rng.randrange(len(observation.choices))


class HeuristicAgent:
    """Deterministic: wins or melds whenever it can, else drops its least connected tile."""

    def __init__(self, rng: random.Random) -> None:
        pass

    def choose(self, observation: Observation) -> int:
        kinds = [c.kind for c in observation.choices]
        # Choices list a win first, then a pung, then chows.
        if kinds[0] != "discard":
            return 0
        return min(
            range(len(kinds)),
            key=lambda i: _links(observation.choices[i].tiles[0], observation.hand),
        )


def _links(tile: str, hand: tuple[str, ...]) -> int:
    """Count tiles in hand, itself included, that could share a pair, pung or chow with it."""
    if not tile[0].isdigit():
        return hand.count(tile)
    return sum(t[1:] == tile[1:] and abs(int(t[0]) - int(tile[0])) <= 2
               for t in hand if t[0].isdigit())


AGENTS: dict[str, Callable[[random.Random], Agent]] = {
    "random": RandomAgent,
    "heuristic": HeuristicAgent,
}
