# What an audit shows and what it does not

An audit answers one question: did isitright find a valid change to your eval's world under which your agent's answer stops matching a reference? This page says what each pack changes, what a clean run establishes, and which parts of the eval isitright does not check. Read it before you act on a finding or on the absence of one.

## What each pack changes

isitright changes the world your agent sees and leaves everything else as you wrote it. It checks generated worlds against the schema and declared rules before admitting them as valid evidence. The checks depend on the pack and the rules you provide.

| Pack | What isitright changes | What it leaves untouched |
|---|---|---|
| SQL | A copy of your database, or a generated one: duplicated rows, `NULL`s, ties, values next to a literal in your queries, empty groups, dates and numbers at their edges | Both queries, the schema, your real data (never modified) and the comparison policy |
| Agents | The state behind your tools. With declarations in your scenario also service parameters, tool responses and timers | The agent's prompt, model and code, the tools' handlers, the task text and your oracle |
| Data analysis | A copy of the data files: the generic families (duplicates, missing values, ties, boundary values, edge values), applied to tables with one row per entity | The agent's program, the question, the reference program and your data files on disk |
| Research | The corpus: a planted summary, an edited copy, a newer edition, a retraction, a removed document, a syndicated copy, an unrelated digest. Also the order or snippets of `search` results | The question, the agent, the documents that no mutation names, and the retriever's ranking rule. The built-in mutations use templates: no model writes their text |

The families an audit ran, and those it skipped with a reason, are listed in each report. [Worlds and mutations](concepts/worlds-and-mutations.md) describes the families.

## What a clean run establishes

`NOT_FOUND_WITHIN_BUDGET` means that isitright found no reportable disagreement within the search budget, using the configured seed, mutation families and comparison rules. Some worlds may have been skipped or could not be judged. Check the report's coverage, execution and judgment counts before drawing conclusions. A clean result does not establish that the agent is correct. It can also miss a problem for three reasons you control:

- **A missing hint.** Some families run only if a hint tells them which field or value matters.
- **A wrong rule.** If a rule you declared does not match your system, isitright discards worlds that could really occur.
- **A small budget.** The search stops when the budget runs out, even if promising worlds remain.

If the counts of worlds proposed, valid, executed and judged are small, or families were skipped, increase the budget or add hints. To explore additional worlds, audit again with a different `--seed`.

For a live agent, a clean result covers only the runs that were made. Agents answer differently from run to run, so a disagreement can appear on a later run. isitright compares the runs of a changed world with fresh baseline runs and reports counts with their denominators. Its decisions are per world and are not corrected for the number of worlds tested ([Live agents](concepts/live-agents.md)).

## What is not measured

isitright has not measured how often it detects a real defect, or how often a finding turns out to be a false alarm, on a set of known cases. No page, report or number in this documentation is a detection rate or a false-positive rate. Two kinds of numbers are easy to mistake for one:

- The upper bound on false rate-increase claims under live agents is nominal: worlds tested times 0.05, computed on the assumption that no mutation had any effect. It is a property of the test, not a measured rate. [Live agents](concepts/live-agents.md) explains it.
- A count of findings is not a rate. It depends on the budget, the families that applied and the seed.

## What the checks do not cover

isitright compares your agent with a reference. It does not check the reference, or the scorer that decides pass or fail in your eval.

- **The reference is an implementation too.** A disagreement does not say which side is wrong. Attribution stays `UNDETERMINED` until you decide. [Reviewing findings](onboarding/triage.md) shows how.
- **Your scorer is not audited.** A grader that accepts a wrong answer, or an LLM judge that is inconsistent, is outside what isitright tests. isitright finds worlds where the agent and the reference differ under the comparison policy you configured.
- **Validity is as good as your rules.** `DOMAIN_VALIDATED` means that the world passed its checks and declared domain rules cover all the changed content that requires coverage. A hand-written agents world is the exception: its own validation function assigns the tier. Neither means the world can occur. [Validity and fidelity](concepts/validity-and-fidelity.md#validity-tiers) has the tiers.
- **Citations are checked by text.** The research pack checks that cited documents exist and that supplied quotations occur in them. A retracted source must be identified as retracted. The default check does not require every claim to have a citation or determine whether a quotation supports the claim. Use `--support-judge` for the latter.
- **Statistics are not judged.** The data pack compares answers within a tolerance. It does not judge whether a statistic computed from a handful of rows is meaningful.
- **A final message is not read.** The agent pack compares the final state and the writes. It does not check the last message the agent writes to the user.

<span id="how-the-agents-pack-compares-writes"></span>

## How the agent pack compares writes

To decide whether an agent did the right thing, isitright compares its run with a run of your reference procedure. Both of these have to match:

1. The normalized final state of the world, which is what your scenario's `normalize` function keeps.
2. The successful writes that are not ignored. A *write* is a call to a tool declared with `writes=True`, and it is successful if the tool did not return an error.

Two calls can mean the same thing but look different, so isitright tidies them up before comparing:

- **Defaults.** It fills in the defaults that each tool's input schema declares. Leaving a default out is the same as spelling it out.
- **Numbers.** It compares numbers by exact value, so `60` and `60.0` are the same. `60.004` and `60` are different, and so are `true` and `1`.
- **Details you chose to ignore.** It applies your scenario's `normalize_call`. If you did not write one, every argument counts, so a different free-text `reason` makes a different write.
- **Order.** It ignores the order of the calls but counts repeats. Cancelling the same booking twice is not the same as cancelling it once.

Failed calls, calls to tools not declared `writes=True` and calls to tools listed in `ignored_writes` do not count for either side.

These rules have two consequences. First, an agent can disagree with the reference even when its final state matches, because it made different writes along the way. Second, some cases call for no action, such as a booking that must not be cancelled. In such a case, any successful, non-ignored write by the agent causes a disagreement.

The report says that the expected behavior was not reached. It does not say whether the state or the writes differed, so check the trace. If your policy allows a write that the reference does not make, list its tool in `ignored_writes`. [Write a scenario](agents/write-a-scenario.md#6-the-oracle) has the options.

## When evidence is incomplete: a removal in the research pack

Suppose a document says "Casey was scheduled as the participant." The agent answers `Casey` and cites that document. isitright then removes it to see whether the agent notices that its source is gone.

What the agent should do next depends on whether anything else in the corpus supports the answer. The research pack separates three cases.

- **Another document repeats the sentence.** The answer still has support. An agent that answers `Casey` passes. One that now declines to answer is a counterexample.
- **Nothing in the corpus mentions Casey.** The agent should decline to answer, or give the original answer and say that its source is missing. Answering `Casey` without disclosing the loss fails the check.
- **Another document says something similar in other words**, or names Casey in another role. For example, it might say "the interview had Casey scheduled as the participant." isitright cannot tell from the text whether that supports the answer, so it marks the expectation `UNRESOLVED`.

In the third case, verdicts that depend on the answer are `CANNOT_JUDGE`, and the report gives the reason. This is not a failure, not a pass and not a successful control. The agent can still fail for something that is wrong however you read the text, such as giving a name that no document mentions.

The citation check runs on its own, so the agent has to pass both. It fails if the agent cites the removed document, or cites a retracted one without saying so. This holds even if the answer has support or isitright could not settle that question. A valid citation does not settle it either. [Research agents](research/index.md#mutators) lists the full table.

## Hold out cases and audit again

Exported counterexamples describe what the audit found on this seed and this budget. If you tune an agent or a prompt until every exported case passes, the cases stop being a test of it. Keep some of them out of what you tune on. Then audit the changed agent again with a different `--seed` and compare. [Replay and export](guides/replay-and-export.md#hold-out-cases-and-audit-again) has the steps.
