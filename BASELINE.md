# Baseline results

Real output from engine 0.2.0, ruleset `MAHJONG_GENERAL_BASIC`, run on 2026-12-29. Each line-up played 10,000 independent hands on the same seeds, 2026 to 12025. Ranges are 95% Wilson intervals.

| Line-up (seats 0-3) | Self-draw win | Win on a discard | Draw | Mean discards |
|---|---|---|---|---|
| Four random | 0.7% (0.5-0.9) | 2.9% (2.6-3.3) | 96.4% (96.0-96.7) | 90.7 |
| Four heuristic | 20.8% (20.1-21.6) | 78.0% (77.1-78.8) | 1.2% (1.0-1.4) | 48.9 |
| Heuristic, random, heuristic, random | 18.8% (18.1-19.6) | 73.0% (72.1-73.9) | 8.2% (7.6-8.7) | 58.0 |

Mixed line-up, by seat:

| Seat | Agent | Hands won | Discarded the winning tile |
|---|---|---|---|
| 0 | heuristic | 46.2% (45.3-47.2) | 1,102 |
| 1 | random | 0.2% (0.1-0.3) | 2,497 |
| 2 | heuristic | 45.2% (44.2-46.1) | 1,170 |
| 3 | random | 0.2% (0.1-0.3) | 2,533 |

## Position matters

With four identical heuristic bots, win rate depends on the distance from the dealer:

| Position | Hands won |
|---|---|
| Dealer | 25.8% (25.0-26.7) |
| Next player | 25.2% (24.3-26.0) |
| Across | 25.0% (24.2-25.9) |
| Last to act | 22.8% (22.0-23.7) |

Later comparisons must rotate agents through every seat and dealer position, or this will look like a difference in skill.

## Checks

- All 30,000 hands finished, with no invalid actions and no tile-conservation or legality failures.
- All 30,000 were replayed from seed and actions, matching every state and result. They were played on Python 3.13 and replayed on 3.11.

## Limitations

- Clean simulations do not prove the rules are right. That rests on the rule tests and the guide.
- The bots are weak. The heuristic ignores opponents and melds at every chance, so these rates do not describe human play.
- Line-ups were not rotated through seats, and hands are independent.

## Reproduce

```bash
python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --agents random,random,random,random --output runs/random
```

```bash
python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --agents heuristic,heuristic,heuristic,heuristic --output runs/heuristic
```

```bash
python -m mahjongbench.cli simulate --hands 10000 --seed 2026 --agents heuristic,random,heuristic,random --output runs/mixed
```
