# About

## What isitright is for

isitright audits agent evals. Start with a case your agent passes and ask whether the same test would catch a mistake if the facts changed.

!!! example "Scenario: A refund that changes with the clock"

    A customer asks to cancel an economy booking made five days ago. Under the airline’s policy, refusing the refund is right. An agent that always refuses refunds passes this case.

    Now make the booking 23 hours and 59 minutes old. The customer qualifies. The [booking example](get-started/agents.md) checks the cancellation and the money returned, so a reassuring reply alone won’t pass.

The same question applies to [SQL queries](sql/index.md), [data analysis programs](data.md) and [answers based on documents](research/index.md). You can [audit an existing suite](sql/audit-a-suite.md), [review a finding](onboarding/triage.md) or [add an execution environment](write-your-own-host.md).

<span id="what-you-can-rely-on"></span>

## What a result tells you

The audit tries changes to the data or service records and checks what the task requires in each [world](glossary.md#world){.ir-term}. An [oracle](glossary.md#oracle){.ir-term} supplies that check. In the airline example, the policy stays the same while the expected action changes.

| What you see | What to check before acting |
|---|---|
| The agent and reference disagree | Work out which answer follows the policy. The reference can have a bug too. |
| The example passed domain checks | Inspect [which rules covered the changes](concepts/validity-and-fidelity.md#what-covers-a-change). A missing rule can let an impossible case through. |
| A run failed | Check the [baseline and paired runs](concepts/live-agents.md) before concluding that the change made failures more frequent. |
| The audit found nothing | Check the budget and skipped changes. [A clean run](limits.md#what-a-clean-run-establishes) tells you about the examples that were tried. |

The [report](reference/report.md) keeps the expected result, execution environment and observed outcomes separate. [Replay](guides/replay-and-export.md) checks saved evidence. Testing a changed agent requires a new run.

## Safety

The examples use copies of data, temporary files and simulated services. The core search needs no model provider. Connecting your own agent or a remote engine changes what can leave your environment.

- **SQL.** SQLite checks use read-only statements and query limits. For [native confirmation](sql/confirm.md), check which rows will be sent to the engine and which account runs the jobs.
- **Agents.** Your agent command runs with your own file and network access, even with a restricted environment. Configure it to use the audit’s tools instead of your real services. Use an isolated test service for [third-party servers](agents/external-servers.md).
- **Python code.** Review scenarios, programs and judges before importing them or using `--trust-code`. A separate process alone doesn’t contain untrusted code.
- **Reports.** Queries, data and tool responses can appear in reports and logs. To share only aggregate results, [publish an audit record](guides/audit-record.md).

## Contributing and licence

The [repository](https://github.com/isitright-ai/isitright) is licensed under MIT. See [CONTRIBUTING.md](https://github.com/isitright-ai/isitright/blob/main/CONTRIBUTING.md) for development and review instructions. If a fixture specifies what an agent should do, check the expected outcome against the policy before approving it. This matters especially for [AI-assisted drafts](onboarding/index.md#the-rules-for-llm-drafted-inputs).

<span id="where-it-sits"></span>

## Related work

The search combines two testing methods. *Property-based testing* generates inputs to check rules such as “never refund more than the customer paid.” *Differential testing* compares two implementations on the same input. For example, two SQL queries might agree until an invoice has a missing payment.

| To explore… | Start with | How isitright differs |
|---|---|---|
| Generating examples that violate a rule | [Hypothesis](https://hypothesis.readthedocs.io/) and the [mutation families](concepts/worlds-and-mutations.md) used by isitright | Hypothesis generates inputs that test a rule. isitright runs this kind of search against passing agent evals and records what the agent saw and did in each changed world. |
| Checking SQL on more than one database | [Semantic Evaluation for Text-to-SQL with Distilled Test Suites](https://aclanthology.org/2020.emnlp-main.29/) | Distilled test suites check queries against a preselected set of databases. isitright searches for a database where your two queries disagree and reports which domain rules cover the changed rows. |
| Checking equivalence under database constraints | [VeriEQL](https://arxiv.org/abs/2403.03193) | VeriEQL checks equivalence symbolically. When isitright finds a concrete database where the queries disagree, it can confirm the difference on the target engine, shrink the example and export it. |
| Finding gaps in tests for generated code | [EvalPlus](https://arxiv.org/abs/2305.01210) | EvalPlus adds test inputs to coding benchmarks. isitright changes the records behind your own passing eval cases and checks whether the agent still meets the task’s requirements. |
| Changing interactions between an agent and its tools | [AgentPerturb](https://arxiv.org/abs/2610.21624) | AgentPerturb changes the interaction and keeps the right answer fixed. isitright can change the facts and recompute the right action. |
| Adding a competing account to a document collection | [How the research pack relates to DRNoise](reference/research-changes.md#relation-to-drnoise) | DRNoise studies how a competing answer affects an agent. In isitright, `plant` tests that scenario alongside changes such as withdrawing a source or replacing it with a newer edition. |
