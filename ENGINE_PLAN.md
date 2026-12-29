# Engine plan

[MAHJONG_GENERAL_BASIC.md](MAHJONG_GENERAL_BASIC.md) is the controlling specification: it holds the rules, the milestone checklist (section 14) and the required tests T01-T24 (section 12). This file only adds the project requirements it does not cover.

## Package layout

    mahjongbench/
      tiles.py         # tile types, physical IDs, seeded shuffle   (done)
      state.py         # state records, wall break, deal, flowers   (done)
      engine.py        # legal actions, turns, claims, transitions  (done)
      hands.py         # winning hand validator                     (done)
      observation.py   # safe player-visible view                   (done)
      agents.py        # random and heuristic baseline agents       (done)
      simulation.py    # hand runner, export, replay check          (done)
      cli.py           # command line                               (done)
    web/
      index.html       # playable game against three heuristic bots (done)
      engine.js        # browser copy of the rules, checked against Python (done)

## Requirements kept from the original plan

- The engine applies each action as a single validated transition. A stale or made-up action is rejected and recorded, and never changes state or gets silently replaced.
- Actions carry the decision number they answer. Claims are collected without revealing other players' choices.
- Bots get an immutable observation: never the wall order, opponents' tiles, seed, physical tile IDs of hidden tiles, or audit logs. Test this with different hidden states that share the same public state.
- Wall, setup and bot randomness use separate seeded streams.
- Structured event logs are enough to replay a hand and verify every state and outcome. Private audit logs stay separate from player-facing exports.
- Simulations are bounded and fail loudly on a stall or an invalid state.
- Never present sample data as real simulation results.

Commands:

    python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --output runs/baseline
    python -m mahjongbench.cli replay runs/baseline/replay.jsonl

## Gate before any AI integration (M5)

- T01-T24 pass, and the owner has approved the earlier milestones.
- At least 10,000 completed seeded hands with no legality or tile-conservation failures.
- Identical seeds and options reproduce identical events and outcomes, and replays verify.
- The README lists verified install, simulation, export and replay commands.
- A short baseline report comes from real simulation output, with sample size, seeds and limitations.

## Where each required test lives

| ID | Test |
|---|---|
| T01 | `test_tiles.py`: `test_inventory` |
| T02 | `test_tiles.py`: `test_shuffle_is_a_seeded_permutation`, `test_shuffle_golden`; `test_state.py`: `test_fresh_hands_are_deterministic_and_clean`, `test_setup_golden` |
| T03 | `test_state.py`: `test_deal_order_and_sizes` |
| T04 | `test_state.py`: `test_replacement_takes_top_then_bottom_of_last_stack`; `test_engine.py`: `test_drawn_flowers_are_replaced_from_the_back` |
| T05 | `test_state.py`: `test_consecutive_flowers_are_cleared_before_the_next_seat` |
| T06 | `test_engine.py`: `test_dealer_discards_first_without_drawing` |
| T07 | `test_engine.py`: `test_unclaimed_discard_passes_the_turn_counterclockwise` |
| T08 | `test_hands.py`: `test_winning_hands`, `test_every_single_suit_hand_against_brute_force` |
| T09 | `test_hands.py`: `test_losing_hands` |
| T10 | `test_hands.py`: `test_winning_hands`; `test_engine.py`: `test_win_with_exposed_melds` |
| T11 | `test_engine.py`: `test_any_other_seat_can_pung_and_then_discards_without_drawing` |
| T12 | `test_engine.py`: `test_only_the_next_seat_can_chow`, `test_chow_is_three_ranks_in_one_numbered_suit` |
| T13 | `test_engine.py`: `test_win_beats_pung_and_chow` |
| T14 | `test_engine.py`: `test_pung_beats_chow_whoever_answers_first` |
| T15 | `test_engine.py`: `test_nearest_winner_in_turn_order_gets_the_discard`, `test_priority_counts_from_the_discarder` |
| T16 | `test_engine.py`: `test_passed_and_older_discards_cannot_be_claimed` |
| T17 | `test_engine.py`: `test_any_other_seat_can_pung_and_then_discards_without_drawing` |
| T18 | `test_engine.py`: `test_self_draw_win`, `test_any_other_seat_can_win_on_a_discard` |
| T19, T20 | `test_engine.py`: `test_last_discard_cannot_be_melded_and_ends_the_hand`, `test_last_tile_can_win_by_self_draw_or_discard` |
| T21 | `test_engine.py`: `test_illegal_actions_are_rejected` (states are immutable) |
| T22, T23 | `test_engine.py`: `test_simulated_hands_end_and_replay` (every state checks conservation when built) |
| T24 | `test_observation.py`: `test_observation_does_not_depend_on_hidden_tiles` |
