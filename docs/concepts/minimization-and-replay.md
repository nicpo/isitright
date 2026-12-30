# Minimization and replay

When an audit finds a disagreement, it removes everything you don’t need to see it. In the [SQLite walkthrough](../get-started/sql.md#step-3-explain-the-difference), two queries agree on what customers owe across three invoices. The audit adds a fourth invoice with no recorded payment, and the queries disagree. The example it asks you to inspect contains just two of the four.

## Minimization

This process is called *minimization*. These are the two invoices that remain.

| Invoice | Total | Amount paid | Why it matters |
|---|---:|---:|---|
| 3 | 80 | 10 | Both queries count the outstanding 70. |
| 4 | 100 | `NULL` | Only the agent’s query includes the extra 100. |

The audit tries removing rows and checks the difference again. It can keep this smaller example because both queries still run, their values still differ and the rows still pass the required checks. It doesn’t promise that no smaller example exists.

If the original finding earned `DOMAIN_VALIDATED`, the smaller one must keep that tier. Even deleting an unrelated row is a change that needs [coverage](validity-and-fidelity.md#what-covers-a-change). When `kept_domain_tier` is true, that requirement can explain why more rows remain than you expected.

## One world per finding

The records, outputs, validity checks and replay instructions should describe the same example. In the JSON report, `world_fingerprint` identifies that world and `built_from` records which world supplied each part of the evidence. The [report format](../reference/report.md#one-world-per-finding) checks that they agree.

| Audit | When does the smaller example work? |
|---|---|
| SQL | The same kind of disagreement survives. A query error can’t replace a difference in values. If only the larger example reproduces on the target data warehouse, check that confirmed example. |
| Data analysis | The disagreement survives on the remaining rows. A mean based on one known amount may still need your review. [Set a row count](../data.md#constraints) if the task requires more data. |
| Tool-using agent | A shorter sequence of changes still exposes the mistake when the agent runs again. If the original had a rate increase, the shorter version must establish one too. |
| Research | The smaller collection preserves the reason for the finding. Removing support can change what the agent should say, so the audit [checks the expected response again](../reference/research-changes.md). |

??? note "Why the report kept a longer path"

    For tool-using agents, `--minimize` is optional because it uses additional runs. The audit tests subsets of the changes and checks each remaining change individually before claiming the path is minimal. It uses the baseline failure rate, bounded between 5% and 50%, to account for occasional failures.

    Too few judged runs (`INSUFFICIENT_JUDGED`), uncertain validity (`INDETERMINATE_WORLD`) or an exhausted budget (`OUT_OF_RUNS`) can prevent a decision. If the shorter path is tested as a separate world, look at `minimization.adopted` or `minimization.not_adopted` to see which evidence the audit kept.

    A change can also disappear because a later edit overwrote it or the affected row was removed. The `mutation_path` lists changes whose effects remain, so it can be empty. The original search path in `minimization.searched_path` explains how the search got there. [Read how mutations are named](../reference/report.md#which-mutations-a-finding-names).

## Replay

A [replay](../glossary.md#replay){.ir-term} checks saved evidence without repeating the search. What gets repeated depends on the pack.

| Saved finding | What replay checks |
|---|---|
| [SQL](../get-started/sql.md) | Rebuild the database from the saved rows and compare both query outputs. |
| [Tool-using agent](../get-started/agents.md#step-5-replay-and-export-the-finding) | Repeat the recorded calls against the simulated service and compare the final state and verdicts. For a third-party server, recheck the saved state and trace. |
| [Recorded data program](../get-started/data.md#step-4-replay-and-export) | Run the saved calculations on the changed files and check both answers. |
| [Research](../get-started/research.md) | Recheck the saved evidence offline. A built-in agent can run again. A live agent won’t be called. |

If you’ve changed your agent, run a new audit to test the fix. Replaying the old calls can tell you why the original run failed even when the updated agent would choose different calls.

## Export as an eval case

Once you’ve checked the expected outcome, [export the finding](../guides/replay-and-export.md#export) to keep it as a regression case. For the shop walkthrough, use `--include-observed` because the audit recorded a failure without establishing a higher failure rate. [Hold out some examples](../guides/replay-and-export.md#hold-out-cases-and-audit-again) so you can check a fix on cases you didn’t use to develop it.

## Reproducibility

Keep the report and replay files together. A seed guides another search, while replay starts from the saved world. Changes to an engine, a tool’s matching rules or the service can still change the result. If a replay differs, check the recorded versions and the [reason replay gives](../guides/replay-and-export.md#replay).
