"""The DABench example's scripts: what the gold acceptance lets through, the check of the
constructed programs, and the cost cap of the capture."""

from __future__ import annotations

import importlib.util
import json
import sys
from dataclasses import replace
from pathlib import Path
from types import ModuleType
from typing import Any

import pytest

from tests.data_factories import make_task
from tests.test_data_adapters import ROOT, _capture_args, _capture_module

DABENCH = ROOT / "examples" / "data" / "dabench"


def _script(name: str) -> ModuleType:
    spec = importlib.util.spec_from_file_location(f"dabench_{name}", DABENCH / f"{name}.py")
    assert spec is not None and spec.loader is not None
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


@pytest.mark.parametrize(
    ("label", "gold", "stated", "accepted"),
    [
        # a count is exact
        (["1"], ["1"], None, True),
        (["1"], ["2"], None, False),
        (["1"], ["3"], None, False),
        (["204"], ["204.4"], None, False),
        # a rounded measurement: half a unit in the last place
        (["1.00"], ["1.004"], None, True),
        (["1.00"], ["1.005"], None, True),
        (["1.00"], ["1.01"], None, False),
        (["1.00"], ["0.99"], None, False),
        # the question's precision, not the label's, where it states one
        (["2.6"], ["2.604"], 2, True),
        (["2.6"], ["2.64"], 2, False),
        (["2.6"], ["2.64"], None, True),
        (["0.1524"], ["0.15"], 2, True),
        # every value for a name is compared
        (["1"], ["1", "999"], None, False),
        (["1", "2"], ["1", "2", "999"], None, False),
        (["1", "2"], ["1"], None, False),
        # a label that lists each distinct value once allows copies of those values only
        (["1", "2"], ["2", "1", "2"], None, True),
        (["1"], ["1", "1"], None, True),
        # each label needs its own value: 1.005 is within reach of both 1.00 and 1.01
        (["1.00", "1.01", "3.00"], ["1.005", "3", "3", "3"], None, False),
        (["1.00", "1.01", "3.00"], ["1.005", "1.005", "3", "3"], None, False),
        (["1.00", "1.01", "3.00"], ["1.005", "1.005", "3"], None, False),
        (["1.00", "1.01", "3.00"], ["1.012", "1.005", "3"], None, True),
        (["1.00", "1.01", "3.00"], ["1.005", "1.012", "3", "3"], None, True),
        (["1.00", "1.01", "3.00"], ["1.012", "1.005", "3", "3"], None, True),
        # a label that repeats a value lists them all
        (["1", "1", "2"], ["1", "2", "2"], None, False),
        (["1.00", "1.00", "3.00"], ["1.004", "0.996", "3", "3"], None, False),
        (["1", "1", "2"], ["1", "1", "2", "2"], None, False),
        (["yes", "no"], ["No", "yes", "no"], None, True),
        (["yes", "no"], ["no", "maybe", "yes"], None, False),
    ],
)
def test_the_gold_acceptance_compares_every_value_at_the_stated_precision(
    label: list[str], gold: list[str], stated: int | None, accepted: bool
) -> None:
    differences = _script("accept_gold").differences_for("x", label, gold, stated)
    assert (differences == []) is accepted, differences


def test_the_gold_acceptance_reads_the_precision_from_the_question_and_names_what_it_skips(
    tmp_path: Path,
) -> None:
    task = make_task(tmp_path / "tasks" / "7")
    gold = task / "gold.py"
    gold.write_text('result = {"x": 1.004, "y": 5}\n', encoding="utf-8")
    data = tmp_path / "data"
    data.mkdir()
    row = {"id": 7, "common_answers": [["x", "1.00"]]}
    (data / "da-dev-labels.jsonl").write_text(json.dumps(row) + "\n", encoding="utf-8")
    (entry,) = _script("accept_gold").accept(data, tmp_path / "tasks")
    assert entry["status"] == "ACCEPTED", entry
    assert entry["unchecked_names"] == ["y"]


def test_a_correct_program_that_differs_from_gold_stops_the_stand_ins(
    tmp_path: Path, monkeypatch: pytest.MonkeyPatch
) -> None:
    task = make_task(tmp_path / "tasks" / "7")
    (task / "gold.py").write_text('result = {"x": 1}\n', encoding="utf-8")
    script = _script("write_programs")
    monkeypatch.setattr(script, "CORRECT", {7: 'result = {"x": 1}\n'})
    assert script.check_correct(tmp_path / "tasks") == []
    monkeypatch.setattr(script, "CORRECT", {7: 'result = {"x": 2}\n'})
    (problem,) = script.check_correct(tmp_path / "tasks")
    assert problem.startswith("dabench-7: differs from the gold")
    monkeypatch.setattr(script, "CORRECT", {7: "raise ValueError('no')\n"})
    (problem,) = script.check_correct(tmp_path / "tasks")
    assert problem.startswith("dabench-7: does not run")
    monkeypatch.setattr(script, "CORRECT", {8: 'result = {"x": 1}\n'})
    (problem,) = script.check_correct(tmp_path / "tasks")
    assert problem == "dabench-8: no task directory, not checked"
    out = tmp_path / "programs.jsonl"
    monkeypatch.setattr(script, "MISTAKES", [])
    monkeypatch.setattr(sys, "argv", ["write_programs.py", str(out), str(tmp_path / "tasks")])
    assert script.main() == 1
    assert not out.exists()


class _Scripted:
    """Stands in for the subprocess agent: returns the given runs, one per call."""

    def __init__(self, runs: list[Any]) -> None:
        self.runs, self.calls = runs, 0
        self.name, self.model = "scripted", ""

    def __call__(self, *args: Any, **kwargs: Any) -> _Scripted:
        return self

    def solve(self, question: str, directory: Path) -> Any:
        self.calls += 1
        return self.runs[self.calls - 1]


@pytest.mark.parametrize(("reported", "calls"), [(None, 1), (0.0, 2)])
def test_a_failed_call_of_unknown_cost_stops_a_capped_capture(
    reported: float | None,
    calls: int,
    monkeypatch: pytest.MonkeyPatch,
    tmp_path: Path,
    capsys: pytest.CaptureFixture[str],
) -> None:
    from isitright.packs.data.adapters import AgentRun

    make_task(tmp_path / "tasks" / "orders")
    capture = _capture_module()
    monkeypatch.setenv("PYTHONPATH", str(ROOT))  # named by --pass-env, so it has to be set
    failed = AgentRun("", None, money=reported, error="the connection dropped")
    priced = replace(failed, code="print(1)\n", answer="1", money=0.1, error=None)
    agent = _Scripted([failed, priced])
    monkeypatch.setattr(capture, "SubprocessAgent", agent)
    extra = ["--runs", "2", "--max-money", "5"]
    extra += ["--agent-kwargs", '{"usd_per_million_tokens": [3.0, 0.0]}']
    monkeypatch.setattr(sys, "argv", _capture_args(tmp_path, *extra))
    assert capture.main() == 0
    out = capsys.readouterr().out
    assert agent.calls == calls
    assert ("the cap cannot be enforced" in out) is (reported is None)
    assert "the connection dropped" in out
