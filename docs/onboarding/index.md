# Onboarding with an LLM

Suppose your invoice table has no missing payments. An AI assistant profiles the rows and proposes making `amount_paid` mandatory. Should you accept that rule?

If your billing system leaves the payment blank until the first instalment arrives, the rule would prevent the audit from trying exactly the case that exposes a mistake in the [SQLite example](../get-started/sql.md). A large language model (LLM) can describe the rows you have. You decide which other rows are possible.

## What is manual, and what can be drafted

Start with a passing eval case and the material you already use to judge it. The prompts in these guides are optional. You run them in your own assistant.

| What you have | Ask the assistant to draft | What to check yourself |
|---|---|---|
| [SQL queries and a schema](sql.md) | A constraints file and, if needed, a simplified schema | Check each rule against the application. Decide whether result order matters. |
| [A tool list and sample responses](agents.md) | A simulated service with tool handlers | Compare reads, writes and errors with the actual service. |
| A task and a written policy | An [oracle](../glossary.md#oracle){.ir-term} that decides what the agent should do | Settle ambiguous cases or say when the oracle can’t judge. |
| A working scenario | [Hints](../concepts/hints.md), scripted agents and a wrapper for your agent | [Calibrate](../agents/calibrate.md) before connecting a paid agent. |
| [A finding](triage.md) | A comparison of the two results | Work out the expected answer independently. |

You can also start directly from [recorded data analysis programs](../data.md) or [research documents and a question](../research/connect.md). Those guides show the file formats.

## The rules for LLM-drafted inputs

1. **Share only what the assistant needs.** Use a schema, a policy and synthetic examples. Leave credentials, personal information and production rows out of prompts. The [SQL profiling script](sql.md) accepts `--no-values`.
2. **Draft the service and the oracle in separate sessions.** Give the second session the task, policy and tool definitions. Leave out the handlers so the assistant can’t silently copy a mistake into the expected result.
3. **Mark drafts for review.** Use a comment such as `# Pending review` where the file format allows comments. Check each assumption against the original policy before accepting it.
4. **Check which rules are already active.** Use `x-status: proposed` at the top of a SQL constraints file or `status: proposed` on individual rules that support it. Proposed constraints can already exclude worlds. Proposed hints can steer the search. Neither earns [domain validation](../concepts/validity-and-fidelity.md#validity-tiers).
5. **Try a case whose answer you know.** If a careful script fails, compare its trace with the policy and the simulation before changing your agent.

## Give the LLM context first

Share [the documentation index](https://docs.isitright.ai/llms.txt) or paste this introduction before a setup prompt.

```text
Help me prepare an isitright audit of a passing agent eval. The audit changes the data or service records and checks whether the agent still meets the task.

Use only the tables, fields and tools I supply. For each proposed rule, quote the evidence for it and describe one case it would exclude. Separate observed patterns from requirements. List assumptions and ask me about anything the policy leaves open.
```

## Where to go

Use [SQL setup](sql.md) to draft database rules or [agent setup](agents.md) to build a scenario. If you already have a report, start with [reviewing findings](triage.md).
