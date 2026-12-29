# Proposed fixture: pending owner review
"""Write the constructed stand-in programs as recorded programs (JSONL).

Every program is labeled ``constructed_stand_in``: constructed, not produced by an agent.

    python write_programs.py <out.jsonl> [<tasks dir>]

With a tasks directory (from build_tasks.py) every CORRECT program is first run next to the task's
gold on the original data, and nothing is written if one does not run or differs.
"""

from __future__ import annotations

import sys
from pathlib import Path

HERE = Path(__file__).parent
sys.path.insert(0, str(HERE))

from programs import CORRECT, MISTAKES  # noqa: E402

from isitright.packs.data.audit import AuditConfig, DataAudit  # noqa: E402
from isitright.packs.data.comparison import DataComparator  # noqa: E402
from isitright.packs.data.programs import ProgramSource, RecordedProgram, write_programs  # noqa: E402
from isitright.packs.data.task import load_task  # noqa: E402

NOTE = "constructed stand-in program; not an external agent's output"


def stand_ins() -> list[RecordedProgram]:
    out = []
    for task, code in sorted(CORRECT.items()):
        out.append(_program(task, "correct", code))
    for task, kind, old, new in MISTAKES:
        code = CORRECT[task]
        if code.count(old) != 1:
            raise SystemExit(f"{task} {kind}: {old!r} occurs {code.count(old)} times")
        out.append(_program(task, kind, code.replace(old, new)))
    return out


def check_correct(tasks: Path) -> list[str]:
    """The CORRECT programs that do not reproduce their task's gold on the original data."""
    problems = []
    for qid, code in sorted(CORRECT.items()):
        directory = tasks / str(qid)
        if not (directory / "task.yaml").is_file():
            problems.append(f"dabench-{qid}: no task directory, not checked")
            continue
        task = load_task(directory)
        with DataAudit(task, AuditConfig(trust_code=True)) as audit:
            gold = audit.host.run(task.gold, audit.prepared.base)
            mine = audit.host.run(code, audit.prepared.base)
        if gold.status != "ok" or mine.status != "ok":
            problems.append(
                f"dabench-{qid}: does not run (gold {gold.status}, program {mine.status})"
            )
            continue
        outcome = DataComparator(task.policy).compare(gold.answer()[0], mine.answer()[0])
        if not outcome.matches:
            problems.append(f"dabench-{qid}: differs from the gold: {outcome.difference}")
    return problems


def _program(task: int, kind: str, code: str) -> RecordedProgram:
    return RecordedProgram(
        task_id=f"dabench-{task}",
        program_id=kind,
        code=code,
        source=ProgramSource(kind="constructed_stand_in", agent="constructed", note=NOTE),
    )


def main() -> int:
    programs = stand_ins()
    if len(sys.argv) > 2:
        problems = check_correct(Path(sys.argv[2]))
        if problems:
            print("\n".join(problems), file=sys.stderr)
            return 1
        print(f"{len(CORRECT)} correct programs match their gold on the original data")
    write_programs(Path(sys.argv[1]), programs)
    print(f"wrote {len(programs)} programs")
    return 0


if __name__ == "__main__":
    sys.exit(main())
