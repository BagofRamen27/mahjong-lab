"""Winning hand check: four pungs or chows plus a pair. No special hands."""

from __future__ import annotations

from collections.abc import Iterable

from .tiles import TILE_TYPES, Tile

_INDEX = {t: i for i, t in enumerate(TILE_TYPES)}
_NUMBERED = 27  # the suits come first in TILE_TYPES, nine ranks each


def is_winning(concealed: Iterable[Tile], meld_count: int) -> bool:
    """Whether the concealed tiles, winning tile included, complete the exposed melds."""
    types = [t.type for t in concealed]
    if len(types) != 14 - 3 * meld_count or any(t.is_flower for t in types):
        return False
    counts = [0] * len(TILE_TYPES)
    for t in types:
        counts[_INDEX[t]] += 1
    for i, n in enumerate(counts):
        if n >= 2:
            counts[i] -= 2
            if _all_groups(counts):
                return True
            counts[i] += 2
    return False


def _all_groups(counts: list[int]) -> bool:
    """Whether the counts split fully into pungs and chows, trying every split."""
    i = next((i for i, n in enumerate(counts) if n), None)
    if i is None:
        return True
    options = [(i, i, i)] if counts[i] >= 3 else []
    if i < _NUMBERED and i % 9 <= 6 and counts[i + 1] and counts[i + 2]:
        options.append((i, i + 1, i + 2))
    for group in options:
        rest = counts.copy()
        for j in group:
            rest[j] -= 1
        if _all_groups(rest):
            return True
    return False
