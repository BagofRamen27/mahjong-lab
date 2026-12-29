import json
from collections import Counter

import pytest

from mahjongbench.tiles import ALL_TILES, TILE_TYPES, Suit, Tile, seeded_rng, shuffled_tiles


def test_inventory():
    assert len(TILE_TYPES) == len({t.code for t in TILE_TYPES}) == 42
    assert len(ALL_TILES) == 144
    counts = Counter(t.type for t in ALL_TILES)
    assert set(counts) == set(TILE_TYPES)
    assert all(n == (1 if t.suit is Suit.FLOWER else 4) for t, n in counts.items())
    assert Counter(t.type.suit for t in ALL_TILES) == {
        Suit.CHARACTERS: 36, Suit.DOTS: 36, Suit.BAMBOO: 36,
        Suit.WIND: 16, Suit.DRAGON: 12, Suit.FLOWER: 8,
    }


def test_tile_ids_survive_json():
    assert tuple(Tile(i) for i in json.loads(json.dumps([t.id for t in ALL_TILES]))) == ALL_TILES


@pytest.mark.parametrize("bad", [-1, 144, True, "3", 1.0])
def test_invalid_tile_id(bad):
    with pytest.raises(ValueError):
        Tile(bad)


def test_shuffle_is_a_seeded_permutation():
    assert shuffled_tiles(42) == shuffled_tiles(42) != shuffled_tiles(43)
    assert sorted(shuffled_tiles(42)) == list(ALL_TILES)


def test_shuffle_golden():
    # Recorded seeds must keep reproducing the same shuffle across Python versions.
    assert [t.id for t in shuffled_tiles(42)[:8]] == [117, 131, 17, 40, 104, 30, 61, 126]


def test_streams_are_independent():
    assert seeded_rng(1, "tiles").random() != seeded_rng(1, "bot:0").random()


@pytest.mark.parametrize("bad", [None, "1", 1.0, True])
def test_seed_must_be_explicit_int(bad):
    with pytest.raises(TypeError):
        shuffled_tiles(bad)
