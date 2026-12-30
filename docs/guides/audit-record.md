# Publish an audit record

Suppose you publish an eval set and want readers to know how many cases you audited, without sharing the questions or the database. Every pack writes an *audit record* alongside the report. You can publish the counts and keep the evidence needed to verify them privately.

## What it says

In the [invoice suite](../sql/audit-a-suite.md), the audit found two counterexamples in three cases. The headline tells you how often the search came up empty. It found no counterexample in **33.3% of cases (1 of 3)**. That doesn’t establish that the remaining answer is correct.

| Outcome | What the reader learns |
|---|---|
| No counterexample found | The search found no disagreement within its budget. |
| Counterexample found | The audit established a disagreement under the pack’s rules. |
| Observed failure | A run failed without establishing a higher failure rate. |
| No verdict | The audit couldn’t settle the case. |
| Not supported | The audit couldn’t handle this input. |

The record includes the date, versions, pack, SQL engine where applicable and range of actual attempt counts. It lists shared settings only, so a missing setting may have varied across cases. Check the full report for native confirmation of an emulated result.

<span id="what-it-does-not-say"></span>

## Decide what you can share

The record omits case IDs, questions, code, data, file paths, seeds and error messages. The record contains no explicit per-case outcomes. However, aggregate counts may reveal how individual cases turned out. For example, in a one-case suite, the totals disclose the result.

| File | Where it belongs |
|---|---|
| `audit-record.json` and `audit-record.md` | In the public repository if the counts are safe to share. |
| `audit-record.salt` and the full JSON report | Together in private storage. You need both for verification. |

Keep the output directory and `*.salt` out of version control. Windows does not apply the owner-only file mode used for the salt on other platforms, so choose a folder only you can read. If you select `--format markdown`, the audit still writes a record but won’t save the JSON report you need later.

## Put it in the repository of an eval set

After running the [SQL suite example](../sql/audit-a-suite.md), use its output directory to create the two files you can commit.

```console
isitright record publish artifacts/first-suite .isitright
```

The command validates the JSON against the record schema and regenerates the Markdown. It refuses a destination containing the salt. Review the files in `.isitright/` before committing them.

## Check a record

To check that the published counts belong to this run, use the private report and salt from the same directory.

```console
isitright record verify .isitright/audit-record.json artifacts/first-suite/suite_report.json \
  --salt-file artifacts/first-suite/audit-record.salt
```

```text
The record describes this report: 3 cases, the same outcomes and the same digest of the cases.
```

A match returns `0`. A mismatch returns `1` and the command tells you what differs.

??? note "What a reviewer can verify"

    The command recomputes the outcomes, settings and a keyed digest (HMAC-SHA-256) of the case IDs, tasks and inputs. A match connects the record to that report. It can’t establish who ran the audit or whether they chose representative cases. The record gives the day of the audit, so it can’t order runs made on the same day.

    Anyone with the salt can check a guess about the inputs against the digest. If the salt leaks, run a fresh audit to generate a new one.
