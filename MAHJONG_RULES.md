# MCR rules used by the engine

Working notes in our own words, for turn play and settlement. The sources win over this file. Fan are not covered yet.

## Sources

- **R06**: *Mahjong Competition Rules*, World Mahjong Organization, English edition, July 2006. [PDF](https://mahjong.dk/hubfs/Mahjong%20documents/MCR/MCR_Rulebook_2006.pdf). All rights reserved, so do not copy it into this repository. It says the Chinese edition settles translation disputes.
- **MPG**: [Mahjong Picture Guide](https://www.mahjongpictureguide.com/), a secondary illustrated guide, copyright 2018-2020. Its general pages cover several rulesets, so use it to clarify R06, never to override it.

**Edition not settled.** CLAUDE.md pins MCR-2021. No 2021 text has been obtained, so everything below is from 2006 and must be rechecked if a 2021 edition is supplied.

## Confirmed in R06

| Rule | Section |
|---|---|
| 144 tiles: 36 in each of three suits, 16 winds, 12 dragons, 8 single flowers | 3.5.5 |
| Dealer first, each player takes four tiles three times. Then the dealer takes the 1st and 5th remaining tiles and the others take the 2nd to 4th | 3.5.7(5) |
| Initial flowers: dealer first, then South, West, North, until no hand holds one | 3.5.7(6) |
| Flower and kong replacements come from the back of the wall | 3.4.20, 3.6.8 |
| A drawn flower may be exposed and replaced, or discarded with no replacement | 3.4.20, fan 81 |
| Turns run counterclockwise. Chow only from the player to the left; pung and kong from anyone | 3.6.2, 3.4.17, 3.4.18, 3.6.8 |
| Hu beats kong and pung, which beat chow | 3.6.7, 3.7.1 |
| Only one winner: the claimant next in turn after the discarder | 3.7.2(4) |
| No kong in the same turn as a chow or pung | 3.6.8 |
| A tile matching the one just chowed or punged may be discarded | 3.6.4 |
| A concealed kong stays hidden until the hand ends | 3.6.8 |
| A tile added to a melded pung can be robbed for Hu | 3.7.2(3), fan 47 |
| Hu needs at least 8 points, not counting flowers | 3.4.22, 3.9.1, fan 43 |
| Self-draw: each opponent pays 8 + basic points. Discard: the discarder pays 8 + basic points, the others 8 each | 3.9.1(3) |
| The deal passes after every hand, whoever wins. Four hands per round, four rounds | 3.4.2 to 3.4.4, 3.4.8 |
| Session placement awards 4, 2, 1 and 0 table points | 3.9.2 |

## Open questions

Resolve each one before implementing it.

- Initial flowers: does a seat clear flowers it draws as replacements before the next seat acts? The engine assumes yes. R06 gives the seat order but does not say this outright.
- Last discard: MPG says it can be claimed only for Hu. Not found in R06.
- Can a kong be declared, or a flower exposed, when the wall has no replacement tile left?
- Can a concealed kong be robbed, for example by Thirteen Orphans? R06 describes robbing only for a tile added to a pung.
- Added kong: may it use a tile already held, or only the tile just drawn? MPG allows both. R06 3.6.8 does not describe added kongs.
- Players change physical seats between rounds (R06 chapter 4, MPG). This changes who sits left of whom, so it matters for sessions.
- How are tied placements split?
