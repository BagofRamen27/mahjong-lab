# Engine plan

[MAHJONG_GENERAL_BASIC.md](MAHJONG_GENERAL_BASIC.md) is the controlling specification: it holds the rules, the milestone checklist (section 14) and the required tests T01-T24 (section 12). This file only adds the project requirements it does not cover.

## Package layout

    mahjongbench/
      tiles.py         # tile types, physical IDs, seeded shuffle   (done)
      state.py         # state records, wall break, deal, flowers   (done)
      engine.py        # legal actions, turns, claims, transitions  (done, no wins)
      hands.py         # winning hand validator                     (M3)
      observation.py   # safe player-visible view                   (M4)
      agents.py        # seeded random legal-action agent           (M4)
      simulation.py    # hand runner, export, replay check          (M4)
      cli.py           # command line                               (M4)

## Requirements kept from the original plan

- The engine applies each action as a single validated transition. A stale or made-up action is rejected and recorded, and never changes state or gets silently replaced.
- Actions carry the decision number they answer. Claims are collected without revealing other players' choices.
- Bots get an immutable observation: never the wall order, opponents' tiles, seed, physical tile IDs of hidden tiles, or audit logs. Test this with different hidden states that share the same public state.
- Wall, setup and bot randomness use separate seeded streams.
- Structured event logs are enough to replay a hand and verify every state and outcome. Private audit logs stay separate from player-facing exports.
- Simulations are bounded and fail loudly on a stall or an invalid state.
- Never present sample data as real simulation results.

Target commands, not built yet:

    python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --output runs/baseline
    python -m mahjongbench.cli replay runs/baseline/replay.jsonl

## Gate before any AI integration (M5)

- T01-T24 pass, and the owner has approved the earlier milestones.
- At least 10,000 completed seeded hands with no legality or tile-conservation failures.
- Identical seeds and options reproduce identical events and outcomes, and replays verify.
- The README lists verified install, simulation, export and replay commands.
- A short baseline report comes from real simulation output, with sample size, seeds and limitations.
