# Mahjong General Basic — Claude Code Project Instructions

## 1. Project objective

Build a reliable, reproducible four-player Mahjong game engine for future experiments comparing AI models. The engine must independently enforce the rules, maintain game state, and produce results suitable for statistical analysis.

The current milestone is a fully tested basic game engine, not an AI integration or a complete competitive Mahjong implementation.

## 2. Authoritative ruleset

Use **General rules – basic** from Mahjong Picture Guide as the ruleset for this project.

Internal ruleset identifier: `MAHJONG_GENERAL_BASIC`

Read these four pages in order, including the diagrams and their explanatory captions:

| Reference | Coverage |
| --- | --- |
| [Page 1](https://www.mahjongpictureguide.com/) | Equipment, tile types, sets, and winning hands |
| [Page 2](https://www.mahjongpictureguide.com/page/2/) | Wall setup, wall break, initial deal, and flower replacement |
| [Page 3](https://www.mahjongpictureguide.com/page/3/) | Opening turn, ordinary turns, winning claims, and meld claims |
| [Page 4](https://www.mahjongpictureguide.com/page/4/) | Final turn and drawn games |

The site's other rule sections are NOT part of this milestone.

### Ruleset boundaries

Do not import rules from:

- Mahjong Competition Rules (MCR), including MCR-2021.
- Japanese Riichi Mahjong.
- American Mahjong.
- Sichuan Bloody Rules.
- Singaporean Mahjong.
- Mahjong Solitaire.
- Other regional or competitive variants.

Do not assume all Mahjong variants have identical mechanics.

For now, exclude kongs, advanced scoring, minimum-point requirements, special winning hands, betting, and match-level scoring. These are deliberate project scope restrictions, not a claim that they are absent from every form of Mahjong.

If a specific edge case is not covered by the basic guide, document the uncertainty and ask the project owner before adopting a rule from another source. Do not silently invent gameplay rules.

## 3. Repository instructions

Before writing code:

1. Inspect the repository, current language, dependencies, game data structures, and existing tests.
2. Identify any conflicting assumptions inherited from MCR or other variants.
3. Update the existing `MAHJONG_RULES.md`, `CLAUDE.md`, and `ENGINE_PLAN.md` to reference this document as the ruleset authority. Preserve relevant existing project requirements.
4. Remove or isolate incompatible rule logic rather than mixing variants.
5. Present a concise implementation plan and identify any unresolved rule questions.

Keep the existing technology stack and architecture unless a change is genuinely required. Do not rewrite working components unnecessarily.

## 4. Tiles and players

Exactly four players participate in a hand.

Use a standard 144-tile set:

| Category | Contents | Count |
| --- | --- | ---: |
| Characters | Ranks 1–9, four copies per rank | 36 |
| Bamboos | Ranks 1–9, four copies per rank | 36 |
| Dots | Ranks 1–9, four copies per rank | 36 |
| Winds | East, South, West, North; four copies each | 16 |
| Dragons | Red, Green, White; four copies each | 12 |
| Flowers and seasons | Eight distinct bonus tiles | 8 |
| **Total** | | **144** |

Every physical tile must have a unique identifier, even when several tiles share the same type.

The engine should distinguish between suited tiles, honor tiles, and bonus tiles. Only suited tiles can form sequences.

## 5. Wall, dealer, and initial deal

- Shuffle the entire tile set using a reproducible random seed.
- Randomly choose the opening dealer.
- The guide describes a physical square wall, with each side formed from 18 stacks of two tiles.
- Follow the guide's dice-based wall-break procedure. A virtual representation may replace physical wall animation, provided it preserves the draw order and distinguishes both ends of the wall.
- Deal in counterclockwise player order, beginning with the dealer: three passes of four tiles per player, then the remaining starting tiles.
- The dealer receives 14 tiles; each other player receives 13 tiles before flower replacement.
- Keep each player's concealed tiles private.

### Flowers and seasons

Whenever a player receives a bonus tile, expose it in that player's separate bonus area and replace it from the back end of the wall. Continue replacing until a non-bonus tile is obtained.

This applies during setup and later draws. Bonus tiles cannot be used as ordinary hand components or discarded as normal playable tiles.

The basic guide does not specify every possible ordering or exhaustion edge case. Ask for clarification if the diagrams do not establish the required behavior; document any approved implementation convention.

## 6. Legal winning hand

For this milestone, a winning hand consists of exactly:

- Four three-tile groups; and
- One pair of identical tiles.

A group may be:

- **Chow:** three consecutive ranks in the same numbered suit.
- **Pung:** three identical tiles.

A pair can be made from any ordinary tile type, including honors.

Example of a valid hand:

- Bamboo 2, 3, 4
- Dots 5, 6, 7
- Characters 1, 1, 1
- Red Dragon, Red Dragon, Red Dragon
- East Wind, East Wind

Exposed melds count toward the four required groups. A completed winning hand contains 14 ordinary tiles in total, including tiles in exposed melds and the winning tile.

The validator must search possible decompositions rather than assuming a single grouping is correct. Flowers and seasons are excluded. Do not accept seven pairs, thirteen orphans, kongs, or other special hands in this basic milestone.

## 7. Opening turn

The dealer starts with the extra tile.

1. Evaluate whether the dealer already has a legal winning hand.
2. If the dealer declares a valid win, finish the hand.
3. Otherwise, the dealer discards one ordinary tile.
4. Open the claim window for the discard.

The dealer must not receive an additional normal draw before the first discard.

## 8. Ordinary turns

If no player legally claims a discard, the next player in counterclockwise order takes a normal draw from the front (live end) of the wall.

1. Draw a tile.
2. If it is a bonus tile, apply the replacement process.
3. Permit a winning declaration if the current hand is valid.
4. If play continues, require a legal discard from the player's concealed hand.
5. Open the claim window.

Only the latest discard is eligible for a claim. Earlier discards remain historical information and cannot subsequently be taken.

Keep the distinction between a self-drawn win and a win using another player's discard.

## 9. Discard claims

Evaluate claims from the other three players before allowing the next normal draw. Resolve them using legal eligibility and priority, NOT the speed of an AI response.

### Win claim (Mahjong)

Any other player may claim the latest discard to complete a legal winning hand. If multiple players declare valid wins on the same discard, award the win to the eligible player closest to the discarder in counterclockwise turn order, as described by the guide.

### Pung claim

Any other player with two matching concealed tiles may claim the discard to form an exposed pung.

### Chow claim

Only the next player in counterclockwise order may claim the discard to complete a chow using two tiles from their concealed hand.

The three tiles must be consecutive ranks from one numbered suit.

### Priority

1. Winning claim (Mahjong).
2. Pung claim.
3. Chow claim.
4. No claim: continue to the next normal turn.

When a chow or pung claim succeeds:

- Transfer the claimed discard into the claimant's exposed meld.
- Remove the two contributing tiles from the claimant's concealed hand.
- Require the claimant to discard a tile without taking another normal draw.
- Continue play from the new discard. If it goes unclaimed, the next normal draw belongs to the player following the claimant.

Preserve the identity of the tile's original discarder in meld metadata. Do not allow exposed melds to be edited after formation.

## 10. Final turn and hand outcome

When the wall reaches the final normal draw, allow the final player to win by self-draw if eligible or discard.

A final discard may be claimed for a win, but not for a chow or pung. If nobody wins, end the hand as a draw.

Do not allow more draws than available tiles. A bonus replacement exhaustion edge case must be resolved explicitly rather than borrowing a dead-wall rule from another variant.

Use mutually exclusive terminal outcomes:

- `WIN_SELF_DRAW`
- `WIN_DISCARD`
- `DRAW`

The outcome records the winner, winning tile, and discarder where applicable. No actions may be accepted after the hand ends.

## 11. Engine architecture

Separate the rule engine from the user interface and future AI integrations.

Recommended responsibilities:

- **Tile model:** tile types and unique physical identities.
- **Wall manager:** seeded shuffle, initial deal, normal draws, replacement draws.
- **Game state:** current phase, active player, concealed hands, exposed melds, bonuses, discards, wall, and terminal outcome.
- **Winning hand validator:** determines whether the hand satisfies the basic four-groups-plus-pair rule.
- **Legal action generator:** enumerates actions valid for the current player and phase.
- **Claim resolver:** handles eligibility, simultaneous claims, priority, and turn transitions.
- **Game controller:** applies validated actions and prevents illegal state changes.
- **Simulation runner:** plays complete hands without a graphical interface.
- **Event logger:** produces a reproducible game history.

Suggested game phases:

```text
SETUP
  -> OPENING_TURN
  -> DISCARD
  -> CLAIM_WINDOW
       -> WIN
       -> MELD_AND_DISCARD
       -> DRAW_TILE
            -> REPLACE_BONUS (if needed)
            -> WIN or DISCARD
  -> END
```

This is an implementation model, not an additional Mahjong ruleset.

### Legal actions

Depending on the phase and eligibility, the engine may expose actions such as:

- `DISCARD(tile_id)`
- `WIN`
- `CLAIM_PUNG(tile_ids)`
- `CLAIM_CHOW(tile_ids)`
- `PASS`

The engine controls drawing, replacement, turn changes, and claim resolution. An AI model must not be allowed to modify game state directly or execute an illegal action.

### State integrity

Check invariants after state transitions:

- Exactly 144 unique physical tiles are accounted for across all current tile locations.
- A claimed discard is not simultaneously counted in the discard pool and a meld.
- No ordinary tile type can exceed four physical copies.
- Concealed hands contain no bonus tiles once replacement is complete.
- Hand sizes are correct for the active phase and exposed meld count.
- Exposed melds remain intact.
- Claims target only the current claimable discard.
- No ordinary action can occur after a terminal result.

## 12. Automated testing requirements

Write deterministic unit and integration tests before declaring the engine complete.

| ID | Required test |
| --- | --- |
| T01 | Tile composition is correct and physical tiles have unique identities. |
| T02 | Reusing the same seed reproduces the shuffled wall and initial setup. |
| T03 | Dealer and other players receive 14 and 13 starting tiles respectively. |
| T04 | Bonus tiles are exposed and replaced from the back of the wall. |
| T05 | Consecutive bonus replacements work correctly. |
| T06 | Dealer discards first without an unnecessary extra draw. |
| T07 | Normal play proceeds counterclockwise. |
| T08 | Valid four-group-plus-pair hands are accepted. |
| T09 | Invalid hands and unsupported special hands are rejected. |
| T10 | Exposed chow and pung groups count toward a valid winning hand. |
| T11 | Pung can be claimed by any other player with the required tiles. |
| T12 | Chow is restricted to the next player and one numbered suit. |
| T13 | Win claims take precedence over meld claims. |
| T14 | Pung takes precedence over chow. |
| T15 | Multiple valid winning claims follow counterclockwise priority. |
| T16 | Historical discards cannot be claimed. |
| T17 | A meld claimant discards without taking an additional normal draw. |
| T18 | Self-drawn and discard-based wins are recorded correctly. |
| T19 | Final discard cannot be claimed for chow or pung. |
| T20 | A hand ends as a draw when the final discard produces no winner. |
| T21 | Illegal actions do not modify the game state. |
| T22 | No actions can be executed after a terminal outcome. |
| T23 | Tile-conservation checks pass throughout complete simulated hands. |
| T24 | Observations do not reveal opponents' concealed tiles or future wall order. |

Add edge-case tests for every clarified rule and regression tests for each bug fixed.

## 13. Future AI experiments

Do NOT connect external AI models during the current milestone.

First build a baseline simulation agent that chooses from legal actions. A random legal-action agent is sufficient to test the engine.

Design the engine so that future agents receive the same information available to a human player:

- Their own concealed tiles.
- Public discards.
- Exposed melds and bonus tiles.
- Active turn and seat.
- Wall tile count, but not hidden tile order.
- Available legal actions.

Agents must not receive opponents' concealed hands or privileged future game state.

Future experiments should support swapping agents without changing the rules or using a different engine for each model.

### Reproducibility and fairness

For later model comparisons:

- Record the random seed and ruleset identifier for each simulated hand.
- Rotate agents through seats and dealer positions.
- Use identical observation and legal-action formats.
- Keep rules and evaluation conditions consistent.
- Track invalid AI responses separately from Mahjong losses.
- Reuse matched seeds when comparing lineups, where appropriate.

### Data export

Provide structured hand and action records suitable for CSV or JSON export. Reserve fields for:

- Experiment ID and game ID
- Ruleset and engine version
- Random seed
- Player and seat assignments
- Dealer
- Agent/model identifier (or baseline label)
- Turn and event counts
- Action sequence and claim types
- Number of exposed melds and bonus tiles
- Terminal outcome
- Winning player and win type
- Invalid action count
- Execution time

Future statistical analysis can include win rate, loss rate, draw rate, win type, confidence intervals, seat effects, and legal-action error rates. These are research goals, not competitive Mahjong scoring rules.

## 14. Development milestones

### M1 — Foundation

- [x] Confirm ruleset and update conflicting documentation.
- [x] Implement 144-tile set, unique identities, and reproducible shuffle.
- [x] Implement wall break, initial deal, and bonus replacement.
- [x] Validate setup with automated tests.

### M2 — Turns and claims

- [x] Implement opening and ordinary turns.
- [x] Implement legal action generation.
- [x] Implement claim windows, chow, pung, and priority.
- [x] Enforce turn transitions and state integrity.
- [x] Pass all relevant turn and claim tests.

### M3 — Hand completion

- [x] Implement winning hand validator.
- [x] Implement self-draw and discard wins.
- [x] Implement final discard and drawn hand.
- [x] Pass all completion tests.

### M4 — Simulation and verification

- [ ] Implement a baseline legal-action agent.
- [ ] Run seeded, complete headless simulations.
- [ ] Check tile conservation and legal state transitions.
- [ ] Export game and action records.
- [ ] Document setup, execution, and test commands.
- [ ] Report all tests, remaining limitations, and unresolved rules.

### M5 — AI model comparison (later, with approval)

- [ ] Define model-independent observation and action formats.
- [ ] Integrate individual model adapters.
- [ ] Design fair experiments and statistical analysis.

Do not begin M5 until the previous milestones are approved and all required basic engine tests pass.

## 15. Definition of done

The basic engine is complete only when it can run full legal four-player hands from setup to a win or draw, reproduce results with a seed, reject illegal moves, preserve tile conservation, produce usable simulation data, and pass the required automated tests.

At the end of each milestone, provide:

1. Files changed.
2. Rules implemented and relevant source references.
3. Tests executed and their actual results.
4. Remaining edge cases or unresolved assumptions.
5. Recommended next step.

**Final instruction to Claude Code:** Treat this file as the controlling specification for the basic Mahjong engine. Verify the linked General rules – basic pages, reconcile the existing repository with them, and proceed one milestone at a time. Never substitute a different Mahjong variant merely because it is more familiar.
