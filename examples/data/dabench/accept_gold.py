"""Accept a gold program only if it reproduces the benchmark's recorded answer.

For each built task, run the gold program through the data host on the unmutated data and compare
each of the benchmark's ``common_answers`` with the program's values of the same name:

- a label written without a decimal point is a count and must be equal;
- a label written with a decimal point is a rounded measurement: the gold value must be within half
  a unit in the last place of the precision the question states for that answer, else of the
  label's own decimals;
- all the values for a name are compared. Where the label's values are distinct, each needs a
  different gold value, and the gold may hold further values that match a label, and no other
  value. Where the label repeats a value, the gold holds as many values, matched one to one;
- names the gold reports and the label lacks are not judged (a label lists only some of the
  answers a question asks for); they are listed as ``unchecked_names``.

Every question whose gold does not reproduce is listed with what differs: that is a result (the
gold, the label or the question may be wrong), not something to hide. Writes
``gold_acceptance.json``.

    python accept_gold.py <dabench data dir> <tasks dir> <out json>
"""

from __future__ import annotations

import json
import sys
from pathlib import Path

from isitright.packs.data.audit import AuditConfig, DataAudit
from isitright.packs.data.comparison import (
    AnswerPolicy,
    DataComparator,
    decimals_named,
    decimals_per_answer,
    normal_name,
    to_value,
)
from isitright.packs.data.task import load_task


def label_answers(pairs: list[list[str]]) -> dict[str, list[str]]:
    grouped: dict[str, list[str]] = {}
    for name, value in pairs:
        grouped.setdefault(normal_name(str(name)), []).append(str(value))
    return grouped


def flatten(answer: object, out: dict[str, list[object]]) -> None:
    """Gold answers may nest or be a list of groups (per-continent): collect every named value."""
    if isinstance(answer, list):
        for item in answer:
            flatten(item, out)
    elif isinstance(answer, dict):
        for name, value in answer.items():
            if isinstance(value, dict):
                flatten(value, out)
            else:
                out.setdefault(normal_name(str(name)), []).append(to_value(value))


def decimals_of(text: str) -> int:
    number = text.strip().rstrip("%")
    return len(number.split(".")[1]) if "." in number else 0


def stated_decimals(question: str, name: str) -> int | None:
    """The decimals the question states for one answer: those attached to its name, else the only
    number of decimals the question names at all."""
    resolved = decimals_per_answer(question)
    if name in resolved:
        return resolved[name]
    named = decimals_named(question)
    return named[0] if len(named) == 1 else None


def matches(label: str, actual: object, stated: int | None) -> bool:
    expected = to_value(label)
    if isinstance(expected, float):
        if "." not in label:  # a count
            policy = AnswerPolicy(abs_tol=0.0, rel_tol=0.0, basis="a count is exact")
        else:
            places = decimals_of(label) if stated is None else stated
            policy = AnswerPolicy(
                abs_tol=0.5 * 10.0**-places,
                rel_tol=0.0,
                ulps=2,
                basis=f"half a unit in decimal place {places}",
            )
    else:
        policy = AnswerPolicy(text="normalized")
    return DataComparator(policy).compare(expected, actual).matches


def each_has_its_own(labels: list[str], values: list[object], stated: int | None) -> bool:
    """Whether every label can be matched with a value no other label is matched with."""
    owner: dict[int, int] = {}

    def place(i: int, seen: set[int]) -> bool:
        for j, value in enumerate(values):
            if j not in seen and matches(labels[i], value, stated):
                seen.add(j)
                if j not in owner or place(owner[j], seen):
                    owner[j] = i
                    return True
        return False

    return all(place(i, set()) for i in range(len(labels)))


def differences_for(
    name: str, labels: list[str], have: list[object], stated: int | None
) -> list[str]:
    """What keeps the gold's values for one name from reproducing the label's."""
    if labels == [""] and have == [[]]:
        return []  # the label's empty answer is an empty list here
    if len(labels) == 1 and len(have) == 1 and isinstance(have[0], list):  # "a, b" for a list
        wanted = sorted(v.strip() for v in labels[0].split(",") if v.strip())
        if wanted == sorted(map(str, have[0])):
            return []
    if len({str(to_value(v)).casefold() for v in labels}) < len(labels):
        # a label that repeats a value lists every one: as many values, matched one to one
        if len(labels) == len(have) and each_has_its_own(labels, have, stated):
            return []
    else:
        # a repeated value is one observation: it cannot stand for two labels that overlap
        distinct = [value for i, value in enumerate(have) if value not in have[:i]]
        if each_has_its_own(labels, distinct, stated) and all(
            any(matches(v, value, stated) for v in labels) for value in have
        ):
            return []
    return [f"{name}: labels {labels}, gold {have}"]


def accept(data: Path, tasks: Path) -> list[dict[str, object]]:
    labels = {}
    for line in (data / "da-dev-labels.jsonl").read_text(encoding="utf-8").splitlines():
        row = json.loads(line)
        labels[row["id"]] = row["common_answers"]
    results = []
    for directory in sorted(tasks.iterdir(), key=lambda p: int(p.name)):
        qid = int(directory.name)
        entry: dict[str, object] = {"id": qid}
        try:
            task = load_task(directory)
            with DataAudit(task, AuditConfig(trust_code=True)) as audit:
                run = audit.host.run(task.gold, audit.prepared.base)
        except Exception as error:  # the mapper refused the data, or the task is incomplete
            entry.update(status="UNSUPPORTED", reason=f"{type(error).__name__}: {error}"[:300])
            results.append(entry)
            continue
        if run.status != "ok":
            entry.update(
                status="GOLD_DOES_NOT_RUN",
                reason=f"{run.status}: {run.error[-300:]} {run.violations[:3]} {run.stderr[-200:]}",
            )
            results.append(entry)
            continue
        got: dict[str, list[object]] = {}
        flatten(run.answer()[0], got)
        wanted = label_answers(labels[qid])
        differences = []
        for name, values in wanted.items():
            if name not in got:
                differences.append(f"{name}: not in the gold answer")
                continue
            stated = stated_decimals(task.question, name)
            differences += differences_for(name, values, got[name], stated)
        entry.update(
            status="ACCEPTED" if not differences else "NOT_REPRODUCED",
            differences=differences,
            unchecked_names=sorted(set(got) - set(wanted)),
            gold_answer=run.answer()[0],
            library_versions=run.versions,
        )
        results.append(entry)
    return results


if __name__ == "__main__":
    summary = accept(Path(sys.argv[1]), Path(sys.argv[2]))
    Path(sys.argv[3]).write_text(
        json.dumps(summary, indent=2, default=str) + "\n", encoding="utf-8"
    )
    counts: dict[str, int] = {}
    for item in summary:
        counts[str(item["status"])] = counts.get(str(item["status"]), 0) + 1
    print(counts)
