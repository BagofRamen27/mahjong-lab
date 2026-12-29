"""What one player may see. Agents get this and nothing else."""

from __future__ import annotations

from dataclasses import dataclass

from .engine import legal_actions
from .state import GameState


@dataclass(frozen=True)
class Choice:
    """A legal action. `tiles` are the player's own tiles that it discards or melds."""

    kind: str
    tiles: tuple[str, ...]


@dataclass(frozen=True)
class SeenMeld:
    kind: str
    tiles: tuple[str, ...]
    claimed_tile: str
    claimed_from: int


@dataclass(frozen=True)
class SeenPlayer:
    concealed_count: int
    melds: tuple[SeenMeld, ...]
    flowers: tuple[str, ...]


@dataclass(frozen=True)
class Observation:
    """Tiles appear as codes such as "5m", never as physical IDs.

    In a claim window `active_seat` is the discarder and the last discard is the one on
    offer. Nothing here reveals whether other players are also claiming it.
    """

    seat: int
    dealer: int
    active_seat: int
    phase: str
    decision: int
    hand: tuple[str, ...]
    drawn: str | None
    players: tuple[SeenPlayer, ...]
    discards: tuple[tuple[int, str], ...]
    wall_count: int
    choices: tuple[Choice, ...]


def observe(state: GameState, seat: int) -> Observation:
    """Build a seat's view. `choices` match `legal_actions(state, seat)` by position."""
    return Observation(
        seat=seat,
        dealer=state.dealer,
        active_seat=state.active_seat,
        phase=state.phase.value,
        decision=state.decision,
        hand=tuple(map(str, state.players[seat].concealed)),
        drawn=str(state.drawn) if state.drawn and seat == state.active_seat else None,
        players=tuple(
            SeenPlayer(
                concealed_count=len(p.concealed),
                melds=tuple(
                    SeenMeld(
                        m.kind.value, tuple(map(str, m.tiles)), str(m.claimed_tile), m.claimed_from
                    )
                    for m in p.melds
                ),
                flowers=tuple(map(str, p.flowers)),
            )
            for p in state.players
        ),
        discards=tuple((d.seat, str(d.tile)) for d in state.discards),
        wall_count=len(state.wall),
        choices=tuple(
            Choice(a.kind.value, tuple(map(str, a.tiles))) for a in legal_actions(state, seat)
        ),
    )
