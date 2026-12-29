# MahjongBench — Engine and Simulator Roadmap

Status: proposed implementation plan; no engine or tests are included in this document.

Ruleset: Chinese Official Mahjong, MCR-2021. Read MAHJONG_RULES.md for the pinned references. This roadmap describes the implementation sequence; it is not an authoritative substitute for the competition rulebook.

## 1. Proposed package layout

Adapt to the actual repository after inspection.

    mahjongbench/
      __init__.py
      tiles.py             # tile types, physical IDs, wall, seeded shuffle
      state.py             # immutable records for hands, players, table, winds
      actions.py           # typed action requests, options, and event definitions
      engine.py            # legal actions, state machine, event application
      claims.py            # discard and kong claim resolution
      hands.py             # winning shapes, decompositions and wait types
      rules/
        mcr.py             # versioned MCR-specific rule configuration
        fan_registry.py    # official scoring IDs, values, exclusions
        scoring.py         # pattern evaluation and compatible combinations
        settlement.py      # zero-sum payments and session placing
      observation.py       # safe player-visible view
      agents/
        base.py            # observation -> action interface
        random.py          # seeded legal-action baseline
        heuristic.py       # deterministic strategy baseline
      simulation.py        # hand/session execution and batch simulation
      replay.py            # structured event logs, replay verification
      cli.py               # command line
    tests/
      test_tiles.py
      test_engine.py
      test_claims.py
      test_hands.py
      test_scoring.py
      test_settlement.py
      test_observation.py
      test_replay.py
      test_simulation.py
      fixtures/
        mcr/
    pyproject.toml
    README.md
    CLAUDE.md
    MAHJONG_RULES.md
    ENGINE_PLAN.md

Prefer a small standard-library core plus pytest. Keep MCR rules isolated so alternative rulesets can be added later without changing the base simulation.

## 2. Milestones

### M0 — Repository setup

- [x] Inspect existing code and configuration.
- [ ] Confirm supported Python version and the pinned MCR edition. (Python 3.11+ confirmed; MCR edition open: only the 2006 text has been obtained.)
- [x] Set up package metadata, tests, local development command, and .gitignore.
- [x] Document assumptions, including digital wall shuffling versus physical wall/dice procedures.
- [ ] Identify rulebook sections for unsettled claim, replacement, rotation, and fan interactions before implementing them.

Gate: the test runner works and the package can be imported.

### M1 — Tiles and state

- [x] Implement all 42 tile types and 144 physical tile instances.
- [x] Validate exact multiplicities and serialization.
- [x] Implement uniformly seeded shuffle, normal-end and replacement-end draws.
- [x] Represent concealed tiles, melds, flowers, chronological discards, wall counts, winds, active seat and hand status.
- [x] Implement deal (East 14, others 13 before initial flower resolution) and ordered initial flower replacements. (Implemented and tested; deal and seat order confirmed in the 2006 rulebook, one assumption listed in MAHJONG_RULES.md.)
- [x] Distinguish physical from effective hand size, including kongs.
- [x] Add tile-conservation validation at each state transition.

Gate: deterministic fresh games with no tile loss or duplication.

### M2 — Game state machine and claims

- [ ] Implement phases for initial setup, draw, replacement, player decision, discard claim resolution, added-kong claim resolution, and hand termination.
- [ ] Enumerate legal actions and reject invalid/stale action requests without changing state.
- [ ] Draw/discard with counterclockwise turn order and no draw after chow/pung.
- [ ] Chow only for the next player; pung and kong claims when eligible.
- [ ] Implement deterministic priority resolution based on actual MCR rules, not bot calling order or response latency.
- [ ] Implement concealed, claimed, and added kongs, replacement draws and robbing added kongs.
- [ ] Implement flower edge cases, last-tile behavior, exhaustive draws and hand termination.
- [ ] Record event context for scoring and replays.

Gate: every defined transition is covered and complete random-action structural test hands conserve tiles. If scoring is not ready, clearly label these structural simulations as non-MCR prototypes; do not enable speculative wins.

### M3 — Winning structures and scoring

- [ ] Enumerate ordinary four-meld-plus-pair decompositions, respecting existing melds.
- [ ] Implement MCR special hand shapes and validate alternate decompositions.
- [ ] Build the data-driven 81-fan registry using official IDs, names, values and source citations.
- [ ] For each fan, implement a predicate, applicable group usage, interactions and exclusions; include positive and negative fixtures.
- [ ] Enforce non-duplication and MCR combination principles rather than summing all matches.
- [ ] Account for winning tile source, wind, exposure, waits, flower replacements, last tile, and special context.
- [ ] Select the highest legally compatible fan calculation for the hand.
- [ ] Keep qualifying score separate from flower bonuses and require at least eight qualifying points before accepting Hu.
- [ ] Output a breakdown that explains awarded fan IDs, individual points, total, and eligibility.
- [ ] Add independently checked rulebook examples and tests for ambiguous decompositions and combinations.

Gate: 81/81 official fan categories implemented and tested; all documented eligibility and scoring examples pass. Unsupported scoring paths must never be hidden.

### M4 — Settlement and session

- [ ] Implement discard and self-draw payments.
- [ ] Treat drawn hands correctly.
- [ ] Verify all ordinary payment vectors sum to zero.
- [ ] Award the winner and update all scores atomically.
- [ ] Implement official dealer/seat-wind and prevailing-wind rotation after each hand.
- [ ] Finish a full untimed session after 16 hands with each player appropriately rotating through winds.
- [ ] Document tie treatment and optional MCR-style placement points separately from raw score.
- [ ] Clearly distinguish engine-handled illegality from human tournament penalty administration; document any non-applicable physical tournament procedures.

Gate: complete sessions generate correct outcome records without score drift.

### M5 — Baseline players and privacy

- [ ] Define one stable immutable observation/action protocol.
- [ ] Include private own tiles; include only permitted public information about others.
- [ ] Never give a bot the wall, opponents' concealed tiles, hidden kong identities, future draws, RNG seed, full internal game state or audit-only event logs.
- [ ] Legal action list contains all valid actions for the current phase and stable action identifiers.
- [ ] Implement a seeded random legal-choice bot (optionally auto-accept valid wins; document policy).
- [ ] Implement a simple deterministic heuristic player prioritizing legal wins, then documented hand-efficiency considerations.
- [ ] Verify exhausted and invalid action handling does not produce infinite loops.
- [ ] Test observational privacy with deliberately different hidden states sharing the same public state and own hand.

Gate: four bots can play games entirely through the public player interface. No LLMs or external APIs.

### M6 — Simulation and replay

- [ ] Run one hand and one full session.
- [ ] Run batches from recorded seed schedules; preserve independent wall/bot seeds.
- [ ] Record model-free bot IDs, configuration, ruleset version, engine version or commit, seat order, errors and accepted actions.
- [ ] Export per-hand and per-session CSV summaries and structured JSON event logs.
- [ ] Replay from a recorded starting state or seed, engine version, and accepted decisions; verify every state and outcome.
- [ ] Bound progress and fail loudly on stalled simulation or invalid state.
- [ ] Run a reproducibility test: identical seeds and options produce identical game events and outcomes (exclude wall-clock timestamps and runtime measures).
- [ ] Conduct fixed-seed performance runs and record actual timing without promising unsupported throughput.

Gate: repeatable simulation batches and verified replays.

## 3. Proposed command-line contract

Implement and document the actual command names. These are targets, not commands that already exist.

    python -m pip install -e ".[dev]"
    python -m pytest
    python -m mahjongbench.cli simulate --sessions 1 --seed 42
    python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --output runs/baseline
    python -m mahjongbench.cli replay runs/baseline/replay.jsonl

For a hand-count batch, define whether it consists of full sessions plus a partial session or independent hands, and label placements accordingly. A 10,000-hand batch is divisible by 16 (625 full sessions). Use a configuration option to select random or heuristic policies per seat.

## 4. Core data and interface contracts

Define typed objects close to these signatures:

- Tile: unique physical ID, suit/category, rank/type, human-readable code.
- GameState: complete private engine state, active phase, wall, hands, public zones, score and winds, current claim window, win context.
- Action: state revision, actor, action ID/type, tile or meld targets; action choices must be valid for the current revision.
- Event: sequence number, kind, actor, public payload; separately stored private audit payload if needed.
- Observation: own hand, visible public information, phase, remaining tile count, legal choices.
- Agent: choose_action(observation) -> Action selection.
- HandResult: win/draw, winner and source if applicable, fan breakdown, score deltas, terminal event index.
- SessionResult: cumulative scores, placement, hand results, seed/run identifiers, ruleset and engine version.

The engine validates and applies an action as a single transition. A stale or fabricated action cannot mutate state. Claims are collected without leaking other players' prospective decisions. Distinguish legal pass from any invalid response. Reject or explicitly record errors; do not silently replace them.

## 5. Simulation outputs

Suggested per-hand CSV fields:

    run_id,session_id,hand_id,ruleset,engine_version,seed_id,prevailing_wind,
    dealer,seat0_agent,seat1_agent,seat2_agent,seat3_agent,outcome,
    winner,win_method,discarder,qualifying_points,flower_points,
    delta0,delta1,delta2,delta3,num_turns,invalid_actions

Session summaries should report final scores, placements, win count, deal-in count, draw count, self-draw count, invalid actions and run status. Keep full private replay logs separate from player-facing exports. Record software version, configuration and seed schedule in metadata. Never report generated sample scores as actual simulation results.

## 6. Acceptance test matrix

| Area | Required checks |
|---|---|
| Inventory | 144 tiles; correct multiplicities; no duplication on claims or replacement |
| Turns | Valid phase/action transitions; no accidental extra draws; correct winds |
| Calls | Chow/pung/kong restrictions, priority, multiple Hu, kong robbing |
| Hands | Multiple standard decompositions; all special shapes; invalid near-misses |
| Scoring | Every fan ID; permitted/excluded combinations; context checks; 7 vs 8 threshold; flower bonuses |
| Settlement | Self-draw and discard formula, zero-sum ordinary transfers, draw result |
| Privacy | No hidden wall, opponent hand, concealed kong or seed information in observations |
| Replay | Identical inputs reproduce decisions where deterministic, applied events and outcomes |
| Integration | End-to-end games and sessions, mixed agents, fixed-seed stress batch |

Final gate:

- [ ] All tests pass; report count and actual command output.
- [ ] Rulebook examples and edge cases are independently checked.
- [ ] All 81 scoring patterns covered; unresolved deviations listed.
- [ ] At least 10,000 completed seeded hands with no legality, tile-conservation or scoring invariant failures.
- [ ] No leakage of hidden state to agents.
- [ ] Reproducible accepted-action replays with recorded seeds and versions.
- [ ] README has verified installation, simulation, export and replay commands.
- [ ] A short baseline report is generated from real simulation output, including sample size, seeds and any limitations.

Only after this gate is met should the project begin developing standardized model prompts, API adapters, model tournaments or a graphical interface.
