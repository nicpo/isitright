"""The steps of "Sync main into develop", run in bash with stand-ins for ``git`` and ``gh``.

The stand-ins' refusal messages are written for these tests; they are not recorded from GitHub.
"""

from __future__ import annotations

import os
import shutil
import subprocess
import sys
from dataclasses import dataclass
from pathlib import Path
from typing import Any

import pytest
import yaml

WORKFLOW = Path(__file__).resolve().parents[1] / ".github" / "workflows" / "sync-main.yml"
PUBLISH = "Push the sync branch, open the pull request, turn on auto-merge"
DECIDE = "Decide whether develop needs main"
BRANCH = "sync/main-abc1234-into-develop"
URL = "https://github.com/owner/repo/pull/7"

STUBS = r"""
git() {
  echo "git $*" >> "$CALLS"
  case "$1" in
    rev-parse) echo abc1234def ;;
    merge-base) return 1 ;;
    merge-tree) return "$MERGE_TREE" ;;
    ls-remote) return "$LS_REMOTE" ;;
    push) ;;
    *) return 99 ;;
  esac
}
gh() {
  echo "gh $*" >> "$CALLS"
  case "$1 $2" in
    "pr list") echo "$OPEN_PR" ;;
    "pr create")
      if [ -n "$CREATE_ERROR" ]; then echo "$CREATE_ERROR" >&2; return 1; fi
      echo "$PR_URL" ;;
    "pr view") echo "$AUTO_ON" ;;
    "pr merge")
      if [ -n "$MERGE_ERROR" ]; then echo "$MERGE_ERROR" >&2; return 1; fi ;;
    *) return 99 ;;
  esac
}
"""


def _workflow() -> dict[Any, Any]:
    loaded: dict[Any, Any] = yaml.safe_load(WORKFLOW.read_text(encoding="utf-8"))
    return loaded


def _step(name: str) -> dict[str, Any]:
    steps = _workflow()["jobs"]["sync"]["steps"]
    found: dict[str, Any] = next(step for step in steps if step.get("name") == name)
    return found


def _bash() -> str:
    if sys.platform != "win32":
        found = shutil.which("bash")
    else:  # the bash on PATH may be WSL's; use the one that comes with Git
        git = shutil.which("git")
        parents = Path(git).parents if git else []
        found = next(
            (str(p / "bin" / "bash.exe") for p in parents if (p / "bin" / "bash.exe").is_file()),
            None,
        )
    if found is None:
        pytest.skip("no bash")
    return found


@dataclass
class Run:
    code: int
    calls: list[str]
    summary: str
    output: str

    def called(self, prefix: str) -> list[str]:
        return [call for call in self.calls if call.startswith(prefix)]


def _run(tmp_path: Path, step: str, **settings: str) -> Run:
    script = tmp_path / "step.sh"
    script.write_bytes((STUBS + _step(step)["run"]).encode("utf-8"))
    calls, summary, output = (tmp_path / name for name in ("calls", "summary", "output"))
    env = {
        **os.environ,
        "CALLS": calls.as_posix(),
        "GITHUB_STEP_SUMMARY": summary.as_posix(),
        "GITHUB_OUTPUT": output.as_posix(),
        "GITHUB_SERVER_URL": "https://github.com",
        "GITHUB_REPOSITORY": "owner/repo",
        "BRANCH": BRANCH,
        "CLEAN": "true",
        "PR_URL": URL,
        "OPEN_PR": "",
        "LS_REMOTE": "2",
        "AUTO_ON": "false",
        "CREATE_ERROR": "",
        "MERGE_ERROR": "",
        "MERGE_TREE": "0",
        **settings,
    }
    done = subprocess.run(  # -e as GitHub runs a step
        [_bash(), "-e", script.as_posix()], env=env, capture_output=True, timeout=60, check=False
    )
    read = [p.read_text(encoding="utf-8") if p.exists() else "" for p in (calls, summary, output)]
    return Run(done.returncode, read[0].splitlines(), read[1], read[2])


def test_it_runs_on_the_built_in_token_with_two_write_permissions() -> None:
    assert _workflow()["permissions"] == {"contents": "write", "pull-requests": "write"}
    assert _step(PUBLISH)["env"]["GH_TOKEN"] == "${{ github.token }}"
    assert "secrets." not in WORKFLOW.read_text(encoding="utf-8")
    assert "env.DRY_RUN != 'true'" in _step(PUBLISH)["if"]


@pytest.mark.parametrize(("merge_tree", "clean"), [("0", "true"), ("1", "false")])
def test_the_decision_records_whether_the_merge_is_clean(
    tmp_path: Path, merge_tree: str, clean: str
) -> None:
    run = _run(tmp_path, DECIDE, MERGE_TREE=merge_tree)
    assert run.code == 0
    assert run.output.splitlines() == ["needed=true", f"branch={BRANCH}", f"clean={clean}"]


def test_a_new_release_gets_a_branch_a_pull_request_and_auto_merge(tmp_path: Path) -> None:
    run = _run(tmp_path, PUBLISH)
    assert run.code == 0
    assert run.called("git push") == [
        f"git push origin refs/remotes/origin/main:refs/heads/{BRANCH}"
    ]
    assert len(run.called("gh pr create")) == 1
    assert run.called("gh pr merge") == [f"gh pr merge --auto --merge {URL}"]
    assert URL in run.summary and "Approve workflows to run" in run.summary


@pytest.mark.parametrize(("auto_on", "merges"), [("true", 0), ("false", 1)])
def test_a_rerun_keeps_the_open_pull_request(tmp_path: Path, auto_on: str, merges: int) -> None:
    run = _run(tmp_path, PUBLISH, OPEN_PR=URL, AUTO_ON=auto_on)
    assert run.code == 0
    assert not run.called("git push") and not run.called("gh pr create")
    assert len(run.called("gh pr merge")) == merges


def test_a_sync_branch_without_a_pull_request_is_not_pushed_again(tmp_path: Path) -> None:
    run = _run(tmp_path, PUBLISH, LS_REMOTE="0")
    assert run.code == 0
    assert not run.called("git push")
    assert len(run.called("gh pr create")) == 1


def test_a_conflict_leaves_the_pull_request_for_a_manual_merge(tmp_path: Path) -> None:
    run = _run(tmp_path, PUBLISH, CLEAN="false")
    assert run.code == 0
    assert len(run.called("gh pr create")) == 1
    assert not run.called("gh pr merge")
    assert "conflict" in run.summary and "merge commit" in run.summary and URL in run.summary


def test_pull_requests_not_allowed_ends_with_a_link_to_open_it(tmp_path: Path) -> None:
    run = _run(
        tmp_path,
        PUBLISH,
        CREATE_ERROR="GitHub Actions is not permitted to create or approve pull requests",
    )
    assert run.code == 0
    assert f"https://github.com/owner/repo/compare/develop...{BRANCH}?expand=1" in run.summary
    assert "https://github.com/owner/repo/settings/actions" in run.summary
    assert not run.called("gh pr merge")


def test_auto_merge_not_allowed_ends_with_the_manual_step(tmp_path: Path) -> None:
    run = _run(tmp_path, PUBLISH, MERGE_ERROR="Auto merge is not allowed for this repository")
    assert run.code == 0
    assert URL in run.summary and "Auto-merge is off" in run.summary
    assert "https://github.com/owner/repo/settings)" in run.summary


@pytest.mark.parametrize("failing", ["CREATE_ERROR", "MERGE_ERROR"])
def test_any_other_refusal_fails_the_run(tmp_path: Path, failing: str) -> None:
    run = _run(tmp_path, PUBLISH, **{failing: "HTTP 502: Bad Gateway"})
    assert run.code == 1
    assert run.summary == ""
