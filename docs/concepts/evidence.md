# Evidence: reading an audit report

Start with the result for one eval case. If the report shows a disagreement, find the change that exposed it and check what the reference expected. If the search came up empty, [check how much it tried](#not-found-is-not-correct).

## What is being compared

In the [shop walkthrough](../get-started/agents.md#step-3-check-an-ambiguous-order), a customer asks to cancel their latest order. Two orders share the latest time. The agent cancels one, while the scenario’s reference procedure leaves both alone.

That difference is a *divergence*. Both sides saw the same changed records. The [baseline](../glossary.md#baseline){.ir-term} answers a separate question. How did the agent do when only one order was the most recent?

<span id="seven-fields-kept-apart"></span>

## What to look for in the report

The Markdown report summarizes the result. For the details behind it, look at the corresponding case in the [JSON report](../reference/report.md).

| Question | Field |
|---|---|
| What did the audit find? | `divergence_status` |
| Did the agent run again, or did the audit check saved work? | [`subject_kind`](subjects.md) |
| What determined the expected result? | [`oracles`](oracles-and-roles.md) |
| Which checks did the changed data pass? | `validity` |
| Where did the results come from? | `execution_fidelity` |
| How often did the agent fail on each version? | `stability` |
| Has anyone decided what needs fixing? | `attribution_status` |

### `divergence_status`

| Status | How to read it | What to check next |
|---|---|---|
| `COUNTEREXAMPLE_FOUND` | The audit found a disagreement. In a paired live audit, the test found evidence of a higher failure rate. | Compare the outputs and the checks the world passed. |
| `OBSERVED_FAILURE` | At least one judged run failed on a changed world. The audit hasn’t established a higher failure rate. | Inspect the run and compare it with the baseline. |
| `NOT_FOUND_WITHIN_BUDGET` | The search found no disagreement within its budget. | Which changes actually ran? |
| `INCONCLUSIVE` | The audit couldn’t settle the comparison. | Read the reason. A query might leave the order of tied rows unclear, or no changed world may have produced a judged run. |
| `UNSUPPORTED` | The input falls outside what the pack handles. | Find the unsupported feature before trying a larger budget. |

### `validity`: could that world exist?

The [validity](../glossary.md#validity){.ir-term} labels tell you what the audit checked. For example, a shop can accept two orders with identical timestamps even if your real checkout assigns a unique sequence number. Check whether the rules cover the facts your decision depends on.

### `execution_fidelity`: where did the outputs come from?

Look at `found_on` to see where the difference first appeared. A simulated service (`SIMULATED`) may handle ties differently from yours. An emulated query (`EMULATED`) may return a different answer on the intended engine. If you requested confirmation, check `verified_on` and the [verification result](../sql/confirm.md) before relying on it. The [fidelity table](validity-and-fidelity.md#execution-fidelity) explains the native modes.

### `stability`: for live agents

Compare failures out of judged runs on each side. The case gives an overview, while the finding’s `stability.sequential` records the paired test for that particular world. [Why six failures can leave a test undecided](live-agents.md#observed-failure-versus-rate-claim) explains the shop result.

### `attribution_status`

The audit leaves attribution `UNDETERMINED`. In the shop, the next question is whether your policy really requires the agent to leave both orders alone. If the policy leaves that open, settling the rule may be more useful than changing the agent.

When [reviewing a finding](../onboarding/triage.md), distinguish an agent or reference defect (`AGENT_DEFECT`, `REFERENCE_DEFECT`) from an unclear task, policy or tool contract (`AMBIGUOUS_TASK`, `POLICY_AMBIGUOUS`, `TOOL_CONTRACT_AMBIGUOUS`). If the simulated service behaves incorrectly, consider `SIMULATOR_DEFECT`.

<span id="a-finding-read-once"></span>

## Read a SQL finding

The [SQLite walkthrough](../get-started/sql.md) asks how much customers owe. Both queries return 130 on the original invoices. In `artifacts/quick-start/case_report.md`, follow the difference back to the rows that caused it.

| What you find | What it tells you |
|---|---|
| `COUNTEREXAMPLE_FOUND` | On the two remaining rows, the reference returned 70 and the agent’s query returned 170. |
| `STRUCTURAL`, `DOMAIN_VALIDATED` | SQLite accepted the rows. The supplied rules covered the changes and allowed a missing payment. |
| `NATIVE_ISOLATED` | SQLite ran both queries on a separate database. |
| `UNDETERMINED` | You still need to decide how to handle the invoice with a missing payment. |

The extra 100 is the total of that invoice. The agent included it, while the reference skipped the invoice entirely. Ask whether a blank means “unpaid” or “unknown” before deciding which calculation to change.

## How strong is this finding?

1. Check the [world shown](minimization-and-replay.md#one-world-per-finding). Are the remaining rows or records possible under your rules?
2. Compare the audit environment with the one your agent uses. For a research agent, [compare the search results](../research/connect.md#compare-search-results). For a tool-using agent, check whether the tools exposed the changed fact.
3. Read the reference alongside the task. Did it make an assumption you haven’t agreed to?
4. If the agent ran repeatedly, check how many runs could be judged and whether the paired test reached a decision.

<span id="not-found-is-not-correct"></span>

## What did a clean run cover?

Look at the search budget, skipped changes and rejected candidates. In the [data walkthrough](../get-started/data.md), the second program agreed with the reference in all 96 worlds executed. That gives you evidence about those files. If an important situation was missing, [guide the search](hints.md) or add a case for it.

For a tool-using agent, also check **Controls**. An agent that always refuses a refund can look good if the audit never asks it to issue one. See [what a clean run establishes](../limits.md#what-a-clean-run-establishes).
