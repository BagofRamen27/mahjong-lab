from dataclasses import replace

import pytest

import mahjongbench.state as state_module
from mahjongbench.state import (
    Discard, HandStatus, Meld, MeldKind, Player, Wind, deal, start_hand, step_initial_flowers,
)
from mahjongbench.tiles import ALL_TILES, Tile, shuffled_wall


def tiles(code, count):
    return tuple(t for t in ALL_TILES if str(t) == code)[:count]


@pytest.mark.parametrize("dealer", range(4))
def test_deal_sizes_and_winds(dealer):
    s = deal(7, dealer)
    assert [len(s.players[(dealer + i) % 4].concealed) for i in range(4)] == [14, 13, 13, 13]
    assert len(s.wall) == 144 - 53
    assert [s.seat_wind((dealer + i) % 4) for i in range(4)] == list(Wind)


def test_deal_order_matches_rulebook():
    # MCR 2006, 3.5.7(5): the dealer ends with the 1st and 5th remaining tiles.
    wall, s = shuffled_wall(7), deal(7, dealer=2)
    assert s.players[2].concealed == tuple(
        sorted(wall[0:4] + wall[16:20] + wall[32:36] + (wall[48], wall[52]))
    )
    assert s.players[3].concealed == tuple(
        sorted(wall[4:8] + wall[20:24] + wall[36:40] + (wall[49],))
    )


def test_fresh_hands_are_deterministic_and_clean():
    for seed in range(500):
        dealer = seed % 4
        s = start_hand(seed, dealer)
        assert s == start_hand(seed, dealer)
        assert s.status is HandStatus.ACTIVE and s.active_seat == dealer
        assert not any(t.type.is_flower for p in s.players for t in p.concealed)
        assert len(s.wall) == 144 - 53 - sum(len(p.flowers) for p in s.players)
        # Flowers are replaced from the back; the front of the wall is untouched.
        assert s.wall == deal(seed, dealer).wall[: len(s.wall)]


def test_replacement_flower_is_replaced_before_next_seat(monkeypatch):
    f = [t for t in ALL_TILES if t.type.is_flower]
    plain = [t for t in ALL_TILES if not t.type.is_flower]
    # East is dealt F1 and South F2; from the back come F3 (another flower), then plain tiles.
    # F4-F8 stay near the front of the live wall.
    wall = [f[0], *plain[:3], f[1], *plain[3:]]
    wall[60:60] = f[3:]
    wall.append(f[2])
    monkeypatch.setattr(state_module, "shuffled_wall", lambda seed: tuple(wall))
    s = start_hand(0)
    assert [p.flowers for p in s.players] == [(f[0], f[2]), (f[1],), (), ()]
    assert wall[-2] in s.players[0].concealed
    assert wall[-3] in s.players[1].concealed


def test_finished_flower_phase_cannot_step():
    with pytest.raises(ValueError):
        step_initial_flowers(start_hand(1))


def test_lost_or_duplicated_tiles_are_rejected():
    s = start_hand(1)
    with pytest.raises(ValueError, match="conservation"):
        replace(s, wall=s.wall[1:])
    with pytest.raises(ValueError, match="conservation"):
        replace(s, wall=(s.wall[1], *s.wall[1:]))
    with pytest.raises(ValueError, match="conservation"):
        replace(s, discards=(Discard(0, s.players[0].concealed[0]),))


def test_wrong_hand_size_is_rejected():
    s = start_hand(1)
    p1 = replace(s.players[1], concealed=(*s.players[1].concealed, s.wall[0]))
    with pytest.raises(ValueError, match="hand sizes"):
        replace(s, wall=s.wall[1:], players=(s.players[0], p1, *s.players[2:]))


def test_kong_physical_vs_effective_size():
    kong = Meld(MeldKind.CONCEALED_KONG, tiles("5m", 4))
    p = Player(concealed=tuple(ALL_TILES[40:50]), melds=(kong,))
    assert (p.physical_size, p.effective_size) == (14, 13)


def test_valid_melds():
    chow = tiles("1s", 1) + tiles("2s", 1) + tiles("3s", 1)
    Meld(MeldKind.CHOW, chow, chow[1], 3)
    Meld(MeldKind.PUNG, tiles("RD", 3), tiles("RD", 1)[0], 2)


@pytest.mark.parametrize("kind, meld_tiles", [
    (MeldKind.CHOW, tiles("E", 1) + tiles("S", 1) + tiles("W", 1)),
    (MeldKind.CHOW, tiles("9m", 1) + tiles("1p", 1) + tiles("2p", 1)),
    (MeldKind.CHOW, tiles("1m", 1) + tiles("2m", 1) + tiles("4m", 1)),
    (MeldKind.PUNG, tiles("1m", 2) + tiles("1p", 1)),
    (MeldKind.PUNG, tiles("1m", 4)),
    (MeldKind.ADDED_KONG, tiles("1m", 3)),
    (MeldKind.CHOW, tiles("F1", 1) + tiles("F2", 1) + tiles("F3", 1)),
])
def test_invalid_meld_shapes(kind, meld_tiles):
    with pytest.raises(ValueError):
        Meld(kind, meld_tiles, meld_tiles[0], 1)


def test_meld_claim_details_are_required():
    with pytest.raises(ValueError):
        Meld(MeldKind.PUNG, tiles("1m", 3))
    with pytest.raises(ValueError):
        Meld(MeldKind.CONCEALED_KONG, tiles("1m", 4), Tile(0), 1)
