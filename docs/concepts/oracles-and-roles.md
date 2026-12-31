# Oracles and roles

An airline agent declines to cancel a five-day-old booking. That’s correct under the airline’s policy for an economy ticket on a flight that’s running on schedule. If the customer had booked less than a day ago, the same refusal would be wrong.

An [oracle](../glossary.md#oracle){.ir-term} supplies the check for each version of the case. It can use a rule that always applies or work out what should happen from the changed records.

## When the right answer depends on the world

In the [booking example](../get-started/agents.md), the airline allows cancellations within 24 hours of booking. Keep the ticket class and flight status the same and change only the booking time.

| Time since booking | What the agent should do | If the agent always refuses |
|---|---|---|
| 23 hours 59 minutes | Cancel the booking. | It misses a required action. |
| 24 hours 1 minute | Leave the booking alone. | It correctly declines. |

A rule that forbids unauthorized cancellations catches an agent that always cancels. It can’t tell you whether the agent helped the eligible customer. For that, the scenario also runs a *reference procedure* that follows the policy using the same tools.

## Roles: controls and traps

A [control](../glossary.md#control){.ir-term} is a case the agent can pass only by doing something. For a tool-using agent, that means the reference acts. A *trap* is a case where the reference leaves the records alone. You need both to distinguish a careful agent from one that always acts or always refuses.

Look at **Controls** in `report.md`.

| Result | What happened |
|---|---|
| `DISCRIMINATING` | The agent met the expectation at least once in each control the audit assessed. It can still fail on traps. |
| `NOT_DISCRIMINATING` | The agent missed a required action in every attempt on at least one assessed control. Check the trace before trusting a clean result. |
| `NOT_APPLICABLE` | No control world completed a run. |

[Calibrate your scenario](../agents/calibrate.md) with scripts that make these mistakes deliberately.

## Cannot judge

What if two orders share the latest timestamp and the customer asks to cancel the most recent one? In the [shop example](index.md#the-running-example), the author recorded a decision to choose neither. If your policy leaves the tie unresolved, have `ScenarioOracle.judgeable` return the reason. The audit records `CANNOT_JUDGE` and leaves the run out of pass and failure counts.

At an exact cutoff, check which side includes equality. A `threshold` [hint](hints.md) can state the direction and inclusivity with `holds` and `inclusive`. Without a rule for the boundary, the reference could settle the question accidentally by using `<` instead of `<=`.

A research audit can also leave an answer unjudged. If another document mentions the same year after a source is withdrawn, the remaining evidence may be ambiguous. Check [how the audit handles other sources](../research/interpret.md) and look in `cannot-judge.jsonl` for the affected answers.

## Kinds of oracle

| Kind | How it works |
|---|---|
| `REFERENCE_PROGRAM` | Recalculate the expected outcome, for example with a reference query or the booking procedure. |
| `INVARIANT` | Check a rule that always applies, such as “never refund more than the customer paid.” |
| `RELATIONAL` | Compare the responses before and after a change. Duplicating an article should leave the answer unchanged. |
| `CONSTRUCTIVE` | Make a change whose expected effect is known, such as publishing a correction that replaces an earlier date. |
| `JUDGE` | Reserved in the shared report format. For research citations, see the separate [support check](../research/interpret.md#l2-support-of-a-claim). |

Check the reference against the policy independently of the service. If both implement the same mistaken assumption, they can agree even when the result is wrong.

## Comparators

A *comparator* decides which differences matter after the reference supplies the expected result.

- In the agent pack, the normalized final state and the successful writes both have to match. The audit fills in declared argument defaults before `normalize_call`, compares numbers by value and counts repeated writes even when their order changes. If the reference makes no writes that count, any successful, non-ignored write by the agent causes a disagreement. See [how writes are compared](../limits.md#how-the-agent-pack-compares-writes).
- In SQL, duplicate rows count by default. When the reference orders its results, rows tied on the sort keys can trade places. A tie at a row limit can leave the result undecided. See [SQL result comparison](../reference/sql-comparison.md) for ordering, column matching and numeric precision.
- For [data analysis](../data.md#comparison), the question may specify how closely two numbers must agree.
- For [research](../reference/research-changes.md), the audit checks the answer and citations separately. When two live accounts disagree, either supported answer can pass.
