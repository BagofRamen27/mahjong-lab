"""Legal actions and transitions: discards, draws, claims and the end of a hand."""

from __future__ import annotations

from dataclasses import replace

from .hands import is_winning
from .state import (
    Action, ActionKind, Discard, GameState, Meld, MeldKind, Outcome, Phase, Result,
    replace_flower,
)
from .tiles import Suit, Tile


class IllegalAction(ValueError):
    """The action is not legal in this state, which stays unchanged."""


def legal_actions(state: GameState, seat: int) -> tuple[Action, ...]:
    """List what a seat may do now; empty if it has nothing to decide.

    Copies of a tile type are interchangeable, so each choice of types is listed once,
    using the lowest tile IDs.
    """
    if type(seat) is not int or seat not in range(4):
        return ()
    if state.phase in (Phase.OPENING_TURN, Phase.DISCARD) and seat == state.active_seat:
        player = state.players[seat]
        first_copies = {t.type: t for t in reversed(player.concealed)}
        discards = tuple(
            Action(state.decision, seat, ActionKind.DISCARD, (t,))
            for t in sorted(first_copies.values())
        )
        # A claimant must discard after a meld, so winning needs a drawn tile.
        may_win = state.phase is Phase.OPENING_TURN or state.drawn is not None
        if may_win and is_winning(player.concealed, len(player.melds)):
            return (Action(state.decision, seat, ActionKind.WIN), *discards)
        return discards
    if state.phase is Phase.CLAIM_WINDOW and all(r.seat != seat for r in state.responses):
        claims = _claims(state, seat)
        if claims:
            return (*claims, Action(state.decision, seat, ActionKind.PASS))
    return ()


def pending_seats(state: GameState) -> tuple[int, ...]:
    """Seats that must act before the hand moves on. Claimants may answer in any order."""
    return tuple(seat for seat in range(4) if legal_actions(state, seat))


def apply_action(state: GameState, action: Action) -> GameState:
    """Apply one legal action, then every automatic step up to the next decision."""
    if not isinstance(action, Action) or action not in legal_actions(state, action.seat):
        raise IllegalAction(f"illegal action in decision {state.decision}: {action!r}")
    if action.kind is ActionKind.WIN and state.phase is not Phase.CLAIM_WINDOW:
        return _end(state, Result(Outcome.WIN_SELF_DRAW, action.seat, state.drawn))
    if action.kind is ActionKind.DISCARD:
        state = _discard(state, action)
    else:
        state = replace(state, responses=(*state.responses, action))
    if pending_seats(state):
        return state
    return _close_claim_window(state)


def _claims(state: GameState, seat: int) -> tuple[Action, ...]:
    discard = state.discards[-1]
    if seat == discard.seat:
        return ()
    player = state.players[seat]
    claims = []
    if is_winning((*player.concealed, discard.tile), len(player.melds)):
        claims.append(Action(state.decision, seat, ActionKind.WIN))
    # An empty wall means this is the last discard, which can only be claimed to win.
    if not state.wall:
        return tuple(claims)
    held: dict[tuple[Suit, int], list[Tile]] = {}
    for t in player.concealed:
        held.setdefault((t.type.suit, t.type.rank), []).append(t)

    suit, rank = discard.tile.type.suit, discard.tile.type.rank
    same = held.get((suit, rank), [])
    if len(same) >= 2:
        claims.append(Action(state.decision, seat, ActionKind.CLAIM_PUNG, tuple(same[:2])))
    if seat == (discard.seat + 1) % 4 and suit in (Suit.CHARACTERS, Suit.DOTS, Suit.BAMBOO):
        for a, b in ((-2, -1), (-1, 1), (1, 2)):
            low, high = held.get((suit, rank + a)), held.get((suit, rank + b))
            if low and high:
                claims.append(
                    Action(state.decision, seat, ActionKind.CLAIM_CHOW, (low[0], high[0]))
                )
    return tuple(claims)


def _discard(state: GameState, action: Action) -> GameState:
    (tile,) = action.tiles
    player = state.players[action.seat]
    kept = tuple(t for t in player.concealed if t != tile)
    return replace(
        state,
        players=state.with_player(action.seat, replace(player, concealed=kept)),
        discards=(*state.discards, Discard(action.seat, tile)),
        phase=Phase.CLAIM_WINDOW,
        decision=state.decision + 1,
        drawn=None,
    )


def _close_claim_window(state: GameState) -> GameState:
    discard = state.discards[-1]
    winners = [r.seat for r in state.responses if r.kind is ActionKind.WIN]
    if winners:
        winner = min(winners, key=lambda seat: (seat - discard.seat) % 4)
        player = state.players[winner]
        player = replace(player, concealed=tuple(sorted((*player.concealed, discard.tile))))
        return replace(
            state,
            players=state.with_player(winner, player),
            discards=state.discards[:-1],
            phase=Phase.END,
            responses=(),
            result=Result(Outcome.WIN_DISCARD, winner, discard.tile, discard.seat),
        )
    # Only one seat can hold the pair for a pung, and only the next seat can chow.
    for kind in (ActionKind.CLAIM_PUNG, ActionKind.CLAIM_CHOW):
        for response in state.responses:
            if response.kind is kind:
                return _meld(state, response)
    return _draw(state)


def _meld(state: GameState, claim: Action) -> GameState:
    discard = state.discards[-1]
    player = state.players[claim.seat]
    meld = Meld(
        kind=MeldKind.PUNG if claim.kind is ActionKind.CLAIM_PUNG else MeldKind.CHOW,
        tiles=tuple(sorted((*claim.tiles, discard.tile))),
        claimed_tile=discard.tile,
        claimed_from=discard.seat,
    )
    player = replace(
        player,
        concealed=tuple(t for t in player.concealed if t not in claim.tiles),
        melds=(*player.melds, meld),
    )
    return replace(
        state,
        players=state.with_player(claim.seat, player),
        discards=state.discards[:-1],
        active_seat=claim.seat,
        phase=Phase.DISCARD,
        decision=state.decision + 1,
        responses=(),
    )


def _end(state: GameState, result: Result) -> GameState:
    return replace(state, phase=Phase.END, responses=(), drawn=None, result=result)


def _draw(state: GameState) -> GameState:
    """The next seat draws from the live end and replaces flowers, or the hand ends."""
    if not state.wall:
        return _end(state, Result(Outcome.DRAW))
    seat = (state.active_seat + 1) % 4
    before = state.players[seat]
    drawn, wall = state.wall[0], state.wall[1:]
    player = replace(before, concealed=tuple(sorted((*before.concealed, drawn))))
    taken = state.flower_count
    while any(t.type.is_flower for t in player.concealed):
        player, wall = replace_flower(player, wall, taken)
        taken += 1
    new = [t for t in player.concealed if t not in before.concealed]
    return replace(
        state,
        wall=wall,
        players=state.with_player(seat, player),
        active_seat=seat,
        decision=state.decision + 1,
        responses=(),
        # Owner-approved: a flower with no replacement left ends the hand as a draw.
        **(
            {"phase": Phase.DISCARD, "drawn": new[0]}
            if new
            else {"phase": Phase.END, "result": Result(Outcome.DRAW)}
        ),
    )
