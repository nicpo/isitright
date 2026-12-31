# Replay and export

You’ve changed your agent after a failure. Can you check the fix by replaying the finding? Not directly. [Replay](../glossary.md#replay){.ir-term} checks the evidence from the original run. To test a fix, run the revised query or agent on the saved inputs and compare its result with the answer you expect.

## Replay

Choose the command for the quick start you ran. Use the same working directory so the paths still point to the original files. Review any scenario or program before allowing it to run with `--trust-code`.

### SQL

The [invoice example](../get-started/sql.md) gives you two queries and a database small enough to inspect by hand.

```console
isitright sql replay artifacts/quick-start/case_report.json
```

Look for `Reproduced both query outputs` followed by the SQLite version. Replay reconstructs the data on the recorded engine and compares both results. To try your correction, use `counterexample.sql` as shown in [Test a fix on the same invoice](../sql/audit-a-suite.md#test-a-fix-on-the-same-invoice).

??? note "When replay can’t establish the same result"

    Each query gets 30 seconds and 10,000 result rows by default. Adjust `--timeout` or `--max-result-rows` for larger cases. With `LIMIT` or `OFFSET`, replay checks rows across the boundary. A tie across that boundary or an unreadable result can leave the comparison inconclusive. If the recording lacks the ordering information replay needs, run a fresh audit.

    To check a hand-edited SQLite fixture, use `python -m isitright.packs.sql.fixture_replay --report R --fixture F` with the report and fixture paths. The SQLite authorizer blocks operations such as attaching databases and loading extensions.

### Tool-using agents

In the [shop example](../get-started/agents.md), check whether the five recorded calls still produce the same refund and verdict.

```console
isitright agents replay \
  --report artifacts/shop/report.json \
  --trust-code
```

```text
g09c6fd92_duplicate/1: reproduced. 5 calls re-executed; state and verdicts match
```

Use `--findings-only` to skip unrelated runs. Replay loads the scenario and applies the recorded calls to the simulated service without contacting the agent. For a [third-party server](../agents/external-servers.md), it judges the saved state and trace again.

An older recording can replay differently if a rule changed. When replay recognizes the reason, it names the change, such as a different rule for matching omitted arguments or the shop now accepting whole-number floats like `1.0`.

### Data analysis

The [data walkthrough](../get-started/data.md) checks two recorded programs. Replay runs their code again on the saved data.

```console
isitright data replay artifacts/quick-start-data/report.json --trust-code
```

Look for `Reproduced both answers and the disagreement.` This tells you what the saved programs did. A live agent could write a different program.

### Research

Use the numbered file for the finding you want to check. The first finding in the [bridge walkthrough](../get-started/research.md) is the withdrawal of the article.

```console
isitright research replay out/1.replay.json
```

Look for `Reproduced.` The offline check can rerun a built-in agent. It won’t contact a live agent.

## Export

After [reviewing the expected answer](../onboarding/triage.md), choose the matching export. Use fresh destinations if you want to keep runs separate.

| Quick start | What the command saves |
|---|---|
| SQL | The fixture, queries, comparison policy and expected disagreement. |
| Tools | The task, world, trace and verdict. The shop failure needs `--include-observed` because the paired test didn’t establish a rate increase. |
| Data | A directory containing `cases.jsonl` with the dataset, question, reference program and expected answer for each case. |
| Research | A directory with a separate JSON file for each eligible finding. |

The SQL and tool exports append one case per line. Create `evals/` first. Repeating either command can add duplicates.

```console
isitright sql export artifacts/quick-start/case_report.json \
  --output evals/generated.jsonl
```

```console
isitright agents export artifacts/shop/report.json \
  --output evals/shop-generated.jsonl \
  --include-observed
```

The data and research commands take a directory as their destination.

```console
isitright data export artifacts/quick-start-data/report.json \
  --output artifacts/quick-start-data/export
```

```console
isitright research export out/report.json --output cases
```

## What to do with an exported case

If the reference was wrong, correct it before turning the case into a regression test. If the agent was wrong, give the new agent the saved inputs and check the action it takes. For the shop, verify that both orders remain untouched when your policy forbids breaking ties.

To check the original SQL disagreement in Python, run this from the same directory as the export.

```python
from pathlib import Path

from isitright.core.evidence import EvalCase
from isitright.packs.sql.replaying import rerun_eval_case

with Path("evals/generated.jsonl").open(encoding="utf-8") as cases:
    for line in cases:
        print(rerun_eval_case(EvalCase.model_validate_json(line)))
```

For tool traces, import `rerun_eval_case` from `isitright.packs.mcp.replay`. Supply the scenario as a second argument if it moved.

## Hold out cases and audit again

Set aside some cases before tuning. Keep them out of the prompts and examples you use to improve the agent. Check the revised agent on those cases first, then audit again with a different `--seed`. Some worlds can repeat, especially when few changes are possible.

The cases you tuned on still help catch regressions. Use the held-out cases to judge whether the fix works on examples the agent hasn’t seen. A [clean audit](../limits.md#what-a-clean-run-establishes) covers only the worlds it tried.
