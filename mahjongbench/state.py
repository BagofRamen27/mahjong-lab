"""Immutable private engine state, the deal and initial flower replacement.

Everything here is privileged: agents must only ever get a redacted observation.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum, IntEnum

from .tiles import ALL_TILES, Suit, Tile, shuffled_wall


class Wind(IntEnum):
    EAST = 0
    SOUTH = 1
    WEST = 2
    NORTH = 3


class HandStatus(Enum):
    INITIAL_FLOWERS = "initial_flowers"
    ACTIVE = "active"
    WON = "won"
    DRAWN = "drawn"


class MeldKind(Enum):
    CHOW = "chow"
    PUNG = "pung"
    CLAIMED_KONG = "claimed_kong"
    ADDED_KONG = "added_kong"
    CONCEALED_KONG = "concealed_kong"


@dataclass(frozen=True)
class Meld:
    kind: MeldKind
    tiles: tuple[Tile, ...]
    claimed_tile: Tile | None = None
    claimed_from: int | None = None

    def __post_init__(self) -> None:
        types = [t.type for t in self.tiles]
        if len(types) != (3 if self.kind in (MeldKind.CHOW, MeldKind.PUNG) else 4):
            raise ValueError(f"wrong tile count for {self.kind.value}")
        if any(t.is_flower for t in types):
            raise ValueError("flowers cannot be melded")
        if self.kind is MeldKind.CHOW:
            low = min(t.rank for t in types)
            if (
                len({t.suit for t in types}) != 1
                or types[0].suit in (Suit.WIND, Suit.DRAGON)
                or sorted(t.rank for t in types) != [low, low + 1, low + 2]
            ):
                raise ValueError("chow must be three consecutive tiles of one suit")
        elif len(set(types)) != 1:
            raise ValueError(f"{self.kind.value} must be identical tiles")
        if self.kind is MeldKind.CONCEALED_KONG:
            if self.claimed_tile is not None or self.claimed_from is not None:
                raise ValueError("a concealed kong has no claimed tile")
        elif self.claimed_tile not in self.tiles or self.claimed_from not in range(4):
            raise ValueError("an exposed meld needs its claimed tile and source seat")


@dataclass(frozen=True)
class Player:
    concealed: tuple[Tile, ...]
    melds: tuple[Meld, ...] = ()
    flowers: tuple[Tile, ...] = ()

    @property
    def physical_size(self) -> int:
        """Tiles held, excluding exposed flowers. Each kong adds one over the effective size."""
        return len(self.concealed) + sum(len(m.tiles) for m in self.melds)

    @property
    def effective_size(self) -> int:
        """Size with every meld, kongs included, counted as three tiles."""
        return len(self.concealed) + 3 * len(self.melds)


@dataclass(frozen=True)
class Discard:
    seat: int
    tile: Tile


@dataclass(frozen=True)
class GameState:
    """One hand. Construction validates it, so no transition can yield a broken state.

    `discards` holds unclaimed discards, oldest first; a claimed tile moves to its meld.
    """

    wall: tuple[Tile, ...]
    players: tuple[Player, ...]
    dealer: int
    prevailing_wind: Wind
    active_seat: int
    status: HandStatus
    discards: tuple[Discard, ...] = ()

    def __post_init__(self) -> None:
        if len(self.players) != 4:
            raise ValueError("a hand needs four players")
        if any(
            type(s) is not int or s not in range(4)
            for s in (self.dealer, self.active_seat, *(d.seat for d in self.discards))
        ):
            raise ValueError("seats must be ints in 0..3")

        tiles = [*self.wall, *(d.tile for d in self.discards)]
        for p in self.players:
            tiles += [*p.concealed, *p.flowers, *(t for m in p.melds for t in m.tiles)]
            if any(not t.type.is_flower for t in p.flowers):
                raise ValueError("only flowers can be exposed as flowers")
        if sorted(tiles) != list(ALL_TILES):
            raise ValueError("tile conservation violated: tiles lost or duplicated")

        sizes = sorted(p.effective_size for p in self.players)
        if sizes[:3] != [13, 13, 13] or sizes[3] not in (13, 14):
            raise ValueError(f"invalid effective hand sizes: {sizes}")

    def seat_wind(self, seat: int) -> Wind:
        return Wind((seat - self.dealer) % 4)


def deal(seed: int, dealer: int = 0, prevailing_wind: Wind = Wind.EAST) -> GameState:
    """Deal three blocks of four each, then one tile each, then the dealer's 14th."""
    wall = shuffled_wall(seed)
    hands: list[list[Tile]] = [[], [], [], []]
    at = 0
    for size in (4, 4, 4, 1):
        for offset in range(4):
            hands[(dealer + offset) % 4] += wall[at : at + size]
            at += size
    hands[dealer].append(wall[at])
    return GameState(
        wall=wall[at + 1 :],
        players=tuple(Player(tuple(sorted(h))) for h in hands),
        dealer=dealer,
        prevailing_wind=prevailing_wind,
        active_seat=dealer,
        status=HandStatus.INITIAL_FLOWERS,
    )


def step_initial_flowers(state: GameState) -> GameState:
    """Replace one flower of the active seat, or pass on once that seat has none.

    Seat order is MCR 2006, 3.5.7(6). Clearing replacement flowers before the next seat
    acts is an assumption; see MAHJONG_RULES.md.
    """
    if state.status is not HandStatus.INITIAL_FLOWERS:
        raise ValueError("initial flower replacement is already finished")
    seat = state.active_seat
    player = state.players[seat]
    flower = next((t for t in player.concealed if t.type.is_flower), None)
    if flower is None:
        next_seat = (seat + 1) % 4
        done = next_seat == state.dealer
        return replace(
            state,
            active_seat=next_seat,
            status=HandStatus.ACTIVE if done else state.status,
        )
    kept = [t for t in player.concealed if t != flower]
    updated = replace(
        player,
        concealed=tuple(sorted([*kept, state.wall[-1]])),
        flowers=(*player.flowers, flower),
    )
    players = (*state.players[:seat], updated, *state.players[seat + 1 :])
    return replace(state, wall=state.wall[:-1], players=players)


def start_hand(seed: int, dealer: int = 0, prevailing_wind: Wind = Wind.EAST) -> GameState:
    """Deal and resolve initial flowers; the dealer is then ready to act on 14 tiles."""
    state = deal(seed, dealer, prevailing_wind)
    while state.status is HandStatus.INITIAL_FLOWERS:
        state = step_initial_flowers(state)
    return state
