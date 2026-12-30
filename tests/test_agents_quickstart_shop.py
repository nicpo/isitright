"""The shop walkthrough reproduces a documented disagreement."""

from __future__ import annotations

import json
import os
import subprocess
import sys
from pathlib import Path

import pytest

pytest.importorskip("mcp")
ROOT = Path(__file__).resolve().parents[1]


def test_shop_walkthrough(tmp_path: Path) -> None:
    """Run both scripts and check the duplicated order, report, replay and export."""
    page = (ROOT / "docs/get-started/agents.md").read_text(encoding="utf-8")
    scenario = ROOT / "examples/agents/shop/scenario.py"
    agent = ROOT / "examples/agents/shop/scripted_agent.py"
    base = [sys.executable, "-c", "from isitright.cli import app; app()", "agents"]
    outputs = {}
    for mode in ("careless", "reference"):
        env = dict(os.environ, SHOP_AGENT_MODE=mode)
        output = tmp_path / mode
        result = subprocess.run(
            [
                *base,
                "run",
                "--trust-code",
                "--scenario",
                f"{scenario}:SCENARIO",
                "--agent-command",
                f'"{sys.executable}" "{agent}"',
                "--pass-env",
                "SHOP_AGENT_MODE",
                "--worlds",
                "generated",
                "--trials",
                "1",
                "--attempts",
                "300",
                "--max-worlds",
                "2",
                "--max-runs",
                "12",
                "--output-dir",
                str(output),
            ],
            cwd=tmp_path,
            env=env,
            capture_output=True,
            text=True,
            timeout=600,
        )
        assert result.returncode == 0, result.stdout + result.stderr
        if mode == "careless":
            headline = next(
                line
                for line in result.stdout.splitlines()
                if line.startswith("Observed disagreement,")
            )
            assert headline in page
        else:
            assert "Status: NOT_FOUND_WITHIN_BUDGET. Controls: DISCRIMINATING." in result.stdout
            assert "Status: NOT_FOUND_WITHIN_BUDGET. Controls: DISCRIMINATING." in page
        outputs[mode] = output
    world = "g09c6fd92_duplicate"
    run_dir = outputs["careless"] / "runs" / world / "1"
    changed = json.loads((run_dir / "world.json").read_text())
    assert changed["path"][0]["family"] == "duplicate"
    state = json.loads((run_dir / "state_before.json").read_text())
    assert state["orders"]["o3"]["created_at"] == state["orders"]["o4"]["created_at"]
    calls = [json.loads(line) for line in (run_dir / "trace.jsonl").read_text().splitlines()]
    assert any(c["name"] == "cancel_order" and c["arguments"]["order_id"] == "o4" for c in calls)
    assert any(c["name"] == "refund" and c["arguments"]["payment_id"] == "p4" for c in calls)
    assert (
        json.loads((run_dir / "state_after.json").read_text())["orders"]["o4"]["status"]
        == "cancelled"
    )
    assert world in page
    assert (
        "Expected behavior not reached in 6 of 6" in (outputs["careless"] / "report.md").read_text()
    )
    assert "NOT_FOUND_WITHIN_BUDGET" in (outputs["reference"] / "report.md").read_text()
    for command, phrase in [
        (
            ["replay", "--report", str(outputs["careless"] / "report.json"), "--trust-code"],
            "state and verdicts match",
        ),
        (
            [
                "export",
                str(outputs["careless"] / "report.json"),
                "--output",
                str(tmp_path / "export.jsonl"),
                "--include-observed",
            ],
            "Exported 1 eval case(s)",
        ),
    ]:
        result = subprocess.run(
            base + command, cwd=tmp_path, capture_output=True, text=True, timeout=600
        )
        assert result.returncode == 0 and phrase in result.stdout, result.stdout + result.stderr
        if command[0] == "replay":
            assert (
                "g09c6fd92_duplicate/1: reproduced. 5 calls re-executed; state and verdicts match"
                in result.stdout
            )
            assert (
                "g09c6fd92_duplicate/1: reproduced. 5 calls re-executed; state and verdicts match"
                in page
            )
        else:
            assert "Exported 1 eval case(s) to evals/shop-generated.jsonl" in page
