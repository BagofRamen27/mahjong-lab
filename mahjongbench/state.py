"""Immutable private engine state and hand setup, up to the dealer's opening turn.

Rules: MAHJONG_GENERAL_BASIC.md. Everything here is privileged: agents must only ever
get a redacted observation.
"""

from __future__ import annotations

from dataclasses import dataclass, replace
from enum import Enum

from .tiles import ALL_TILES, Suit, Tile, seeded_rng, shuffled_tiles

RULESET = "MAHJONG_GENERAL_BASIC"
STACKS_PER_SIDE = 18


class Phase(Enum):
    SETUP = "setup"
    OPENING_TURN = "opening_turn"


class MeldKind(Enum):
    CHOW = "chow"
    PUNG = "pung"


@dataclass(frozen=True)
class Meld:
    """An exposed group. Melds are only ever formed by claiming a discard."""

    kind: MeldKind
    tiles: tuple[Tile, ...]
    claimed_tile: Tile
    claimed_from: int

    def __post_init__(self) -> None:
        types = [t.type for t in self.tiles]
        if len(set(self.tiles)) != 3 or len(types) != 3:
            raise ValueError("a meld is three different physical tiles")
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
            raise ValueError("pung must be identical tiles")
        if self.claimed_tile not in self.tiles or self.claimed_from not in range(4):
            raise ValueError("a meld needs its claimed tile and source seat")


@dataclass(frozen=True)
class Player:
    concealed: tuple[Tile, ...]
    melds: tuple[Meld, ...] = ()
    flowers: tuple[Tile, ...] = ()

    @property
    def hand_size(self) -> int:
        """Concealed and melded tiles, not counting exposed flowers."""
        return len(self.concealed) + 3 * len(self.melds)


@dataclass(frozen=True)
class Discard:
    seat: int
    tile: Tile


@dataclass(frozen=True)
class GameState:
    """One hand. Construction validates it, so no transition can yield a broken state.

    Seats run counterclockwise: seat + 1 plays after seat. `wall` starts at the live end.
    `discards` holds unclaimed discards, oldest first; a claimed tile moves to its meld.
    """

    wall: tuple[Tile, ...]
    players: tuple[Player, ...]
    dealer: int
    dice: tuple[int, int]
    active_seat: int
    phase: Phase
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
        for seat, p in enumerate(self.players):
            tiles += [*p.concealed, *p.flowers, *(t for m in p.melds for t in m.tiles)]
            if any(not t.type.is_flower for t in p.flowers):
                raise ValueError("only flowers can be exposed as flowers")
            if self.phase is not Phase.SETUP and any(t.type.is_flower for t in p.concealed):
                raise ValueError("concealed flowers must be replaced during setup")
            if p.hand_size != (14 if seat == self.dealer else 13):
                raise ValueError(f"seat {seat} has an invalid hand size: {p.hand_size}")
        if sorted(tiles) != list(ALL_TILES):
            raise ValueError("tile conservation violated: tiles lost or duplicated")


def break_wall(tiles: tuple[Tile, ...], dealer: int, dice: tuple[int, int]) -> tuple[Tile, ...]:
    """Return the tiles in draw order from the break.

    `tiles` lists the square wall clockwise from the right-hand end of seat 0's side,
    each stack top tile first. The dice total picks a side, counting counterclockwise
    with the dealer as 1, then the number of stacks to skip from that side's right.
    """
    if any(type(d) is not int or d not in range(1, 7) for d in dice) or len(dice) != 2:
        raise ValueError(f"dice must be two ints in 1..6, got {dice!r}")
    total = sum(dice)
    side = (dealer + total - 1) % 4
    # Clockwise, the sides come in the order 0, 3, 2, 1.
    first_stack = (-side % 4) * STACKS_PER_SIDE + total
    return tiles[2 * first_stack :] + tiles[: 2 * first_stack]


def deal(tiles: tuple[Tile, ...], dealer: int, dice: tuple[int, int]) -> GameState:
    """Break the wall and deal three passes of four each, one each, then the dealer's 14th."""
    wall = break_wall(tiles, dealer, dice)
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
        dice=dice,
        active_seat=dealer,
        phase=Phase.SETUP,
    )


def take_replacement(
    wall: tuple[Tile, ...], already_taken: int
) -> tuple[Tile, tuple[Tile, ...]]:
    """Take a tile from the back end: the last stack's top tile, then its bottom one."""
    at = len(wall) - (2 if already_taken % 2 == 0 and len(wall) > 1 else 1)
    return wall[at], wall[:at] + wall[at + 1 :]


def step_setup(state: GameState) -> GameState:
    """Replace one flower of the active seat, or pass on once that seat has none.

    Dealer first, each seat clearing every flower before the next: an owner-approved
    convention, because the guide gives no order.
    """
    if state.phase is not Phase.SETUP:
        raise ValueError("setup is already finished")
    seat = state.active_seat
    player = state.players[seat]
    flower = next((t for t in player.concealed if t.type.is_flower), None)
    if flower is None:
        next_seat = (seat + 1) % 4
        done = next_seat == state.dealer
        return replace(
            state, active_seat=next_seat, phase=Phase.OPENING_TURN if done else state.phase
        )
    taken, wall = take_replacement(state.wall, sum(len(p.flowers) for p in state.players))
    kept = [t for t in player.concealed if t != flower]
    updated = replace(
        player,
        concealed=tuple(sorted([*kept, taken])),
        flowers=(*player.flowers, flower),
    )
    players = (*state.players[:seat], updated, *state.players[seat + 1 :])
    return replace(state, wall=wall, players=players)


def finish_setup(state: GameState) -> GameState:
    while state.phase is Phase.SETUP:
        state = step_setup(state)
    return state


def start_hand(seed: int) -> GameState:
    """Set up a hand from a seed: shuffle, random dealer, dice, deal and flowers."""
    rng = seeded_rng(seed, "setup")
    dealer = rng.randrange(4)
    dice = (rng.randint(1, 6), rng.randint(1, 6))
    return finish_setup(deal(shuffled_tiles(seed), dealer, dice))
