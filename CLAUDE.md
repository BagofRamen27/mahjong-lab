# MahjongBench — Claude Code Instructions

## Project mission

Build an open-source experimental platform for comparing AI models through four-player Mahjong. Our current objective is a standalone, reliable basic game engine, not an AI-powered application. No betting or real money.

## Required reading

Before modifying the repository, read:

- `MAHJONG_GENERAL_BASIC.md` — the controlling specification: ruleset, milestones and required tests.
- `MAHJONG_RULES.md` — what the source guide was checked to say, and owner-approved conventions.
- `ENGINE_PLAN.md` — architecture and extra project requirements.

The ruleset is `MAHJONG_GENERAL_BASIC`. Do not import rules from MCR, Riichi, or any other variant. When a rule is unclear, document it and ask the project owner. Do not invent missing rules.

## Current scope: engine and simulation only

Follow milestones M1-M4 in `MAHJONG_GENERAL_BASIC.md`. Kongs, scoring, special hands and match-level play are out of scope.

The one web page is `web/`, a playable game against the baseline bots, which the owner asked for on 2026-12-29. Its rules in `web/engine.js` are a copy: change the Python engine first, then the copy, and keep `tests/test_web_parity.py` passing.

Do NOT build model-specific prompts, LLM adapters, paid API integrations, tournament website, or deployment infrastructure in this phase. Do not need any API keys.

## Technical standards

- Prefer Python 3.11+ and pytest. Preserve a suitable existing project structure if one already exists; do not replace it gratuitously.
- Use typed records, enums, clear module boundaries, small pure functions, and explicit state transitions.
- The engine is the sole authority for legal actions, accepted actions, state, and outcomes. Agents cannot mutate game state.
- All random behavior must derive from explicitly supplied, recorded seeds, with separate deterministic streams for wall and bots.
- Separate internal physical tile IDs from player-visible tile types. A claimed tile must move, not be copied.
- Give bots only a redacted, immutable observation and the appropriate legal actions. Never expose other hands, unrevealed wall, seed, or privileged replay fields.
- Persist structured events sufficient to replay the game and verify outcomes. Private audit data and public player observations are different interfaces.
- Avoid unnecessary dependencies; document new packages and licensing. Never copy an external engine without checking its license.
- Store no secrets or paid service credentials in source. Keep temporary outputs, caches, and generated runs out of Git.

## Implementation discipline

Start by inspecting the repository, then begin the first incomplete milestone in `MAHJONG_GENERAL_BASIC.md`.

Implement one coherent milestone at a time. Write tests for normal cases and edge cases, run them, fix failures, and update the checklist and README with actual commands. Use focused local Git commits for completed milestones if the repo is Git-enabled. Never push to a remote, overwrite unrelated work, or fabricate successful test results.

Label unfinished paths as unsupported. Never accept incomplete or invalid hands as wins.

When you finish a work session, report:
- What was implemented, with file paths.
- Actual test and simulation results, including failures.
- Unverified rules, limitations, and blockers.
- The next milestone.

## Release gate

Do not start model integration until the gate in `ENGINE_PLAN.md` passes and the owner approves. A large simulation run alone does not prove rules correctness; independently test the guide's examples and edge cases.
