# MahjongBench — Claude Code Instructions

## Project mission

Build an open-source experimental platform for comparing AI models through four-player Chinese Official Mahjong. Our current objective is a standalone, reliable simulation engine, not an AI-powered application. Mahjong uses virtual points only.

## Required reading

Before modifying the repository, read:

- `MAHJONG_RULES.md` — Chinese Official Mahjong (MCR-2021) rules and primary-source links.
- `ENGINE_PLAN.md` — proposed architecture, milestone checklist, tests, and acceptance criteria.

The pinned 2021 MCR competition rulebook is the ultimate authority on gameplay and scoring. Do not conflate MCR with Riichi, Hong Kong, Sichuan, or other variants. When a rule is unclear, consult the primary source, record the applicable section and test case, and document unresolved questions. Do not invent missing rules.

## Current scope: engine and simulation only

1. Build the complete tile inventory and deterministic wall.
2. Implement game state, all legal actions, turn progression, claims, flowers, and kong handling.
3. Recognize ordinary and special winning hand structures.
4. Implement MCR's 81 scoring patterns and valid combinations; enforce the eight-point minimum excluding flowers.
5. Implement hand settlement, dealer and wind rotation, full 16-hand sessions, and final scores.
6. Build random and rule-based bots using the same restricted player interface.
7. Build a CLI to run single games, batch simulations, and replay validation.
8. Export machine-readable results and record seeds, engine version, ruleset, and bot configurations.

Do NOT build a web UI, model-specific prompts, LLM adapters, paid API integrations, tournament website, or deployment infrastructure in this phase. Do not need any API keys.

## Technical standards

- Prefer Python 3.11+ and pytest. Preserve a suitable existing project structure if one already exists; do not replace it gratuitously.
- Use typed records, enums, clear module boundaries, small pure scoring functions, and explicit state transitions.
- The engine is the sole authority for legal actions, accepted actions, state, scoring, and settlement. Agents cannot mutate game state.
- All random behavior must derive from explicitly supplied, recorded seeds, with separate deterministic streams for wall and bots.
- Separate internal physical tile IDs from player-visible tile types. A claimed tile must move, not be copied.
- Preserve all scoring-relevant context, including winning tile, win source, winds, meld exposure, replacements, and last tile information.
- Give bots only a redacted, immutable observation and the appropriate legal actions. Never expose other hands, hidden kong information, unrevealed wall, seed, or privileged replay fields.
- Persist structured events sufficient to replay the game and verify scores. Private audit data and public player observations are different interfaces.
- Avoid unnecessary dependencies; document new packages and licensing. Never copy an external engine without checking its license.
- Store no secrets or paid service credentials in source. Keep temporary outputs, caches, and generated runs out of Git.

## Implementation discipline

Start by inspecting the repository, installed tools, and existing files. Summarize the architecture and assumptions, then begin the first incomplete milestone in ENGINE_PLAN.md.

Implement one coherent milestone at a time. Write tests for normal cases and edge cases, run them, fix failures, and update the checklist and README with actual commands. Use focused local Git commits for completed milestones if the repo is Git-enabled. Never push to a remote, overwrite unrelated work, or fabricate successful test results.

A partial scoring engine is acceptable only as a labeled development prototype. It must not be marketed as MCR-compliant, and it must not generate official AI benchmark rankings. Do not silently assign zero points to unsupported fan or accept incomplete/invalid hands as official wins. Make unsupported paths explicit.

When you finish a work session, report:
- What was implemented, with file paths.
- Actual test and simulation results, including failures.
- Unverified rules, limitations, and blockers.
- The next milestone.

## Release gate

Do not start model integration until the engine passes the acceptance gates in ENGINE_PLAN.md: all required rules and fan, deterministic replay, conservation and legality checks, correct scoring, redacted bot observations, and at least 10,000 completed seeded simulation hands with no invariant violations. A large simulation run alone does not prove rules correctness; independently test rulebook examples and edge cases.

## First task

Inspect the repository, read both project documents, propose the package architecture, create an incremental implementation plan, and begin the tile/wall/game-state milestone with automated tests. Do not stop after writing a plan unless an actual blocker needs user input.
