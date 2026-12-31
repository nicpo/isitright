# CLI reference

Choose a command by what you have ready to audit. Append `--help` to any command to see the options in your installation. Run `isitright --version` to identify the installed package.

| I have… | Start here | Use the result |
|---|---|---|
| Two SQL queries or a file of pairs | [`sql check`](#isitright-sql-check) or [`sql suite`](#isitright-sql-suite) | [Extract rows](#isitright-sql-slice) or [test a fix](../sql/audit-a-suite.md#test-a-fix-on-the-same-invoice) |
| An agent that takes actions through tools | [`agents run`](#isitright-agents-run) | Compare [rankings](#isitright-agents-order) and [stopping rules](#isitright-agents-stopping) |
| Analysis code or an agent that writes it | [`data check`](#isitright-data-check-tasks) or [`data audit`](#isitright-data-audit-task) | [Check the saved result](#isitright-data-replay-report) |
| Documents and a question | [`research check`](#isitright-research-check-corpus) | [Replay a finding](#isitright-research-replay-artifact) |
| A completed audit | [Publish counts](#isitright-record-publish-source-destination) or [verify a record](#isitright-record-verify-record-report-salt-file-file) | [Interpret exit codes](#exit-codes) |

## `isitright sql check`

Compare one pair on changed data. Supply `--database` or `--schema`. The [SQLite quick start](../get-started/sql.md) includes both query files. Choose `--dialect` for the syntax used in the files and `--engine` for the system that executes them.

### Query files and data

| Option | Default | What it controls |
|---|---|---|
| `--reference` | required | Path to the reference query, a single read-only `SELECT`. |
| `--candidate` | required | Path to the query the agent wrote. |
| `--database FILE` | none | SQLite file |
| `--schema` | none | A file of table definitions in the input SQL dialect. Use this instead of `--database`. |
| `--constraints FILE` | none | JSON Schema domain rules, YAML or JSON |
| `--dialect sqlite\|postgres\|bigquery\|presto\|trino` | follows `--engine` | The SQL the queries are written in. `bigquery`, `presto` and `trino` run on `duckdb` |
| `--engine sqlite\|postgres\|duckdb` | by `--dialect` | Where the queries run. `postgres` is native. `duckdb` is emulated. If you omit both options, the engine is SQLite. |
| `--param NAME=VALUE` | none | Fills `<NAME>` and `{{ NAME }}` placeholders in both queries (repeatable) |
| `--gold-trusted` / `--gold-untrusted` | unknown | State that the reference query is right or is not known to be. The report says so beside a finding |

### When results count as equal

| Option | Default | What it controls |
|---|---|---|
| `--preset` | none | Use the [benchmark rules](sql-comparison.md#benchmark-presets) for `bird` or `spider2`. Omit individual comparison overrides. |
| `--ordering auto\|ordered\|unordered` | `auto` | `auto` requires order only when the reference has a top-level `ORDER BY` |
| `--column-policy` | `positional` | Match columns by position, by name (`by_name`), by both (`names_and_positions`) or allow extra candidate columns (`contained`). |
| `--reference-columns 0,2` | all | Compare only these reference columns (0-based) |
| `--column-vectors` / `--no-column-vectors` | off | Compare columns as independent sorted vectors when unordered |
| `--numeric-policy` | `strict` | Keep numeric types distinct or compare numbers by value with `by_value`. |
| `--float-mode` | `isclose` | Use the tolerances below or choose `exact`. |
| `--float-rtol X`, `--float-atol X` | `1e-9`, `1e-12` | Relative and absolute tolerances for `isclose`. |
| `--null-as-zero` / `--no-null-as-zero` | off | Count NULL as 0 when comparing |
| `--nan-as-zero` / `--no-nan-as-zero` | off | Count a numeric NaN as 0 when comparing. Text is never read as NaN |

### Search limits

| Option | Default | What it controls |
|---|---|---|
| `--seed` | `0` | Repeat the search order for the same settings and inputs. |
| `--max-attempts N` | `500` | Candidate worlds |
| `--minimization-attempts N` | `500` | [Minimization](../concepts/minimization-and-replay.md) budget |
| `--timeout SECONDS` | `30.0` | Per query |
| `--max-result-rows` | `10000` | Maximum rows to read per query result. |
| `--wall-time SECONDS` | none | Stop the search after this long. The report says it was stopped by the time cap |
| `--nested-scope` | `path` | Generate and change the nested paths the queries read. Use `column` for all fields in those columns. |

### Native confirmation

| Option | Default | What it controls |
|---|---|---|
| `--verify-native` / `--no-verify-native` | on | Re-execute DuckDB findings on PostgreSQL when installed |
| `--confirm bigquery\|trino\|connection` | none | Re-run findings on a native host with the state inlined |
| `--connection MODULE:FUNCTION`, `--trust-code` | none | The function for `--confirm connection`: `run(sql) -> (columns, rows)` |
| `--bq-project`, `--max-bytes-billed`, `--env-file` | none, 100 MiB | BigQuery project, cap on bytes billed per query, a file from which only `GOOGLE_APPLICATION_CREDENTIALS` is read |
| `--trino-host`, `--trino-port`, `--trino-user`, `--trino-catalog`, `--trino-schema` | `localhost`, 8080, `isitright`, `memory`, `default` | Trino server for `--confirm trino` |

### Reports and CI

| Option | Default | What it controls |
|---|---|---|
| `--output-dir DIR` | `artifacts/check` | Destination for the case report and evidence. |
| `--format json\|markdown\|both` | `both` | Choose JSON, Markdown or both. |
| `--fail-on` | `none` | Exit with `3` on `domain-counterexample` or `any-counterexample` when the selected [CI policy](../guides/ci.md) applies. |
| `--fail-on-emulated` | off | Count an emulated counterexample that no native engine verified (`sql check`, `sql suite`) |
| `--allow-unaudited` | off | Exit with the policy's code when no case was audited, instead of 4 (also `research check`, `data check`, `data audit`) |

With `--format both`, look for `case_report.json` and `case_report.md`. A counterexample also gives you `counterexample.sql` and `replay.json`. Use a fresh output directory for PostgreSQL or DuckDB.

## `isitright sql suite`

Run [a file of query pairs](../sql/audit-a-suite.md). Replace `--reference` and `--candidate` with `--cases` and set reference trust per case using `gold_trusted`. The comparison, search, confirmation and CI options above still apply.

| Option | Default | What it controls |
|---|---|---|
| `--cases FILE` | required | One JSON object per line with `case_id`, `reference_sql` and `candidate_sql`. Include `question` if available. |
| `-v`, `--verbose` | off | Every case and written artifact |
| `-q`, `--quiet` | off | Totals and the report directory only |
| `--output-dir DIR` | `artifacts/suite` | Writes `suite_report.json`, `suite_report.md` and `cases/NNNN-<id>/` |

## `isitright sql replay REPORT`

Rebuild the recorded database and compare both results with the saved outputs. Each query has a `--timeout` of 30 seconds and a `--max-result-rows` limit of 10,000 by default.

## `isitright sql export REPORT --output FILE`

Append one JSON object per counterexample. Repeating the command appends the same cases again. See [Replay and export](../guides/replay-and-export.md).

## `isitright sql slice`

Extract rows for one reference query into a new SQLite file. For a suite, make a separate slice for each case.

| Option | Default | Notes |
|---|---|---|
| `--database FILE` | required | Input file |
| `--reference FILE` | required | Input file |
| `--output PATH` | required | A new SQLite file |
| `--cap N` | `25` | Joined tuples of the reference query to keep |
| `--pad N` | `5` | Rows kept of each table only a subquery names |

## `isitright agents run`

Run a [scenario](../agents/write-a-scenario.md) on the original records, then on the selected changes. The [run budget](../guides/tune-live-audits.md) can stop the audit before it tries every eligible world.

### Connect the agent

| Option | Default | What it controls |
|---|---|---|
| `--scenario REF` | required | `module:attr` or `file.py:attr`. The referenced code is executed |
| `--agent-command CMD` | required | `{mcp_config}`, `{task_file}`, `{run_dir}` are substituted |
| `--trust-code` | required | Allow the scenario’s Python code to run. |
| `--pass-env NAME` | none | A variable the agent receives, such as its model API key (repeatable). The agent gets no other variable beyond the [allowlist](../agents/run-your-agent.md#environment). A name that is not set: exit code 2 |
| `--timeout SECONDS` | `300.0` | Per agent run |
| `--hints FILE` | none | A [hints](../concepts/hints.md) file. Confirmed hints count as declared, others as proposed |

### Select worlds

| Option | Default | What it controls |
|---|---|---|
| `--worlds generated\|fixed\|all` | `generated` | Use generated changes, fixed examples or both. |
| `--world ID` | none | Run only this world, repeatable |
| `--seed N` | `0` | Seed for world generation, ranking and the per-run seeds isitright records. The agent itself doesn’t receive this seed. |
| `--attempts` | `20000` | Limit the candidates visited during generation, before the agent runs. |
| `--ranking diverse\|screening\|coverage\|random` | `diverse` | Choose the order in which to try worlds. |
| `--max-worlds` | `50` | Maximum number of ranked worlds to try. |

### Repeat and stop

| Option | Default | What it controls |
|---|---|---|
| `--trials` | `4` | Initial runs per changed world. Also sets the size of the shared baseline unless overridden. |
| `--baseline-trials` | `--trials` | Runs on the original records before testing changes. |
| `--sequential` / `--no-sequential` | on | Follow up on failures with fresh pairs. |
| `--max-trials N` | `20` | Most pairs per world for the [sequential test](../concepts/live-agents.md#sequential-testing-per-world). Each pair is two runs (the world and a fresh baseline run) |
| `--stratum-patience` | `10` | Stop a group after this many worlds without a finding. Use `0` to disable. |
| `--run-patience` | `30` | Minimum stretch without a finding or a new feature before stopping. Use `0` to disable this rule. |
| `--run-patience-share` | `0.10` | Wait for the larger of this fraction of ranked worlds and `--run-patience`. Use `0` for the fixed count alone. |
| `--minimize` / `--no-minimize` | off | Costs runs |
| `--max-money X` | none | Needs agent-reported cost |
| `--max-runs N`, `--max-seconds S` | none | Cap the total number of runs or elapsed seconds. |

### Save the results

| Option | Default | What it controls |
|---|---|---|
| `--output-dir DIR` | `artifacts/agents-run` | Destination for reports and run directories. |
| `--fail-on none\|invariant-violation\|any-finding\|rate-increase\|observed-failure` | `none` | Exit code 3. `any-finding` and `rate-increase` need a decided rate increase. `observed-failure` also trips on an observation ([CI](../guides/ci.md#live-agent-gates)) |

## `isitright agents replay`

Give `--report FILE` and `--trust-code` to check the recorded runs offline. Add `--findings-only` to skip unrelated runs. The default is `--no-findings-only`. If the recorded scenario path no longer resolves, supply `--scenario file.py:SCENARIO`. An unresolved path returns `2`.

## `isitright agents export REPORT --output FILE [--include-observed]`

Append the task, world, recorded trace and verdict for each eligible finding. Include `--include-observed` to save failures without a rate decision.

## `isitright agents order`

Use `--report FILE` to compare how many executed worlds each ranking would visit before its first finding. The random comparison uses `--random-seeds 100` by default. Use `--trust-code` when loading scenario code.

## `isitright agents stopping`

[Compare stopping rules](../guides/tune-live-audits.md#compare-stopping-rules) on a completed run with `--report FILE` and `--trust-code`. This uses the worlds the audit ran and makes no new agent calls.

| Option | Default | What to change |
|---|---|---|
| `--shares` | `0,0.02,0.05,0.1,0.2,0.5` | Comma-separated values of `--run-patience-share` to compare offline. |
| `--run-patience` | `30` | Minimum quiet stretch across groups |
| `--stratum-patience` | `10` | Quiet stretch within one group |
| `--ranking` | `diverse` | Also accepts `screening`, `coverage` and `random` |

The help for `agents stopping` also mentions two settings you specify on [`agents run`](#isitright-agents-run) when you record the audit. The offline comparison can only use worlds that the audit actually tested.

| Set on `agents run` | Default | Effect on `agents stopping` |
|---|---|---|
| `--max-worlds` | `50` | Sets how many worlds can enter the recording. Raise it before recording if you need a larger comparison. |
| `--run-patience-share` | `0.10` | Sets the share used during the audit. Use `--shares` on `agents stopping` to compare several values without running the agent again. |

For a fuller comparison, disable both patience rules in the original audit with `--run-patience 0` and `--stratum-patience 0`. Ten consecutive worlds without a judged run can still stop a group or the audit. The comparison rejects reports stopped by that limit.

## `isitright agents hints propose`

Supply `--scenario REF`, `--proposer REF` and `--trust-code`. The proposer reads the task, policy and tool schemas and may call a model. Use `--output` to change the destination from `hints.yaml`.

## `isitright agents hints confirm FILE`

Review the [proposals](../onboarding/agents.md#hints) before confirming. Repeat `--accept NAME` to select individual hints. Omitting it confirms every proposal. To check them against the scenario first, supply `--scenario REF` and `--trust-code`.

## `isitright data check TASKS`

Check saved programs on one task directory or a directory of tasks. Supply `--programs FILE.jsonl`, `--output DIR` and `--trust-code`. The [data walkthrough](../get-started/data.md) includes two example programs.

| Option | Default | What it controls |
|---|---|---|
| `--only TASK_ID` | all | Repeat to select several tasks. |
| `--attempts`, `--depth`, `--seed` | `300`, `2`, `0` | Search budget, changes per path and random seed. |
| `--findings` | `1` | Findings to keep per program. |
| `--timeout`, `--memory-mb` | `30` seconds, `2048` MB | [Execution limits](../data/run.md) for each program. |
| `--reuse` | `1` | Runs per host process. A larger value trades isolation for speed. |
| `--serial` / `--no-serial` | off | Check programs one at a time. |
| `--cache DIR`, `--resume` / `--no-resume` | off | Store finished runs or continue an interrupted audit with the same settings. |

Use `--allow-unaudited` to override [exit code 4](#exit-codes). Recorded programs have no `--fail-on` policy.

## `isitright data audit TASK`

Run a live agent with `--agent module:callable`, `--output DIR` and `--trust-code`. To check whether the agent repeats a mistake in saved code, also supply `--programs FILE`.

| Option | Default | What it controls |
|---|---|---|
| `--agent-kwargs` | `{}` | JSON object passed to the agent factory. |
| `--pass-env NAME`, `--env-file FILE` | none | Name each variable the process needs. An existing value takes precedence over the file. |
| `--agent-timeout` | `600` seconds | Time per agent run. |
| `--attempts`, `--seed` | `300`, `0` | Search budget for both recorded and live searches, and random seed. |
| `--baseline-runs` | `3` | Initial runs on the original task and on each changed world. |
| `--allow-failing-baseline` / `--no-allow-failing-baseline` | off | Continue if a baseline run fails. Otherwise the command exits with `2`. |
| `--max-trials` | `20` | Maximum fresh pairs after an initial failure on a changed world. |
| `--max-worlds`, `--ranking` | `40`, `diverse` | World cap and ranking. Alternatives are `screening`, `coverage` and `random`. |
| `--stratum-patience`, `--run-patience`, `--run-patience-share` | `10`, `30`, `0.10` | [Stopping rules](../guides/tune-live-audits.md#compare-stopping-rules). |
| `--max-runs`, `--max-money`, `--max-seconds` | unset | Total runs, reported spending and time. |

Choose a [live CI policy](../guides/ci.md#the-same-policy-in-each-pack) with `--fail-on` (default `none`). The `--allow-unaudited` option suppresses exit `4`. Look for `findings/<id>/replay.json` and the dataset alongside it.

## `isitright data replay REPORT`

Use `--trust-code` and select a finding with `--finding` (default `1`). Replay checks the saved reference and comparisons, including code the agent returned, without asking it to write new code.

## `isitright data export REPORT --output DIR [--include-observed]`

Write `cases.jsonl` and the data, question, reference program and expected answer for each case. Add `--include-observed` to include lone observed failures.

## `isitright research check CORPUS`

Supply a directory or JSONL file, `--task FILE` and `--output DIR`. Choose one [source of answers](../research/connect.md#subjects).

| Option | What runs |
|---|---|
| `--stand-in NAME` | A supplied script such as `careful` or `credulous`. |
| `--recorded-run FILE` | Recheck a saved answer. |
| `--agent module:attr` | Load your agent in process with `--trust-code`. |
| `--agent-command CMD` | Start a program with `--trust-code`. Use `{mcp_config}`, `{task_file}` and `{run_dir}` in its command and repeat `--pass-env NAME` for required variables. |

The [bridge walkthrough](../get-started/research.md) starts with `findings-cases.md`. Use `report.json` for the detailed results.

| Option | Default | What it controls |
|---|---|---|
| `--retriever` | `bm25` | [Search method](../research/connect.md#compare-search-results). The alternatives are `hashed-dense` and `hybrid`. |
| `--hints FILE` | none | Additional hints as a JSON list. |
| `--attempts`, `--depth`, `--seed` | `500`, `2`, `0` | Search budget, path length and random seed. |
| `--runs` | `1` or `4` | Four initial runs for stochastic agents, one otherwise. |
| `--max-runs`, `--seconds`, `--max-money` | unset | Limit calls, elapsed time or reported cost. |
| `--timeout` | `600` seconds | Time per agent command. |
| `--screen` / `--no-screen` | off | Replay the original trace first to select changes the agent could see. |
| `--minimize` / `--no-minimize` | on | Try to shorten the example. |
| `--allow-failing-baseline` / `--no-allow-failing-baseline` | off | Continue even if the original answer fails. |
| `--support-judge` | none | Use `quote-contains-answer` or supply a [support judge](../research/interpret.md#l2-support-of-a-claim) with `--trust-code`. |
| `--record-runs DIR` | unset | Save runs for later use. |
| `--export-observed` | off | Write eval cases for observed failures during the audit. |

The same [`--fail-on` options](../guides/ci.md#the-same-policy-in-each-pack) apply as for live data analysis. The default is `none`. Use `--allow-unaudited` to suppress exit `4`.

## `isitright research replay ARTIFACT`

Recheck the recorded tool results and verdict offline. For a built-in script, replay also checks the report produced with the recorded seed. A live agent won’t be called.

## `isitright research export REPORT --output DIR [--include-observed]`

Save each eligible corpus, question and expected response in a separate JSON file. Use `--include-observed` to include observations without a rate decision.

## `isitright record publish SOURCE [DESTINATION]`

Read `audit-record.json` in the source directory and write validated JSON and Markdown to `.isitright` or the destination you choose. A destination containing a salt file is refused. [Keep the salt and report private](../guides/audit-record.md).

## `isitright record verify RECORD REPORT --salt-file FILE`

Compare the published counts, settings and case digest with the full report and private salt. A match returns `0`, a mismatch returns `1` and invalid input returns `2`. Verification checks which report the record describes. It can’t identify the author.

## Exit codes

| Code | Meaning |
|---|---|
| `0` | Completed without triggering the selected policy |
| `1` | Record mismatch, internal error, a replay that did not reproduce, or `INCONCLUSIVE` from `agents run` |
| `2` | Invalid input, including no valid world in `agents run` |
| `3` | The opt-in `--fail-on` policy triggered |
| `4` | No case was audited: every case `UNSUPPORTED` or `INCONCLUSIVE`, or no cases (`sql check`, `sql suite`, `research check`, `data check`, `data audit`). `--allow-unaudited` gives the policy's code instead. See [CI](../guides/ci.md#runs-that-audited-nothing) |
