# Subjects

If an agent writes a query that gives a different answer from the reference on a different database, would it make the same mistake if it saw those rows first? The answer depends on what the audit ran again. The *subject* is the query, program, recording or agent you chose to test.

## Which one am I using?

Look for `subject_kind` in the case report. Then check what stayed fixed when the data changed.

| Audit | `subject_kind` | What runs on the changed data |
|---|---|---|
| [SQL query pair](../sql/index.md) | `ARTIFACT` | The query runs on a new database. Its result can change, but the SQL stays fixed. |
| [Recorded data analysis](../data/run.md#a-recorded-program) | `FROZEN_ARTIFACT` | The saved Python runs on changed files and can calculate a different answer. |
| [Recorded research run](../research/connect.md#subjects) | `FROZEN_ARTIFACT` | The audit repeats the searches and checks the saved answer and citations against the changed documents. The answer stays fixed. |
| [Tool-using agent](../agents/run-your-agent.md), [live data analysis](../data/run.md#test-the-agent-on-the-changed-files) or [research agent](../research/connect.md) | `AGENT` | The agent can choose new actions, write different code or revise its answer. Built-in research agents also run again. |

!!! example "Scenario: An average with a missing amount"

    A saved program divides total sales by the number of orders. On two orders, one worth 25 and one with no amount, it gives 12.5. The reference excludes missing amounts and gives 25.

    That result tells you what the saved calculation does. To see whether the agent would notice the blank and change the calculation, [run it on the changed files](../data/run.md#test-the-agent-on-the-changed-files).

## Costs and noise

Rechecking a saved program avoids calling the model that wrote it. The program still needs time and memory, and a query run on a paid service can incur charges.

A live agent can behave differently on identical inputs. If you need to know how often it fails, compare [fresh runs on the original and changed cases](live-agents.md#sequential-testing-per-world). Set a [budget](live-agents.md#budgets) before starting a paid run.
