"""Command line: simulate hands and verify replays."""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from .agents import AGENTS
from .engine import IllegalAction
from .simulation import SimulationError, simulate, verify_file


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(prog="mahjongbench")
    commands = parser.add_subparsers(dest="command", required=True)

    sim = commands.add_parser("simulate", help="play independent hands on consecutive seeds")
    sim.add_argument("--hands", type=int, default=1)
    sim.add_argument("--seed", type=int, required=True, help="seed of the first hand")
    sim.add_argument(
        "--agents",
        default="random,random,random,random",
        help=f"four names for seats 0-3, from: {', '.join(AGENTS)}",
    )
    sim.add_argument("--output", type=Path, required=True, help="new directory for the results")

    rep = commands.add_parser("replay", help="replay recorded hands and verify every state")
    rep.add_argument("file", type=Path)

    for command in (sim, rep):
        command.add_argument("--jobs", type=int, help="worker processes (default: all CPUs)")

    args = parser.parse_args(argv)
    try:
        if args.command == "replay":
            print(f"{verify_file(args.file, args.jobs)} hands replayed and verified")
            return 0
        summary = simulate(args.hands, args.seed, args.agents.split(","), args.output, args.jobs)
    except (SimulationError, IllegalAction, ValueError, KeyError, OSError) as error:
        print(f"error: {error!r}", file=sys.stderr)
        return 1
    print(f"{summary['hands']} hands: {summary['outcomes']}")
    for seat, s in enumerate(summary["seats"]):
        print(f"seat {seat} {s['agent']}: {s['wins']} wins, dealt in {s['dealt_in']}")
    print(f"written to {args.output}")
    return 0


if __name__ == "__main__":
    sys.exit(main())
