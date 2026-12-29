from itertools import combinations_with_replacement, product

import pytest

from mahjongbench.hands import is_winning
from mahjongbench.tiles import ALL_TILES


def hand(codes):
    pool = list(ALL_TILES)
    out = []
    for code in codes.split():
        tile = next(t for t in pool if str(t) == code)
        pool.remove(tile)
        out.append(tile)
    return out


@pytest.mark.parametrize("codes, melds", [
    ("2s 3s 4s 5p 6p 7p 1m 1m 1m RD RD RD E E", 0),  # the example in the specification
    ("1m 1m 1m 2m 2m 2m 3m 3m 3m 4m 4m 4m 5m 5m", 0),  # several groupings
    ("1m 1m 1m 2m 2m 2m 3m 3m 3m 4m 4m 4m 5m 6m", 0),  # only as 11 123 234 234 456
    ("1m 1m 2m 2m 3m 3m 4m 4m 5m 5m 6m 6m 9m 9m", 0),  # chows, not seven pairs
    ("2m 2m 2m 3m 4m 5m 6m 7m E E E S S S", 0),  # the pair is hidden in 2m 2m 2m
    ("E E E 1p 2p 3p 4p 5p 6p WD WD", 1),
    ("N N", 4),
])
def test_winning_hands(codes, melds):
    assert is_winning(hand(codes), melds)


@pytest.mark.parametrize("codes, melds", [
    ("1m 1m 3m 3m 5p 5p 7p 7p 9s 9s E E RD RD", 0),  # seven pairs
    ("1m 9m 1p 9p 1s 9s E S W N RD GD WD WD", 0),  # thirteen orphans
    ("1m 1m 1m 1m 2p 2p 2p 3s 3s 3s E E E S", 0),  # a kong is not a group
    ("8m 9m 1m 1p 2p 3p 4p 5p 6p E E E S S", 0),  # no wrapping
    ("9m 1p 2p 1s 2s 3s 4s 5s 6s E E E S S", 0),  # no chow across suits
    ("E S W 1p 2p 3p 4p 5p 6p 1s 1s 1s N N", 0),  # no honour chows
    ("RD GD WD 1p 2p 3p 4p 5p 6p 1s 1s 1s N N", 0),
    ("1m 1m 1m 2p 2p 2p 3s 3s 3s E E E N S", 0),  # no pair
    ("F1 F2 F3 1p 2p 3p 4p 5p 6p 1s 1s 1s N N", 0),
    ("N N", 3),  # wrong size
    ("1p 2p 3p N N", 4),
    ("", 4),
    ("N S", 4),
])
def test_losing_hands(codes, melds):
    assert not is_winning(hand(codes), melds)


def test_every_single_suit_hand_against_brute_force():
    groups = [(r, r, r) for r in range(9)] + [(r, r + 1, r + 2) for r in range(7)]
    winning = set()
    for four in combinations_with_replacement(groups, 4):
        base = [0] * 9
        for r in (r for g in four for r in g):
            base[r] += 1
        for pair in range(9):
            counts = base.copy()
            counts[pair] += 2
            if max(counts) <= 4:
                winning.add(tuple(counts))
    checked = 0
    for counts in product(range(5), repeat=8):
        last = 14 - sum(counts)
        if 0 <= last <= 4:
            counts = (*counts, last)
            tiles = [ALL_TILES[4 * r + c] for r, n in enumerate(counts) for c in range(n)]
            assert is_winning(tiles, 0) == (counts in winning), counts
            checked += 1
    assert checked == 118800
