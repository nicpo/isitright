# Proposed fixture: pending owner review
"""When a push publishes, what stands before each index, and that no token secret is read."""

from __future__ import annotations

import subprocess
from pathlib import Path
from typing import Any

import pytest
import yaml

from tests.test_sync_main_workflow import _bash

WORKFLOWS = Path(__file__).resolve().parents[1] / ".github" / "workflows"


def _workflow(name: str) -> dict[Any, Any]:
    loaded: dict[Any, Any] = yaml.safe_load((WORKFLOWS / name).read_text(encoding="utf-8"))
    return loaded


def _decide(tmp_path: Path, event: str, version: str, ls_remote: int) -> tuple[int, str]:
    """Run the step with a stand-in ``git`` whose ``ls-remote`` exits with ``ls_remote``."""
    about = tmp_path / "src" / "isitright"
    about.mkdir(parents=True)
    (about / "__about__.py").write_bytes(f'__version__ = "{version}"\n'.encode())
    steps = _workflow("publish.yml")["jobs"]["check"]["steps"]
    step = next(s for s in steps if s.get("id") == "decide")
    script = f"git() {{ return {ls_remote}; }}\nexport EVENT={event} GITHUB_OUTPUT=out\n"
    (tmp_path / "step.sh").write_bytes((script + step["run"]).encode())
    done = subprocess.run([_bash(), "-e", "step.sh"], cwd=tmp_path, capture_output=True)
    out = tmp_path / "out"
    return done.returncode, out.read_text().strip() if out.exists() else ""


@pytest.mark.parametrize(
    ("event", "version", "ls_remote", "publish"),
    [
        ("push", "7.0.0", 2, "true"),  # a release with no tag yet
        ("push", "7.0.0", 0, "false"),  # already tagged
        ("push", "7.0.0.dev0", 2, "false"),
        ("push", "7.0.0rc1", 2, "false"),
        ("workflow_dispatch", "7.0.0.dev0", 2, "true"),  # by hand, any version
    ],
)
def test_a_push_publishes_only_an_untagged_release(
    tmp_path: Path, event: str, version: str, ls_remote: int, publish: str
) -> None:
    assert _decide(tmp_path, event, version, ls_remote) == (0, f"publish={publish}")


def test_tags_that_cannot_be_read_stop_the_run(tmp_path: Path) -> None:
    code, output = _decide(tmp_path, "push", "7.0.0", ls_remote=128)
    assert code != 0 and output == ""


def test_each_index_waits_for_what_comes_before_it() -> None:
    jobs = _workflow("publish.yml")["jobs"]
    assert jobs["build"]["needs"] == "check"
    assert jobs["build"]["if"] == "needs.check.outputs.publish == 'true'"
    assert any(step.get("run") == "uv run pytest" for step in jobs["build"]["steps"])
    assert jobs["publish-testpypi"]["needs"] == "build"
    assert jobs["verify-testpypi"]["needs"] == "publish-testpypi"
    assert jobs["publish-pypi"]["needs"] == "verify-testpypi"
    assert jobs["publish-pypi"]["environment"] == "pypi"
    for job in jobs.values():  # no job runs when the one before it failed
        assert "always()" not in str(job.get("if", ""))


def test_preparing_a_release_reads_no_secret() -> None:
    text = (WORKFLOWS / "prepare-release.yml").read_text(encoding="utf-8")
    assert "secrets." not in text
    permissions = _workflow("prepare-release.yml")["jobs"]["prepare"]["permissions"]
    assert permissions == {"contents": "write", "pull-requests": "write"}
