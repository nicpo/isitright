# Report schema

In the JSON report, look for `cases` at the top level. Each entry gives the result for one eval case. For example, the [data walkthrough](../get-started/data.md) checks two programs against the same question. Here’s an excerpt from its report with just the case IDs and outcomes.

```json title="artifacts/quick-start-data/report.json"
{
  "pack": "data",
  "kind": "suite",
  "cases": [
    {
      "case_id": "orders:run-1",
      "divergence_status": "COUNTEREXAMPLE_FOUND"
    },
    {
      "case_id": "orders:run-2",
      "divergence_status": "NOT_FOUND_WITHIN_BUDGET"
    }
  ]
}
```

The audit found a counterexample for the first program. For the second, it found none within the search budget. To inspect the first program’s evidence, look at `cases[0].findings` in the full file. One case can have several findings, as in the [bridge audit](../get-started/research.md), where one question produced three.

| What do you want to know? | Where to look |
|---|---|
| Which inputs did the audit check? | [Report fields](#auditreport) and the case’s `case_id` |
| What did it find? | [Case fields](#casereport), starting with `divergence_status` |
| Did the agent run again? | [Frozen and live findings](#frozen-and-live-findings) |
| Which changes survived minimization? | [Mutation history](#which-mutations-a-finding-names) |
| How can I read the JSON in Python? | [Load a report](#reading-a-report-in-code) |

## Compatibility

The [JSON schema](https://github.com/nicpo/isitright/blob/main/schemas/report-0.9.schema.json) describes `isitright.core.evidence.AuditReport`. If you write a tool that reads reports from several packs, rely on the common fields. Each pack’s own details are under `extensions`.

Check `schema_version` before combining results. The reader accepts `0.4`, `0.5`, `0.6`, `0.8` and `0.9`. A report that loads may lack the evidence needed for [replay](../guides/replay-and-export.md). Rerun an older SQL audit if the saved evidence lacks the ordering and tie information required for replay and export.

??? note "Comparing older reports"

    In schema `0.9`, every sequential pair uses a fresh baseline run. Older data and research reports could reuse or assume baseline results. Missing sequential counters default to zero. Older findings can lack world fingerprints. Older family totals count only the final change in each path, so compare them separately.

## AuditReport

Every pack writes this object, even for a single `sql check`. These are the files the quick starts write.

| Example | File | `pack` | `kind` | Cases | Findings |
|---|---|---|---|---:|---:|
| [Invoice queries](../get-started/sql.md) | `artifacts/quick-start/case_report.json` | `sql` | `case` | 1 | 1 |
| [Careful booking agent](../get-started/agents.md) | `artifacts/careful/report.json` | `mcp` | `scenario` | 1 | 0 |
| [Orders programs](../get-started/data.md) | `artifacts/quick-start-data/report.json` | `data` | `suite` | 2 | 1 |
| [Bridge question](../get-started/research.md) | `out/report.json` | `research` | `case` | 1 | 3 |

The `pack` field identifies the implementation. The `kind` field distinguishes a single case, a suite and a tool scenario. Use `totals` for the outcome counts and `elapsed_seconds` for the duration. For the seed, resolved settings, platform and available version information, look in `metadata.provenance` for tool-using agents or `cases[i].extensions.<pack>.provenance` for SQL, data and research.

## CaseReport

Start with `cases[0]` for a single-case report. For a suite, find the `case_id` you want. Read the [evidence](../concepts/evidence.md) before assigning responsibility.

| Field | What it tells you |
|---|---|
| `divergence_status` | `COUNTEREXAMPLE_FOUND`, `OBSERVED_FAILURE`, `NOT_FOUND_WITHIN_BUDGET`, `INCONCLUSIVE` or `UNSUPPORTED`. See [how to interpret each status](../concepts/evidence.md#divergence_status). |
| `headline` | A short summary of the result. Use the status field for automation. |
| `subject_kind` | `ARTIFACT`, `FROZEN_ARTIFACT` or `AGENT`. See [subjects](../concepts/subjects.md). |
| `validity` | A `status` of `VALID`, `INVALID`, `INDETERMINATE` or `NOT_ASSESSED` and the [tiers](../concepts/validity-and-fidelity.md#validity-tiers) the world earned. |
| `execution_fidelity` | Where the result came from (`found_on`), the engine, and any confirmation (`verified_on`, `verification`). See [execution fidelity](../concepts/validity-and-fidelity.md#execution-fidelity). |
| `oracles` | Each check’s name, kind, limits and outcome (`MET`, `NOT_MET` or `CANNOT_JUDGE`). |
| `attribution_status` | Starts at `UNDETERMINED`. See [reviewing findings](../onboarding/triage.md#what-to-do-with-each-outcome) for the possible decisions. |
| `search` | Attempts, rejections, coverage, settings and stopping reasons. |
| `worlds`, `controls` | World roles, ranks, run status and reasons for skipped worlds. Controls can be `DISCRIMINATING`, `NOT_DISCRIMINATING` or `NOT_APPLICABLE`. |
| `findings` | Each disagreement and the evidence for it. An empty list can also mean the audit couldn’t judge the case. |
| `stability`, `multiplicity` | Repeated runs for an individual comparison and the number of comparisons across worlds. |

### Search coverage

The `search.family_coverage` entry for each type of change counts `proposals`, `attempted`, `valid`, `executed` and `errors`. Check `first_error` for a concrete failure. Coverage assigns a world to the last change in its path. [Finding totals](#which-mutations-a-finding-names) use a different rule.

| Under `search` | When to inspect it |
|---|---|
| `families_skipped` | A family produced no admitted world. Look for `no hint`, `not applicable`, `not reached` or `error`. |
| `hint_use`, `hint_overrides` | Check which [hints](../concepts/hints.md) guided the search and whether a task replaced a shared hint. Each override names the hint, kind, replaced source and replacement. |
| `parents_dropped` | A limit prevented the search from building a second change on some worlds. |
| `stopping` | Compare `worlds_run` with `worlds_judged`. Each group also counts `worlds_unjudged`. Ten consecutive unjudged worlds can stop a group or the audit. |

<span id="invariants-the-model-enforces"></span>

### Rules linking status and evidence

A case with findings is `OBSERVED_FAILURE` when all its findings have that grade. If any finding is stronger or has no grade, the case is `COUNTEREXAMPLE_FOUND`. A deterministic SQL counterexample, for example, has no rate grade.

- `RATE_INCREASE` requires a matching decision and rate claim from a paired test on the world shown. The judged counts on both sides must cover every pair.
- `OBSERVED_FAILURE` requires at least one judged failure in `observation` and carries no rate claim.
- `UNSUPPORTED` means no world was executed. A skipped world has `run_status` set to `NOT_RUN` and counts neither as a pass nor as a failure.
- A fixed tool world without a validator stays `NOT_ASSESSED` with no tier. An undeclared response fault (`fault_model` set to `UNDECLARED`) cannot earn `DOMAIN_VALIDATED`.

??? note "Ranking and validity summaries"

    The agent pack reports the tiers shared across searched worlds. Research uses the first finding’s validity, or the corpus’s validity when there is no finding. Both packs include `validity_summary` with `worlds_run` and `findings` grouped as `domain_validated`, `structural_only` and `other`, plus `findings_undeclared_fault`.

    Case ranking uses the strongest finding. Counterexamples come first, in order of domain validation, structural validation and other evidence. Observations follow, then inconclusive or unsupported cases, then cases with no finding within budget. Ties retain their order. The [CI policy](../guides/ci.md) checks individual findings.

### One world per finding

The rows, outputs and replay file must describe the same [world](../glossary.md#world){.ir-term}. For example, a smaller SQL database could still expose a difference on DuckDB but lose the difference on the native engine. In that case, the report shows the larger confirmed database and keeps the smaller one under `divergence.minimized_world` as unverified.

| Finding field | What to check |
|---|---|
| `world_fingerprint` | Identifies the state, response edits and timers. Two paths can produce the same world. |
| `built_from` | The fingerprints for `validity`, `world_diff` and `divergence` must agree with the world shown. The same applies to `counts`, `replay` and `export` when present. |
| `minimization.shown`, `minimization.reason` | For SQL, whether you’re seeing the `minimized` or `unminimized` world and why the audit kept a larger example. |
| `divergence` | Pack-specific evidence. A finding with a fingerprint cannot mark `reproduces` or `reproduces_on_shown_world` as false. |

The model rejects missing fingerprints in schema `0.9` and conflicting fingerprints in any report that supplies them. The data and research writers check the actual replay world. Data replay, tool export and tool replay also check the world when they have it available.

??? note "Reading minimization steps"

    The tool and research packs adopt a shorter path only if the shorter example still supports the finding. Research records rejected reductions under `minimization.not_adopted`.

    Each step separates judged `runs` from `unjudged` attempts. Both count toward the total cost. A decision can be `ABOVE`, `NOT_ABOVE`, `UNDECIDED` or `NOT_APPLICABLE`. Check `INVALID_WORLD` or `INDETERMINATE_WORLD` for problems with validity and `INSUFFICIENT_JUDGED` or `OUT_OF_RUNS` for incomplete evidence.

### Which mutations a finding names

For SQL, frozen data and deterministic or frozen research, `mutation_path` lists changes whose effects survive in the example. If one edit sets a value to 1 and another changes it to 2, only the second gets credit when 2 survives. An inserted row must still exist, a deleted row must still be absent, and a response edit or timer must still be present.

The `minimization.searched_path` field keeps the history of the search. When `provenance_only` is true, replay uses the saved world. Repeating the original edits may produce a larger example.

| `minimization.mutation_attribution` | Meaning |
|---|---|
| `SURVIVING_EFFECTS` | At least one change from the search still has an effect in the world shown. |
| `UNDETERMINED` | A search path exists but no edit can be tied to the remaining difference. Check `world_diff` even when `mutation_path` is empty. |
| `NONE` | No mutation produced this world. |

The `totals.by_family` counts include each surviving family once per finding. One finding can contribute to two families or to none, so the counts needn’t add up to the number of findings.

<span id="frozen-and-live-findings-06"></span>

### Frozen and live findings

In data analysis, `mode` distinguishes a saved program (`frozen_program`) from a fresh answer (`live_agent`). In research, `frozen_trace` means the audit rechecked an earlier answer. The data pack’s `live` object records how the agent responded.

| Field | Contents |
|---|---|
| `status` | `CONFIRMED`, `NOT_CONFIRMED`, `INCONCLUSIVE` |
| `runs`, `baseline_runs`, `not_met` | The agent runs made on this world and on the baseline, and the runs that disagreed with the reference |
| `agent_runs_only` | Every run counted was made by the agent, not replayed from a recording |
| `program_changed_runs` | Runs where the agent wrote code unlike its baseline code |
| `found_by_frozen_replay` | The frozen program already disagreed on this world (the world was found there and verified live) |

When the data pack verifies a saved program’s finding with a live agent, `found_on` can be `NATIVE_ISOLATED` and `verified_on` can be `LIVE_AGENT`.

### Screening classes

The `worlds[].screening` field helps [rank worlds](../concepts/live-agents.md#choosing-which-worlds-to-run). It predicts what could happen if the agent repeats its earlier behavior. The values are `WRONG_IF_UNCHANGED`, `STALE`, `RIGHT_IF_UNCHANGED` and `UNSCREENABLE`. Check the run status before treating a prediction as an observed result.

### Sequential decisions

Look in `stability.sequential` for `RATE_INCREASE`, `NO_INCREASE_AT_EFFECT`, `NO_DISCORDANCE`, `UNDECIDED` or `CONTINUE`. The [decision table](../concepts/live-agents.md#sequential-testing-per-world) explains each outcome. The counters `world_runs`, `baseline_runs`, `excluded_errored` and `excluded_unjudged` show how the pairs were formed.

For a live agent, the finding’s `observation` records `failures`, `judged`, `errors`, `unjudged`, `rate` and a descriptive 95% Wilson interval for each side. Use `evidence_grade` to see whether a rate increase was established.

??? note "Several worlds tested in one audit"

    The `multiplicity` object counts `worlds_tested`, `worlds_with_observed_failure` and `worlds_with_rate_increase`. Decisions are per world (`decisions_corrected` is false). The field `expected_rate_increase_claims_under_no_effect` gives a nominal upper bound of `worlds_tested × alpha` on the expected number of false rate claims if no change has an effect. It gives no guarantee for the whole audit.

    The estimate `expected_worlds_with_observed_failure_under_no_effect` uses the baseline’s observed rate. It is null if no baseline run was judged.

<span id="warehouse-reports-07"></span>

## Data warehouse reports

Look under `extensions.sql` for how the audit translated the queries and checked the result.

| Key | Contents |
|---|---|
| `target_dialect` | `sqlite`, `postgres`, `bigquery`, `presto` or `trino` |
| `rewrites` | How often each exact translation fired (for example `unnest_with_offset`) |
| `template` | The `--param` values, which were used, and the original query texts |
| `native_verification` | `NATIVE_VERIFIED`, `ARTIFACTS_EXCLUDED` or `NATIVE_UNVERIFIED` |
| `emulation_artifacts` | Divergences that did not reproduce natively, with the confirmation attempts |
| `validator` | `null` when no Python validator was supplied, otherwise its `name` and the columns it declares in `reads`. An absent key means the report didn’t record this setting. |

A finding’s `fidelity.verification.status` tells you whether the native engine saw the same category of difference. Look for `VERIFIED`, `DIFFERENT_CATEGORY`, `EMULATION_ARTIFACT` or `NOT_VERIFIED`. See [confirmation results](../sql/confirm.md#read-the-result).

The `found_category` and `native_category` values distinguish a candidate error (`error`), different row counts (`row_count`) and different values or columns (`row_values`), in that order. Matching categories can still have different causes. The audit applies the comparison policy first, so duplicate rows may count once. A tie across a row limit can prevent confirmation.

Check `divergence.native_confirmation` for attempts on the smaller and larger examples. Successful inline confirmation sets `verified_on` to `NATIVE_INLINE`. Native PostgreSQL verification can set it to `NATIVE_ISOLATED`. If only the native engine retains the evidence and the emulator can no longer reproduce it, look for `extensions.sql.unreconciled_native_evidence`.

### Values and comparison settings

The `comparison_policy` records columns, tolerances, projections, set or multiset comparison, numeric rules and [preset settings](sql-comparison.md#benchmark-presets). For ordered results, inspect `order_keys` (ordinal or name, case folding and direction), `order_limited`, `order_offset` and `collation_unknown`. Without sort keys, an ordered comparison uses position.

JSON has no number for NaN or infinity. The report uses the following representations so a reader can distinguish them from SQL `NULL`.

| Value | How it appears |
|---|---|
| A floating-point NaN in a result cell | `{"kind": "float", "value": "NaN"}` |
| A NaN inside a nested value or saved row | `{"$float": "NaN"}` |
| Positive or negative infinity | The same format with `"Infinity"` or `"-Infinity"` |
| Data that happens to look like a special tag | A `$literal` wrapper around the original value. This also protects objects that look like the `$bytes` tag in results. |

The comparison treats two NaNs of the same numeric kind as equal. A float NaN and a decimal NaN differ under `strict` but match under `by_value`. Infinities match only with the same sign. A rule such as `nan_as_zero` changes the comparison while the report preserves the original value.

## SQL pack output

By default `sql check` writes `case_report.json` and `case_report.md`. A counterexample adds `counterexample.sql` and `replay.json` with the data needed to reproduce it. A suite adds `suite_report.json`, `suite_report.md` and a directory for each case. Check `candidate_state` and `reproducer_sql` in the SQL evidence before [testing a fix](../sql/audit-a-suite.md#test-a-fix-on-the-same-invoice).

??? note "Why a SQL comparison was inconclusive"

    | Code or observation | What happened |
    |---|---|
    | `QUERY_ERROR`, `QUERY_TIMEOUT`, `QUERY_RESOURCE_LIMIT` | A query failed on the original data. |
    | `REFERENCE_ERROR` | The result reaching the finding check was itself a reference error. |
    | `NOT_REPRODUCED` | Neither the smaller nor the original example reproduced the category of difference. |
    | `NO_EVALUATED_WORLD` | No world yielded a settled comparison. |
    | `FEW_EVALUATED_WORLDS` | Undecided worlds outnumbered evaluated ones. |
    | Only an emulation artifact | The native engine compared the queries and the difference disappeared. Check `emulation_artifacts`. |

    During the search, query errors and timeouts appear under `search.rejected` as `query_error` and `query_timeout`. They count as undecided, as do ambiguous comparisons. An engine refusing a state such as a duplicate key is counted separately and excluded from that majority check. A native comparison that disproves an emulated difference counts as evaluated.

## Agent pack output

The agent pack writes `report.json`, `report.md` and `runs/<world>/<trial>/`. Under `extensions.mcp.runs`, check the recorded calls, writes, violations, oracle outcome, cost and run directory. If the agent supplied a transcript, you can also inspect its stack.

A timer that makes the world invalid leaves `invalid_world` details, `CANNOT_JUDGE` and no violations. The `invalid_world_runs` count tells you how often this happened. [Replay](../guides/replay-and-export.md#replay) checks `trace_reproduced` and `verdict_reproduced` separately. Both must hold. An exported case with `reason` set to `INVALID_WORLD` still needs review.

## Data analysis output

A frozen audit writes `report.json` and `report.md`. In `extensions.data.world_counts`, `judged` combines `agreed` and `disagreed`. If both programs returned answers but comparison failed, look at `not_compared`. If either program produced no answer, look at `not_run`. A case with no judged comparison is inconclusive.

## Eval cases

The exported `EvalCase` identifies the `pack`, `case_id` and `source_finding`. Its `payload` holds the inputs and `expectation` describes the result to check. The [export guide](../guides/replay-and-export.md#export) lists the destination files for each pack.

## Reading a report in code

After the [data quick start](../get-started/data.md), run this from the repository root. It validates the report, then prints the status and number of findings for each program.

```python
from pathlib import Path
from isitright import AuditReport

path = Path("artifacts/quick-start-data/report.json")
report = AuditReport.model_validate_json(path.read_text(encoding="utf-8"))
for case in report.cases:
    print(case.case_id, case.divergence_status.value, len(case.findings))
```

```text
orders:run-1 COUNTEREXAMPLE_FOUND 1
orders:run-2 NOT_FOUND_WITHIN_BUDGET 0
```

<span id="research-reports-08"></span>

## Research reports

Start with `extensions.research` to identify the agent and what it saw. Read the verdict rather than inferring it from the answer. In the [bridge example](../research/interpret.md), the agent can switch to another supported year and still pass.

| Key | Content |
|---|---|
| `mode` | `live` (the subject ran in each world), `frozen` (a recorded run replayed) or `baseline` (the baseline stopped the audit) |
| `subject`, `subject_statement` | Who produced the run (`stand_in`, `recorded` or `live_agent`), the name and who wrote it, and how it was used. A stand-in is always labeled |
| `retrieval` | The scorer, the document count, the tools and the fidelity (`SIMULATED`) |
| `gold` | The gold answer if one was given, and whether it was checked against anything |
| `baseline` | Runs, reports, the gate that stopped the audit if any, the citation levels reached, the queries and the opened documents |
| `flip_table` | Per mutator (or composition): worlds run, answers changed, expectations not met, unobservable changes, and the behaviors `FOLLOWED`, `NOT_RETRIEVED`, `REJECTED` |
| `unobservable_changes` | Changes no query could retrieve |
| `cannot_judge` | Counts and up to three examples per change. Find all unjudged runs in `cannot-judge.jsonl`. |
| `conflict_sensitivity` | Counts of switches to a supported alternative and acknowledgments of conflicting evidence. The complete observations are in `conflict-sensitivity.jsonl`. |
| `proposed_classification` | The explanation isitright suggests for each finding, based on fixed rules. Attribution stays `UNDETERMINED` until you review it. |
| `budget` | Resources spent during the audit. |
| `finding_cap` | Counts discovered, retained and omitted by category. Stronger evidence takes priority when the report reaches `max_findings`. |

A finding’s `divergence` contains both answers, the question, citation checks, documents and expected behavior. Look at `world_diff` for the offset and text of a replacement. The discovered and displayed world IDs may differ after minimization.

| Question | Field to inspect |
|---|---|
| Which responses can pass? | `divergence.expectation.kind` can be `KEEP`, `CONFLICT`, `REPLACED`, `NEWER`, `ABSTAIN_OR_FLAG`, `UNRESOLVED` or `UNDEFINED`. See [expected responses](research-changes.md). |
| Which values have support? | Check `accepted`, `value`, `conflicting`, `targets`, `role` and `basis`. For `UNRESOLVED`, compare both `readings`. |
| Did a switch cause the finding? | In `conflict_sensitivity`, compare `changed_to_alternative`, `unchanged` and `change_unknown`. Check the individual verdict. The `world_finding` entry describes the entire world. |
| Did one particular failure become more likely? | Check `failure_kinds`. With several kinds, `rate_increase_of_the_shown_failure` and `rate_note` explain the paired result for the displayed failure alone. |
