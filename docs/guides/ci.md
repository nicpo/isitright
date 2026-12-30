# Use in CI

You can run an audit in continuous integration (CI) and have it block a change when it finds a problem. By default it won’t. For example, the [invoice suite](../sql/audit-a-suite.md) checks three SQL queries on changed versions of a small database, called [worlds](../glossary.md#world){.ir-term}. It finds problems with two of them, and the job still passes. To block the change, choose a failure policy.

## Policies

Try this from the repository root after [creating the example database](../get-started/sql.md#1-create-a-database). The command writes a report and exits with `3` because at least one counterexample passes the domain checks.

```console
isitright sql suite \
  --database example.sqlite \
  --cases examples/sqlite/cases.jsonl \
  --constraints examples/sqlite/constraints.yaml \
  --output-dir artifacts/domain-counterexample \
  --fail-on domain-counterexample \
  -q
```

| Value of `--fail-on` | What blocks the build | Invoice suite exit |
|---|---|---|
| `none` (default) | No finding blocks it. Input errors and unaudited suites still matter. | `0` |
| `domain-counterexample` | A counterexample whose own world is [domain validated](../concepts/validity-and-fidelity.md#what-covers-a-change). | `3` |
| `any-counterexample` | Any eligible counterexample, even if your rules don’t cover the change. | `3` |

If you select `domain-counterexample` and see a warning that no qualifying world was validated, check your rules. The command keeps your policy. It won’t automatically broaden it.

### Live-agent gates

The [shop example](../get-started/agents.md) shows why the policy matters. The agent cancelled an order on a tie, but the audit ran out of budget before it could establish a higher failure rate.

| If you want to block a build when… | Choose | Does the shop finding count? |
|---|---|---|
| A paired test establishes a higher failure rate | `--fail-on rate-increase` | No |
| Even one eligible run fails | `--fail-on observed-failure` | Yes |
| A paired test establishes a higher failure rate, and the finding breaks an invariant | `--fail-on invariant-violation` (agent pack only) | No |

If you wrote a world by hand and supplied no validation function, the report marks it `NOT_ASSESSED`. The policy can still block a build because of it, so check for yourself that those records could occur.

<span id="one-policy-for-equivalent-evidence"></span>

### The same policy in each pack

The same choice can have a different name in another pack. A blocked build always exits with `3`.

| Pack | Count a rate increase | Count a lone observed failure | Require domain validation |
|---|---|---|---|
| Agents | `rate-increase` or `any-finding` | `observed-failure` | Unavailable |
| Research | `rate-increase` or `any-counterexample` | `observed-failure` | `domain-counterexample` |
| Live data analysis | `rate-increase` or `any-counterexample` | `observed-failure` | `domain-counterexample` |

For a deterministic research case, `any-counterexample` also counts a disagreement without a rate test. With `domain-counterexample`, the counterexample itself must pass domain validation. A lone observed failure won’t trigger that policy.

The `data check` command audits recorded programs and has no `--fail-on` option. Read its report even when it exits with `0`.

## Runs that audited nothing

If every case is `UNSUPPORTED` or `INCONCLUSIVE`, or the suite is empty, SQL, research and data audits exit with `4`. A mixed suite with at least one audited case follows your policy. Check the skipped count too.

If you expect a suite to be empty or impossible to audit, add `--allow-unaudited` and the command will follow your ordinary policy instead. It doesn’t hide other mistakes, so a bad path or an invalid option still returns `2`. The `agents run` command uses different codes, listed below.

## Emulated findings

A SQL result found in DuckDB can depend on the translation. By default, an unverified emulated finding stays out of the policy count. To include it, add `--fail-on-emulated` alongside the policy. With `--fail-on none` the extra flag alone has no effect.

PostgreSQL verification runs by default unless you pass `--no-verify-native`. For BigQuery, Trino and PrestoDB, [set up confirmation](../sql/confirm.md) with `--confirm`. A confirmed finding counts automatically. A difference that disappears on the native engine is an emulation artifact. If the summary says the finding wasn’t confirmed, check the verification status to distinguish a different native result from a timeout or missing connection.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Completed, and the policy (default `none`) did not trigger |
| `1` | Internal error; a replay that did not reproduce; `INCONCLUSIVE` from `agents run` |
| `2` | Invalid input, including no valid world in `agents run`, or `--max-money` with an agent that reports no cost |
| `3` | The opt-in `--fail-on` policy triggered |
| `4` | No case was audited (every case `UNSUPPORTED` or `INCONCLUSIVE`, or no cases), unless `--allow-unaudited` |

## SQL suite on every change

In this GitHub Actions example, replace the database, cases and constraints paths with your own. The upload runs even if the policy blocks the build, so reviewers can inspect `suite_report.md` and [replay a case](replay-and-export.md).

```yaml
name: sql-audit
on: [pull_request]
jobs:
  audit:
    runs-on: ubuntu-latest
    steps:
      - uses: actions/checkout@v4
      - uses: actions/setup-python@v5
        with: {python-version: "3.12"}
      - run: pip install isitright
      - run: >
          isitright sql suite
          --database data/shop.sqlite
          --cases evals/shop.jsonl
          --constraints rules/shop.yaml
          --output-dir artifacts/sql-audit
          --fail-on domain-counterexample -q
      - if: always()
        uses: actions/upload-artifact@v4
        with: {name: sql-audit, path: artifacts/sql-audit}
```

Only upload artifacts to a location approved for the data in them. Reports can contain private rows. Agent traces and `agent.log` may also include credentials echoed by a tool.

## Live agents in CI

Use fixed worlds or pinned `--world` IDs on pull requests when every run must meet the same expectation. Schedule generated worlds separately and [budget for paired runs](tune-live-audits.md) if you choose `rate-increase`. To check saved traces without paying for another agent run, [replay them offline](replay-and-export.md#replay).
