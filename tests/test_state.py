from dataclasses import replace

import pytest

from mahjongbench.state import (
    Discard, Meld, MeldKind, Phase, break_wall, deal, finish_setup, start_hand, step_setup,
    take_replacement,
)
from mahjongbench.tiles import ALL_TILES, shuffled_tiles

FLOWERS = tuple(t for t in ALL_TILES if t.type.is_flower)
PLAIN = tuple(t for t in ALL_TILES if not t.type.is_flower)


def tiles(code, count):
    return tuple(t for t in ALL_TILES if str(t) == code)[:count]


def physical(draw_order, dealer, dice):
    """Lay out the square wall so that breaking it gives this draw order."""
    index = {t: i for i, t in enumerate(break_wall(ALL_TILES, dealer, dice))}
    return tuple(draw_order[index[t]] for t in ALL_TILES)


def test_break_matches_guide_diagram():
    # Guide page 2: 4 + 3 = 7 lands on the side opposite the dealer; stack 8 is taken first.
    # Seat 2's side is third clockwise from seat 0 (0, 3, 2, 1), so it starts at stack 36.
    assert break_wall(ALL_TILES, 0, (4, 3))[0] == ALL_TILES[2 * (36 + 7)]


@pytest.mark.parametrize("dealer, dice, side, skipped", [
    (0, (1, 1), 1, 2),  # 2: the player after the dealer
    (0, (1, 3), 3, 4),  # 4: the player before the dealer
    (2, (2, 3), 2, 5),  # 5: back to the dealer
    (3, (6, 6), 2, 12),
])
def test_break_side_and_stack(dealer, dice, side, skipped):
    start = {0: 0, 3: 18, 2: 36, 1: 54}[side]
    wall = break_wall(ALL_TILES, dealer, dice)
    assert wall[0] == ALL_TILES[2 * (start + skipped)]
    assert wall[-1] == ALL_TILES[2 * (start + skipped) - 1]
    assert sorted(wall) == list(ALL_TILES)


@pytest.mark.parametrize("bad", [(0, 3), (7, 1), (3,), (True, 2)])
def test_invalid_dice(bad):
    with pytest.raises(ValueError):
        break_wall(ALL_TILES, 0, bad)


@pytest.mark.parametrize("dealer", range(4))
def test_deal_order_and_sizes(dealer):
    order = shuffled_tiles(7)
    s = deal(physical(order, dealer, (2, 5)), dealer, (2, 5))
    for i in range(4):
        expected = [*order[4 * i :][:4], *order[16 + 4 * i :][:4], *order[32 + 4 * i :][:4], order[48 + i]]
        if i == 0:
            expected.append(order[52])  # the dealer takes the 1st and 5th remaining tiles
        assert s.players[(dealer + i) % 4].concealed == tuple(sorted(expected))
    assert s.wall == order[53:]


def test_fresh_hands_are_deterministic_and_clean():
    dealers = set()
    for seed in range(500):
        s = start_hand(seed)
        dealers.add(s.dealer)
        assert s == start_hand(seed)
        assert s.phase is Phase.OPENING_TURN and s.active_seat == s.dealer
        assert not any(t.type.is_flower for p in s.players for t in p.concealed)
        flowers = sum(len(p.flowers) for p in s.players)
        assert len(s.wall) == 144 - 53 - flowers
        # Replacements come from the back, so whole stacks at the live end are untouched.
        intact = 91 - flowers - flowers % 2
        assert s.wall[:intact] == break_wall(shuffled_tiles(seed), s.dealer, s.dice)[53:][:intact]
    assert dealers == {0, 1, 2, 3}


def test_setup_golden():
    # Recorded seeds must keep reproducing the same dealer and dice across Python versions.
    s = start_hand(42)
    assert (s.dealer, s.dice) == (0, (5, 3))


def test_replacement_takes_top_then_bottom_of_last_stack():
    wall, taken = ALL_TILES[:6], []
    while wall:
        tile, wall = take_replacement(wall, len(taken))
        taken.append(tile.id)
    assert taken == [4, 5, 2, 3, 0, 1]


def test_replacement_takes_the_only_tile_left():
    assert take_replacement(ALL_TILES[:1], 0) == (ALL_TILES[0], ())


def test_consecutive_flowers_are_cleared_before_the_next_seat():
    # Seat 1 deals. It gets F1 and seat 2 gets F2; the first replacement is F3.
    # F4-F8 stay in the middle of the wall.
    f, rest = FLOWERS, list(PLAIN)
    back = [f[2], rest.pop(), rest.pop(), rest.pop()]
    order = [f[0], *rest[:3], f[1], *rest[3:60], *f[3:], *rest[60:], back[2], back[3], back[0], back[1]]
    s = finish_setup(deal(physical(tuple(order), 1, (3, 3)), 1, (3, 3)))
    assert [p.flowers for p in s.players] == [(), (f[0], f[2]), (f[1],), ()]
    assert back[1] in s.players[1].concealed
    assert back[2] in s.players[2].concealed
    assert s.wall[-1] == back[3]


def test_finished_setup_cannot_step():
    with pytest.raises(ValueError):
        step_setup(start_hand(1))


def test_lost_or_duplicated_tiles_are_rejected():
    s = start_hand(1)
    for wall in (s.wall[1:], (s.wall[1], *s.wall[1:])):
        with pytest.raises(ValueError, match="conservation"):
            replace(s, wall=wall)
    with pytest.raises(ValueError, match="conservation"):
        replace(s, discards=(Discard(0, s.players[0].concealed[0]),))


def test_wrong_hand_size_is_rejected():
    s = start_hand(1)
    p = replace(s.players[0], concealed=(*s.players[0].concealed, s.wall[0]))
    with pytest.raises(ValueError, match="hand size"):
        replace(s, wall=s.wall[1:], players=(p, *s.players[1:]))


def test_concealed_flowers_are_rejected_after_setup():
    dealt = deal(physical(FLOWERS + PLAIN, 0, (6, 6)), 0, (6, 6))
    with pytest.raises(ValueError, match="flowers"):
        replace(dealt, phase=Phase.OPENING_TURN)


def test_valid_melds():
    chow = tiles("1s", 1) + tiles("2s", 1) + tiles("3s", 1)
    Meld(MeldKind.CHOW, chow, chow[1], 3)
    Meld(MeldKind.PUNG, tiles("RD", 3), tiles("RD", 1)[0], 2)


@pytest.mark.parametrize("kind, meld_tiles", [
    (MeldKind.CHOW, tiles("E", 1) + tiles("S", 1) + tiles("W", 1)),
    (MeldKind.CHOW, tiles("9m", 1) + tiles("1p", 1) + tiles("2p", 1)),
    (MeldKind.CHOW, tiles("1m", 1) + tiles("2m", 1) + tiles("4m", 1)),
    (MeldKind.PUNG, tiles("1m", 2) + tiles("1p", 1)),
    (MeldKind.PUNG, tiles("1m", 1) * 3),
    (MeldKind.PUNG, tiles("1m", 4)),  # kongs are out of scope
    (MeldKind.CHOW, tiles("F1", 1) + tiles("F2", 1) + tiles("F3", 1)),
])
def test_invalid_melds(kind, meld_tiles):
    with pytest.raises(ValueError):
        Meld(kind, meld_tiles, meld_tiles[0], 1)


def test_meld_needs_its_claimed_tile_and_source():
    pung = tiles("1m", 3)
    with pytest.raises(ValueError):
        Meld(MeldKind.PUNG, pung, tiles("1m", 4)[3], 1)
    with pytest.raises(ValueError):
        Meld(MeldKind.PUNG, pung, pung[0], 4)
