import random
from dataclasses import fields, is_dataclass, replace

import pytest

from mahjongbench.engine import apply_action, legal_actions, pending_seats
from mahjongbench.observation import observe
from mahjongbench.state import Phase, start_hand


def states(seed):
    """Every state of a random hand that waits for a decision."""
    rng = random.Random(seed)
    state = start_hand(seed)
    while pending := pending_seats(state):
        yield state
        state = apply_action(state, rng.choice(legal_actions(state, rng.choice(pending))))


def hide_differently(state, seat, rng):
    """Reshuffle everything the seat cannot see: opponents' tiles and the wall."""
    others = [s for s in range(4) if s != seat]
    # A drawn tile is tied to its hand, so forget it; the seat must not see it anyway.
    if state.active_seat != seat:
        state = replace(state, drawn=None)
    hidden = [t for s in others for t in state.players[s].concealed]
    # Concealed hands hold no flowers, so only ordinary wall tiles can be swapped in.
    slots = [i for i, t in enumerate(state.wall) if not t.type.is_flower]
    pool = hidden + [state.wall[i] for i in slots]
    rng.shuffle(pool)
    players = list(state.players)
    for s in others:
        n = len(players[s].concealed)
        players[s] = replace(players[s], concealed=tuple(sorted(pool[:n])))
        pool = pool[n:]
    wall = list(state.wall)
    for i, t in zip(slots, pool):
        wall[i] = t
    return replace(state, players=tuple(players), wall=tuple(wall), responses=())


def test_observation_does_not_depend_on_hidden_tiles():
    rng, changed = random.Random(0), 0
    for seed in range(8):
        for state in states(seed):
            for seat in range(4):
                other = hide_differently(state, seat, rng)
                changed += other != state
                # A seat that has answered may answer again once responses are cleared.
                clean = replace(state, responses=())
                assert observe(other, seat) == observe(clean, seat)
    assert changed > 1000


def test_observation_does_not_reveal_other_claims():
    found = 0
    for seed in range(60):
        for state in states(seed):
            if state.phase is Phase.CLAIM_WINDOW and len(pending_seats(state)) > 1:
                first, second = pending_seats(state)[:2]
                for action in legal_actions(state, first):
                    assert observe(apply_action(state, action), second) == observe(state, second)
                    found += 1
    assert found


def leaves(value):
    if is_dataclass(value):
        value = [getattr(value, f.name) for f in fields(value)]
    if isinstance(value, (tuple, list)):
        for v in value:
            yield from leaves(v)
    else:
        yield value


def test_observation_is_plain_and_immutable():
    state = start_hand(5)
    view = observe(state, state.dealer)
    # Only text and small numbers: no engine objects that lead back to the private state.
    assert {type(v) for v in leaves(view)} <= {str, int, type(None)}
    assert not {"seed", "dice", "wall"} & {f.name for f in fields(view)}
    with pytest.raises(AttributeError):
        view.seat = 1


def test_choices_match_legal_actions():
    for state in states(3):
        for seat in range(4):
            actions = legal_actions(state, seat)
            choices = observe(state, seat).choices
            assert [(c.kind, c.tiles) for c in choices] == [
                (a.kind.value, tuple(map(str, a.tiles))) for a in actions
            ]


def test_only_the_player_sees_the_drawn_tile():
    state = next(s for s in states(1) if s.drawn)
    seen = [observe(state, seat).drawn for seat in range(4)]
    assert seen.pop(state.active_seat) == str(state.drawn)
    assert seen == [None] * 3
