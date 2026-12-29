import copy
import csv
import json

import pytest

from mahjongbench.agents import AGENTS, HeuristicAgent, RandomAgent
from mahjongbench.cli import main
from mahjongbench.engine import IllegalAction
from mahjongbench.simulation import SimulationError, play_hand, verify_replay
from mahjongbench.tiles import seeded_rng


def bots(seed, names=("random", "heuristic") * 2):
    return [AGENTS[n](seeded_rng(seed, f"bot:{i}")) for i, n in enumerate(names)]


@pytest.fixture(scope="module")
def run(tmp_path_factory):
    out = tmp_path_factory.mktemp("sim") / "run"
    args = ["--hands", "30", "--seed", "100", "--agents", "random,heuristic,random,heuristic"]
    assert main(["simulate", *args, "--output", str(out), "--jobs", "2"]) == 0
    return out


def test_export(run):
    rows = list(csv.DictReader((run / "hands.csv").open()))
    records = [json.loads(line) for line in (run / "replay.jsonl").open()]
    summary = json.loads((run / "summary.json").read_text())
    assert [int(r["seed"]) for r in rows] == [r["seed"] for r in records] == list(range(100, 130))
    assert sum(summary["outcomes"].values()) == 30
    assert sum(s["wins"] for s in summary["seats"]) == sum(r["outcome"] != "draw" for r in rows)
    assert sum(s["dealt_in"] for s in summary["seats"]) == summary["outcomes"]["win_discard"]
    for row, record in zip(rows, records):
        assert row["ruleset"] == "MAHJONG_GENERAL_BASIC"
        assert row["outcome"] == record["result"]["outcome"]
        assert int(row["actions"]) == len(record["actions"])
        if row["winner"]:
            assert row["winner_agent"] == row[f"seat{row['winner']}_agent"]


def test_replay_command(run, capsys):
    assert main(["replay", str(run / "replay.jsonl")]) == 0
    assert "30 hands" in capsys.readouterr().out


def test_same_seed_gives_the_same_run_with_any_job_count(run, tmp_path):
    out = tmp_path / "run"
    args = ["--hands", "30", "--seed", "100", "--agents", "random,heuristic,random,heuristic"]
    assert main(["simulate", *args, "--output", str(out), "--jobs", "1"]) == 0
    for name in ("replay.jsonl", "summary.json"):
        assert (out / name).read_bytes() == (run / name).read_bytes()

    def rows(path):
        return [{**r, "duration_ms": None} for r in csv.DictReader((path / "hands.csv").open())]

    assert rows(out) == rows(run)


def test_existing_output_is_never_overwritten(run, capsys):
    before = (run / "hands.csv").read_bytes()
    assert main(["simulate", "--seed", "1", "--output", str(run)]) == 1
    assert (run / "hands.csv").read_bytes() == before


@pytest.mark.parametrize("args", [
    ["--hands", "0"], ["--agents", "random"], ["--agents", "random,random,random,gpt"],
])
def test_bad_options_are_reported(args, tmp_path, capsys):
    out = tmp_path / "x"
    assert main(["simulate", "--seed", "1", "--output", str(out), *args]) == 1
    assert not out.exists() and "error" in capsys.readouterr().err


def test_empty_replay_is_an_error(tmp_path, capsys):
    (tmp_path / "empty.jsonl").touch()
    assert main(["replay", str(tmp_path / "empty.jsonl")]) == 1


def test_tampered_replays_are_rejected():
    record = play_hand(7, bots(7))
    verify_replay(record)

    def tamper(change):
        bad = copy.deepcopy(record)
        change(bad)
        with pytest.raises((SimulationError, IllegalAction)):
            verify_replay(bad)

    tamper(lambda r: r.update(seed=8))
    tamper(lambda r: r.update(engine_version="0"))
    tamper(lambda r: r.update(ruleset="MCR"))
    tamper(lambda r: r["actions"].pop())
    tamper(lambda r: r["actions"].pop(3))
    tamper(lambda r: r["actions"][5].update(state="0" * 16))
    tamper(lambda r: r["result"].update(outcome="other"))


class Scripted:
    """Gives some bad answers to each question, then plays like the heuristic."""

    def __init__(self, bad):
        self.bad, self.left, self.last = bad, [], None

    def choose(self, observation):
        if observation is not self.last:
            self.last, self.left = observation, list(self.bad)
        return self.left.pop(0) if self.left else HeuristicAgent(None).choose(observation)


def test_invalid_answers_are_recorded_and_asked_again():
    clean = play_hand(7, bots(7, ["heuristic"] * 4))
    record = play_hand(7, [Scripted([999, "discard 5m"]), *bots(7, ["heuristic"] * 4)[1:]])
    asked = sum(a["seat"] == 0 for a in clean["actions"])
    assert asked and len(record["invalid_actions"]) == 2 * asked
    assert record["actions"] == clean["actions"]


@pytest.mark.parametrize("bad", [None, True, -1, 1.0, 10**6])
def test_repeated_invalid_answers_abort_the_hand(bad):
    with pytest.raises(SimulationError, match="invalid answers"):
        play_hand(7, [Scripted([bad] * 3)] * 4)


def test_bot_randomness_does_not_touch_the_wall():
    a = play_hand(7, [RandomAgent(seeded_rng(1, "bot:0"))] * 4)
    b = play_hand(7, [RandomAgent(seeded_rng(2, "bot:0"))] * 4)
    assert a["start_state"] == b["start_state"] and a["actions"] != b["actions"]
