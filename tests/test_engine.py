from dataclasses import replace
from itertools import permutations

import pytest

from mahjongbench.engine import IllegalAction, apply_action, legal_actions, pending_seats
from mahjongbench.hands import is_winning
from mahjongbench.state import ActionKind, Discard, GameState, MeldKind, Outcome, Phase, Player, Result, start_hand
from mahjongbench.tiles import ALL_TILES, Suit, seeded_rng

DISCARD, PUNG, CHOW, WIN, PASS = (
    ActionKind.DISCARD, ActionKind.CLAIM_PUNG, ActionKind.CLAIM_CHOW, ActionKind.WIN,
    ActionKind.PASS,
)
# Thirteen tiles that win on E, and on 5m as a pair or a chow.
WAIT_E = "1m 1m 1m 2m 3m 4m 7m 8m 9m W W W E"
WAIT_5M_PAIR = "1m 1m 1m 7m 8m 9m W W W N N N 5m"
WAIT_5M_CHOW = "4m 6m S S S RD RD RD GD GD GD WD WD"


def table(hands, front="", back="", drained=False):
    """Seat 0 is about to discard. Hands and wall ends are given as tile codes.

    Hands are padded with dots and bamboo, so discards in characters or honours can only
    be claimed by the hands under test. Unlisted flowers are already exposed at seat 0.
    `drained` moves the rest of the wall to old discards.
    """
    pool = list(ALL_TILES)

    def take(codes):
        out = []
        for code in codes.split():
            tile = next(t for t in pool if str(t) == code)
            pool.remove(tile)
            out.append(tile)
        return out

    held = [take(hands.get(seat, "")) for seat in range(4)]
    front, back = take(front), take(back)
    flowers = [t for t in pool if t.type.is_flower]
    pool = [t for t in pool if not t.type.is_flower]
    # Spread the padding out so that it never leaves a hand close to winning.
    padding = sorted(
        (t for t in pool if t.type.suit in (Suit.DOTS, Suit.BAMBOO)),
        key=lambda t: (t.id % 4, t.type.rank % 3, t),
    )
    for seat, hand in enumerate(held):
        while len(hand) < (14 if seat == 0 else 13):
            pool.remove(padding[0])
            hand.append(padding.pop(0))
    return GameState(
        wall=tuple(front + ([] if drained else pool) + back),
        players=tuple(
            Player(tuple(sorted(h)), flowers=tuple(flowers) if seat == 0 else ())
            for seat, h in enumerate(held)
        ),
        dealer=0,
        dice=(1, 1),
        active_seat=0,
        phase=Phase.DISCARD,
        discards=tuple(Discard(3, t) for t in pool) if drained else (),
    )


def act(state, seat, kind, codes=""):
    """Apply the seat's legal action with this kind and these tile codes."""
    matches = [
        a for a in legal_actions(state, seat)
        if a.kind is kind and [str(t) for t in a.tiles] == codes.split()
    ]
    assert len(matches) == 1, legal_actions(state, seat)
    return apply_action(state, matches[0])


def kinds(state, seat):
    return [a.kind for a in legal_actions(state, seat)]


def test_dealer_discards_first_without_drawing():
    s = start_hand(3)
    assert pending_seats(s) == (s.dealer,)
    assert set(kinds(s, s.dealer)) == {DISCARD}
    after = apply_action(s, legal_actions(s, s.dealer)[0])
    assert after.players[s.dealer].hand_size == 13
    assert after.discards[0].seat == s.dealer


def test_unclaimed_discard_passes_the_turn_counterclockwise():
    s = table({0: "E"}, front="W N S")
    s = act(s, 0, DISCARD, "E")
    for seat, code in ((1, "W"), (2, "N"), (3, "S")):
        assert (s.phase, s.active_seat) == (Phase.DISCARD, seat)
        assert s.players[seat].hand_size == 14
        s = act(s, seat, DISCARD, code)
    assert s.active_seat == 0
    assert [(d.seat, str(d.tile)) for d in s.discards] == [(0, "E"), (1, "W"), (2, "N"), (3, "S")]


@pytest.mark.parametrize("claimant", [1, 2, 3])
def test_any_other_seat_can_pung_and_then_discards_without_drawing(claimant):
    s = table({0: "E", claimant: "E E W"})
    wall = s.wall
    s = act(s, 0, DISCARD, "E")
    assert pending_seats(s) == (claimant,)
    s = act(s, claimant, PUNG, "E E")
    assert (s.phase, s.active_seat, s.wall, s.discards) == (Phase.DISCARD, claimant, wall, ())
    meld = s.players[claimant].melds[0]
    assert (meld.kind, meld.claimed_from) == (MeldKind.PUNG, 0)
    assert len(s.players[claimant].concealed) == 11
    s = act(s, claimant, DISCARD, "W")
    assert s.active_seat == (claimant + 1) % 4 and len(s.wall) == len(wall) - 1


def test_pung_needs_two_matching_tiles():
    s = act(table({0: "E", 1: "E"}, front="W"), 0, DISCARD, "E")
    assert s.active_seat == 1 and s.phase is Phase.DISCARD


def test_only_the_next_seat_can_chow():
    s = act(table({0: "5m", 1: "3m 4m 6m 7m", 2: "4m 6m", 3: "4m 6m"}), 0, DISCARD, "5m")
    assert pending_seats(s) == (1,)
    options = [[str(t) for t in a.tiles] for a in legal_actions(s, 1) if a.kind is CHOW]
    assert options == [["3m", "4m"], ["4m", "6m"], ["6m", "7m"]]
    s = act(s, 1, CHOW, "4m 6m")
    assert [str(t) for t in s.players[1].melds[0].tiles] == ["4m", "5m", "6m"]
    assert s.phase is Phase.DISCARD and s.active_seat == 1


@pytest.mark.parametrize("discard, hand", [
    ("9m", "1p 2p"), ("1m", "9m 2m"), ("5m", "4p 6p"), ("5m", "4m 6p"), ("E", "S W"), ("RD", "GD WD"),
])
def test_chow_is_three_ranks_in_one_numbered_suit(discard, hand):
    s = act(table({0: discard, 1: hand}), 0, DISCARD, discard)
    assert s.phase is Phase.DISCARD  # nobody could claim, so seat 1 has drawn


def test_pung_beats_chow_whoever_answers_first():
    s = act(table({0: "5m", 1: "4m 6m", 3: "5m 5m"}), 0, DISCARD, "5m")
    results = set()
    for order in permutations([(1, CHOW, "4m 6m"), (3, PUNG, "5m 5m")]):
        t = s
        for claim in order:
            assert t.phase is Phase.CLAIM_WINDOW
            t = act(t, *claim)
        results.add(t)
    assert len(results) == 1
    (t,) = results
    assert t.active_seat == 3 and t.players[3].melds and not t.players[1].melds


def test_chow_wins_if_the_pung_is_passed():
    s = act(table({0: "5m", 1: "4m 6m", 3: "5m 5m"}), 0, DISCARD, "5m")
    s = act(act(s, 3, PASS), 1, CHOW, "4m 6m")
    assert s.active_seat == 1 and s.players[1].melds


def test_one_answer_does_not_change_what_others_can_do():
    s = act(table({0: "5m", 1: "4m 6m", 3: "5m 5m"}), 0, DISCARD, "5m")
    assert legal_actions(act(s, 3, PUNG, "5m 5m"), 1) == legal_actions(s, 1)


def test_passed_and_older_discards_cannot_be_claimed():
    s = act(table({0: "E", 2: "E E"}, front="W"), 0, DISCARD, "E")
    claim = legal_actions(s, 2)[0]
    s = act(s, 2, PASS)
    assert s.active_seat == 1
    with pytest.raises(IllegalAction):
        apply_action(s, claim)
    s = act(s, 1, DISCARD, "W")
    assert legal_actions(s, 2) and all(a.kind is DISCARD for a in legal_actions(s, 2))


def test_same_type_can_be_discarded_after_a_claim():
    s = act(table({0: "E", 1: "E E E"}), 0, DISCARD, "E")
    s = act(s, 1, PUNG, "E E")
    s = act(s, 1, DISCARD, "E")
    assert str(s.discards[-1].tile) == "E"


def test_drawn_flowers_are_replaced_from_the_back():
    # Six flowers are out, so the last stack is whole: its top tile F2 comes first, then W.
    s = act(table({0: "E"}, front="F1", back="F2 W"), 0, DISCARD, "E")
    assert [str(t) for t in s.players[1].flowers] == ["F1", "F2"]
    assert "W" in [str(t) for t in s.players[1].concealed]
    assert s.phase is Phase.DISCARD


def test_last_discard_cannot_be_melded_and_ends_the_hand():
    s = act(table({0: "E", 2: "W W", 3: "W"}, front="W", drained=True), 0, DISCARD, "E")
    assert s.wall == () and s.active_seat == 1
    s = act(s, 1, DISCARD, "W")
    assert s.phase is Phase.END and s.result == Result(Outcome.DRAW)
    assert all(p.hand_size == 13 for p in s.players)


def test_second_to_last_discard_can_be_melded():
    s = act(table({0: "E", 2: "W W"}, front="W N", drained=True), 0, DISCARD, "E")
    s = act(s, 1, DISCARD, "W")
    assert PUNG in kinds(s, 2)


def test_flower_without_replacement_ends_the_hand():
    s = act(table({0: "E"}, front="F8", drained=True), 0, DISCARD, "E")
    assert s.phase is Phase.END and s.result == Result(Outcome.DRAW)
    assert [str(t) for t in s.players[1].flowers] == ["F8"]


def won(state, outcome, winner, tile, discarder=None):
    """Check the result, and that nobody can act any more."""
    r = state.result
    assert state.phase is Phase.END
    assert (r.outcome, r.winner, r.discarder) == (outcome, winner, discarder)
    assert (None if r.winning_tile is None else str(r.winning_tile)) == tile
    assert [p.hand_size for p in state.players] == [14 if s == winner else 13 for s in range(4)]
    assert pending_seats(state) == ()
    return True


def test_dealer_can_win_on_the_opening_hand():
    s = replace(table({0: WAIT_E + " E"}), phase=Phase.OPENING_TURN)
    assert kinds(s, 0)[0] is WIN
    assert won(act(s, 0, WIN), Outcome.WIN_SELF_DRAW, 0, None)


def test_self_draw_win():
    s = act(table({0: "S", 1: WAIT_E}, front="E"), 0, DISCARD, "S")
    assert won(act(s, 1, WIN), Outcome.WIN_SELF_DRAW, 1, "E")


def test_self_draw_win_on_a_flower_replacement():
    s = act(table({0: "S", 1: WAIT_E}, front="F1", back="N E"), 0, DISCARD, "S")
    assert won(act(s, 1, WIN), Outcome.WIN_SELF_DRAW, 1, "E")


def test_a_win_can_be_declined():
    s = act(table({0: "S", 1: WAIT_E}, front="E"), 0, DISCARD, "S")
    assert act(s, 1, DISCARD, "E").result is None


@pytest.mark.parametrize("seat", [1, 2, 3])
def test_any_other_seat_can_win_on_a_discard(seat):
    s = act(table({0: "E", seat: WAIT_E}), 0, DISCARD, "E")
    s = act(s, seat, WIN)
    assert won(s, Outcome.WIN_DISCARD, seat, "E", discarder=0)
    assert s.discards == () and s.result.winning_tile in s.players[seat].concealed


def test_win_beats_pung_and_chow():
    s = act(table({0: "5m", 1: "4m 6m", 2: "5m 5m", 3: WAIT_5M_PAIR}), 0, DISCARD, "5m")
    # The winner answers last, which must not matter.
    s = act(act(act(s, 1, CHOW, "4m 6m"), 2, PUNG, "5m 5m"), 3, WIN)
    assert won(s, Outcome.WIN_DISCARD, 3, "5m", discarder=0)
    assert not any(p.melds for p in s.players)


def test_nearest_winner_in_turn_order_gets_the_discard():
    hands = {0: "5m", 1: WAIT_5M_CHOW, 3: WAIT_5M_PAIR}
    s = act(table(hands), 0, DISCARD, "5m")
    for order in ((1, 3), (3, 1)):
        t = s
        for seat in order:
            t = act(t, seat, WIN)
        assert won(t, Outcome.WIN_DISCARD, 1, "5m", discarder=0)
    assert won(act(act(s, 1, PASS), 3, WIN), Outcome.WIN_DISCARD, 3, "5m", discarder=0)


def test_priority_counts_from_the_discarder():
    # Seat 0's tile is unclaimed and seat 1 discards 5m: seat 3 now comes before seat 0.
    hands = {0: "S " + WAIT_5M_CHOW.replace("S S S", "2m 2m 2m"), 3: WAIT_5M_PAIR}
    s = act(act(table(hands, front="5m"), 0, DISCARD, "S"), 1, DISCARD, "5m")
    s = act(act(s, 0, WIN), 3, WIN)
    assert won(s, Outcome.WIN_DISCARD, 3, "5m", discarder=1)


def test_win_with_exposed_melds():
    hand = "E E 1m 2m 3m 7m 8m 9m W W W N S"
    s = act(table({0: "E", 2: hand}, front="N"), 0, DISCARD, "E")
    s = act(act(s, 2, PUNG, "E E"), 2, DISCARD, "S")
    s = act(act(s, 3, DISCARD, "N"), 2, WIN)
    assert won(s, Outcome.WIN_DISCARD, 2, "N", discarder=3)


def test_no_win_straight_after_a_meld():
    # Seat 1 could have won on this 5m but chows instead, so it must discard.
    s = act(table({0: "5m", 1: WAIT_5M_CHOW}), 0, DISCARD, "5m")
    s = act(s, 1, CHOW, "4m 6m")
    assert set(kinds(s, 1)) == {DISCARD}


def test_last_tile_can_win_by_self_draw_or_discard():
    s = act(table({0: "S", 1: WAIT_E}, front="E", drained=True), 0, DISCARD, "S")
    assert s.wall == ()
    assert won(act(s, 1, WIN), Outcome.WIN_SELF_DRAW, 1, "E")

    s = act(table({0: "S", 2: WAIT_E, 3: "E E"}, front="E", drained=True), 0, DISCARD, "S")
    s = act(s, 1, DISCARD, "E")
    assert pending_seats(s) == (2,) and kinds(s, 2) == [WIN, PASS]  # no pung for seat 3
    assert won(act(s, 2, WIN), Outcome.WIN_DISCARD, 2, "E", discarder=1)
    assert act(s, 2, PASS).result == Result(Outcome.DRAW)


def test_illegal_actions_are_rejected():
    s = table({0: "E", 1: "S", 2: "E E"})
    good = legal_actions(s, 0)[0]
    stranger = s.players[1].concealed[-1]
    for bad in (
        replace(good, decision=good.decision + 1),
        replace(good, seat=1),
        replace(good, seat=4),
        replace(good, seat="0"),
        replace(good, tiles=(stranger,)),
        replace(good, tiles=()),
        replace(good, tiles=None),
        replace(good, kind=PASS, tiles=()),
        replace(good, kind=PUNG),
        replace(good, kind=WIN, tiles=()),
        "discard",
        None,
    ):
        with pytest.raises(IllegalAction):
            apply_action(s, bad)


def test_seat_cannot_answer_twice():
    s = act(table({0: "5m", 1: "4m 6m", 3: "5m 5m"}), 0, DISCARD, "5m")
    answer = legal_actions(s, 1)[0]
    s = apply_action(s, answer)
    with pytest.raises(IllegalAction):
        apply_action(s, answer)


def pick_random(rng, state, actions):
    return rng.choice(actions)


def pick_eager(rng, state, actions):
    """Win when possible, otherwise drop the least connected tile, so that wins happen."""
    if actions[0].kind is WIN:
        return actions[0]
    if actions[0].kind is not DISCARD:
        return rng.choice(actions)
    hand = [t.type for t in state.players[actions[0].seat].concealed]

    def links(action):
        t = action.tiles[0].type
        near = 0 if t.suit in (Suit.WIND, Suit.DRAGON) else 2
        return sum(o.suit is t.suit and abs(o.rank - t.rank) <= near for o in hand)

    return min(actions, key=links)


def play(seed, pick):
    rng = seeded_rng(seed, "test")
    state, actions = start_hand(seed), []
    while pending := pending_seats(state):
        action = pick(rng, state, legal_actions(state, rng.choice(pending)))
        actions.append(action)
        assert len(actions) < 1000
        state = apply_action(state, action)
    return state, actions


@pytest.mark.parametrize("pick", [pick_random, pick_eager])
def test_simulated_hands_end_and_replay(pick):
    outcomes, melds = set(), set()
    for seed in range(100):
        end, actions = play(seed, pick)
        assert end.phase is Phase.END
        r = end.result
        outcomes.add(r.outcome)
        melds |= {m.kind for p in end.players for m in p.melds}
        if r.outcome is Outcome.DRAW:
            assert end.wall == ()
        else:
            assert is_winning(end.players[r.winner].concealed, len(end.players[r.winner].melds))
        state = start_hand(seed)
        for action in actions:
            state = apply_action(state, action)
        assert state == end
        assert pending_seats(end) == ()
        with pytest.raises(IllegalAction):
            apply_action(end, actions[-1])
    assert melds == set(MeldKind)
    if pick is pick_eager:
        assert outcomes == set(Outcome)
