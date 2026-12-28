# Concepts

An agent can pass an eval for a reason you wouldn’t want to rely on. Suppose it always cancels the last order on the first page. If that happens to be the customer’s most recent order, how would your eval tell the difference?

## The running example

!!! example "Scenario: Two orders placed at the same time"

    A customer asks a shop to cancel and refund their most recent order. On the original records, the agent picks order `o3` and gets it right.

    Now give the customer a second order, `o4`, with exactly the same timestamp. The agent cancels `o4` and refunds its payment. Would you count that as a mistake?

The customer didn’t say how to break a tie. The author of the [shop scenario](../get-started/agents.md#step-3-check-an-ambiguous-order) decided the agent should leave both orders alone and recorded that decision in `ASSUMPTIONS` in `examples/agents/shop/oracle.py`. That’s the rule the audit used. Before acting on the finding, check whether you want the same rule.

## One finding, end to end

The [agent quick start](../get-started/agents.md) produces `artifacts/shop/report.md`. Find `g09c6fd92_duplicate` in the table of worlds. Here’s how to read that row.

| Report column | What you see | What happened |
|---|---|---|
| **World** | `g09c6fd92_duplicate` | The audit copied the newest order and its payment before the agent ran. |
| **Role** | `trap` | The reference procedure left both orders alone, so the agent was expected to do the same. |
| **Oracle** | `NOT_MET` | The agent cancelled an order and issued a refund. |
| **Violating runs** | 0 | None of the separate rules that must always hold caught this mistake. |
| **Not met** | 6 | All six runs missed the outcome the reference procedure required. |

Why can there be six mistakes and zero rule violations? A rule such as “never refund more than the customer paid” can hold even when the agent refunds the wrong order. The [reference procedure](oracles-and-roles.md) also checks whether a refund was due at all.

The report calls this an `OBSERVED_FAILURE`. You can inspect the six runs now. To say whether the tie makes failure more likely, you need a [comparison with the original case](live-agents.md#observed-failure-versus-rate-claim).

<span id="the-ten-ideas"></span>

## Where to look next

| If you’re wondering… | Read |
|---|---|
| How does a passing case turn into a finding? | [How an audit works](how-it-works.md) |
| Why did duplicating an order also copy a payment? | [Worlds and mutations](worlds-and-mutations.md) |
| How did the audit know which date mattered? | [Hints](hints.md) |
| Did the audit run the agent again or check something it saved? | [Subjects](subjects.md) |
| Who decides what should happen in a tie? | [Oracles and roles](oracles-and-roles.md) |
| Could this happen in my service? | [Validity and fidelity](validity-and-fidelity.md) |
| Why did the audit stop after one changed case? | [Live agents](live-agents.md) |
| Can I reproduce the finding with less data? | [Minimization and replay](minimization-and-replay.md) |
| What can I conclude from the report? | [Evidence](evidence.md) |

<span id="two-terms-to-keep-straight"></span>

## What a finding establishes

The changed records show where the agent and the reference disagree. The evidence includes the actions the agent took, which checks the records passed and how often the disagreement occurred. You still decide whether the agent, the reference or the task needs to change.

If the audit finds nothing, look at how many worlds it tried. In this shop run, the budget covered only one of 225 generated worlds. [What an audit shows](../limits.md) explains what you can conclude from a search that found no disagreement.
