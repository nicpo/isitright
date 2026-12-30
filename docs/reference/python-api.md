# Python API

Use `check` to inspect one SQL result in Python or `check_suite` to rank a collection of cases. If you already have a JSON report from any pack, [load it directly](report.md#reading-a-report-in-code).

| What you need | Where to start |
|---|---|
| Compare two queries | [SQL](#sql-pack) |
| Inspect the tools and rules in a scenario | [Tool-using agents](#agent-pack) |
| Check recorded analysis programs | [Data analysis](#data-pack) |
| Work with search results and citations | [Research](#research-pack) |
| Add a change or execution environment | [Core extensions](#core-extension-api-experimental) |

Run the examples from the repository root after [installing isitright](../get-started/index.md#the-examples-live-in-the-repository). Each pack’s example stands on its own.

## SQL pack

### `check`

After [creating the invoice database](../get-started/sql.md#1-create-a-database), run this example to compare the two ways of adding up balances. It prints the status and the change that exposed the difference.

```python
from isitright import check

case = check(
    database="example.sqlite",
    reference_sql="SELECT SUM(invoice_total - amount_paid) FROM invoices",
    candidate_sql="SELECT SUM(invoice_total) - SUM(amount_paid) FROM invoices",
    constraints_file="examples/sqlite/constraints.yaml",
)
print(case.divergence_status.value)
print(case.headline)
```

```text
COUNTEREXAMPLE_FOUND
Generated counterexample: queries diverge after a missing mutation
```

Here the change leaves a payment `NULL`. The first query skips the entire invoice, while the second still counts its total.

Pass the two SQL strings as keyword arguments. The function returns a `CaseReport`. Use `question` and `case_id` to identify the case in a report.

| Argument | Notes |
|---|---|
| `engine` | `"sqlite"`, `"postgres"` or `"duckdb"`: where the queries run. Defaults to the dialect's engine (SQLite when neither is given) |
| `dialect` | `"sqlite"`, `"postgres"`, `"bigquery"`, `"presto"` or `"trino"`: the SQL the queries are written in. BigQuery, Presto and Trino need `ddl` (table definitions), and the search runs on DuckDB. See [Data warehouses](../sql/data-warehouses.md) |
| `params` | A dict that fills `<NAME>` and `{{ NAME }}` in the queries ([query templates](../sql/data-warehouses.md#query-templates)) |
| `confirm` | A native host that re-runs findings on your engine with the state written into the query text: `BigQueryHost`, `TrinoHost` or `ConnectionHost` from `isitright.packs.sql.native`. Each refuses text that still names a real table. `BigQueryHost` and `TrinoHost` need the `bigquery` or `trino` extra |
| `gold_trusted`, `gold_trust_basis` | Whether you know the reference is right, and how you decided. See [Audit a suite](../sql/audit-a-suite.md) |
| `database`, `ddl` | Exactly one. Give the SQLite path or a string of table definitions (data definition language, or DDL) |
| `constraints`, `constraints_file` | JSON Schema [domain rules](../sql/domain-constraints.md) as a dict, or a YAML or JSON file |
| `config` | A [`CheckConfig`](#checkconfig) instance |
| `validator` | A trusted `CandidateStateValidator` callback. See [Domain constraints](../sql/domain-constraints.md) |
| `verify_native` | Re-execute DuckDB findings on PostgreSQL. Defaults to on when available |

The audit works on a copy. A query outside the supported subset can return `UNSUPPORTED`. Catch `isitright.SqlInputError` separately for invalid inputs such as incompatible settings.

### `check_suite`

Use the same database to check the three pairs in the [suite example](../sql/audit-a-suite.md). The returned `AuditReport` contains one case per pair.

```python
from isitright import check_suite

suite = check_suite(
    cases="examples/sqlite/cases.jsonl",
    database="example.sqlite",
    constraints_file="examples/sqlite/constraints.yaml",
)
print(len(suite.cases))
```

```text
3
```

For `cases`, supply a JSONL path or a list of `isitright.SuiteCase` objects. Each case supplies `case_id`, `reference_sql` and `candidate_sql`. Set `question`, `gold_trusted` and `gold_trust_basis` per case. The database, comparison, validation and confirmation settings above apply across the suite.

### `CheckConfig`

Pass `config=CheckConfig(max_attempts=200)` to either function to limit the search. Import `CheckConfig` from `isitright`. These are the defaults when you omit the configuration.

| Field | Default |
|---|---|
| `seed` | `0` |
| `max_attempts` | `500` |
| `timeout_seconds` | `30.0` |
| `max_result_rows` | `10000` |
| `minimization_max_attempts` | `500` |
| `column_policy` | `"positional"` |
| `ordering_policy` | `"auto"` |
| `float_mode` | `"isclose"` |
| `float_relative_tolerance`, `float_absolute_tolerance` | `1e-9`, `1e-12` |
| `column_vectors` | `False`. With unordered comparison, compare each column as its own sorted vector |
| `null_as_zero` | `False`. Count NULL as 0 before comparing |
| `nan_as_zero` | `False`. Count a numeric NaN as 0 before comparing |
| `booleans_as_numbers` | `False`. Count true as 1 and false as 0 before comparing |
| `vector_tolerance` | `"absolute"`. `"isclose"` applies the relative tolerance to column vectors too |
| `vector_sort` | `"numeric"`. `"text"` sorts unordered column vectors by the text of each value |
| `empty_results_ignore_columns` | `False`. Two results without rows match whatever their columns |
| `reference_columns` | `None`. Compare only these reference columns (0-based) |
| `wall_time_seconds` | `None`. Stop the search after this long. The report says the time cap stopped it |
| `numeric_policy` | `"strict"`. Use `"by_value"` to compare numbers across types. |
| `rows_as_set` | `False`. When enabled, count duplicate rows once in unordered comparisons. |
| `nested_scope` | `"path"`. Use `"column"` to vary every field in a nested column the query reads. |

The `contained` column policy permits extra candidate columns. See [SQL result comparison](sql-comparison.md) for compatible settings and [benchmark presets](sql-comparison.md#benchmark-presets).

### Reading the result

On a `CaseReport`, start with `divergence_status` and `headline`. Inspect `findings` for the evidence and `search.rejected` for changes the audit discarded. On an `AuditReport`, iterate over `cases` first. See the [field reference](report.md#casereport).

<span id="agent-pack"></span>

## Tool-using agents

Load a trusted Python scenario to check its identity and how many hand-written worlds it supplies. Loading the file executes its Python code. This example uses the booking scenario from the [agent quick start](../get-started/agents.md).

```python
from isitright.packs.mcp.model import load_scenario

scenario = load_scenario("examples/agents/booking_scenario.py:SCENARIO")
print(scenario.id, len(scenario.fixed_worlds))
```

```text
booking-cancellation 4
```

Use [`isitright agents run`](cli.md#isitright-agents-run) to run the agent. To [write a scenario](../agents/write-a-scenario.md), import the following classes from `isitright.packs.mcp.model`.

| Class | What to supply |
|---|---|
| `McpScenario` | The task, starting state, tools, layout, oracle and world specification. Add hints and fixed worlds as needed. |
| `ToolDef` | Tool name, description, input schema and handler. Set `writes=True` for a tool that changes state. |
| `ScenarioOracle` | A reference procedure, invariants and the rules for comparing outcomes and writes. Record assumptions explicitly. |
| `Invariant` | A name, description and a `check(before, after, trace)` function returning a list of violation messages. |
| `Layout` | The mapping between service records and the collections the search can edit. |
| `FixedWorld` | A named example, its role, how to build it and any checks or interferences. |
| `Expectation` | A name, description and test of the expected outcome in a fixed world. |

Use `isitright.core.entities` for the schema, `isitright.core.spec` for tools and world rules, and `isitright.core.hints` for search hints.

<span id="data-pack"></span>

## Data analysis

With the `data` extra installed, check the first recorded program in the [orders example](../get-started/data.md). Review the supplied programs first because `trust_code=True` allows them to run.

```python
from pathlib import Path

from isitright.packs.data.audit import AuditConfig, DataAudit
from isitright.packs.data.programs import load_programs
from isitright.packs.data.task import load_task

root = Path("examples/data/quickstart")
task = load_task(root / "orders")
programs = load_programs(root / "programs.jsonl")
config = AuditConfig(trust_code=True, attempts=100, reuse=50)
with DataAudit(task, config) as audit:
    case = audit.check_frozen(programs[0])
print(case.case_id, case.divergence_status.value)
```

```text
orders:run-1 COUNTEREXAMPLE_FOUND
```

These modules are under `isitright.packs.data`.

| Name | How to use it |
|---|---|
| `task.load_task(directory)` | Read a [task directory](../data/run.md) into a `DataTask`. |
| `audit.DataAudit(task, config)` | Enter this context manager once per task. Call `check_frozen(program)` for each recorded program to get a `CaseReport`. |
| `audit.AuditConfig` | Set `trust_code=True` only for reviewed programs. Choose `seed`, `attempts`, `depth`, `timeout_seconds`, `memory_mb`, `cache_dir` and `parallel` for the run. |
| `live.run_live(audit, agent, program=..., config=..., budget=...)` | Use `LiveConfig` for trial and world limits. A data agent supplies `name`, `model` and `solve(question, directory)`. |

Use `comparison.AnswerPolicy.for_question(text)` and `comparison.DataComparator` to inspect how answers are compared. The answer policy can specify precision per answer or use `ulps` to allow a number of representable steps between floating-point values. A comparison that depends on an undetermined precision stays inconclusive. See [execution limits](../data/run.md) for how `memory_enforcement()` and `DataHost.describe()` describe process limits. The worker process doesn’t sandbox untrusted code.

## Research pack

To see which article the keyword search ranks first, build a BM25 index over the [bridge collection](../get-started/research.md) and request one result.

```python
from pathlib import Path

from isitright.packs.research.documents import load_corpus
from isitright.packs.research.retrieval import FrozenStats, build_index

state = load_corpus(Path("examples/research/corpus"))
documents = state.entities("documents")
index = build_index(FrozenStats.from_documents(documents), documents)
hits = index.rank("Halvorsen Bridge completed", k=1)
print(hits[0].id)
```

```text
bridge-halvorsen-history
```

These modules are under `isitright.packs.research`.

| Module | Main entry points |
|---|---|
| `retrieval` | `FrozenStats.from_documents(documents, retriever)` records the collection statistics. Pass them to `build_index(stats, documents)` for `bm25`, `hashed-dense` or `hybrid`. |
| `support` | `check_support(report, documents, judge, kind)` runs a [citation check](../research/interpret.md#l2-support-of-a-claim). `QuoteContainsAnswer` records a word match in `answer_present_in_quote` and never returns `SUPPORTED`. Implement `SupportJudge` for a judgment about meaning. |
| `http_server` | `build_app(host, run_dir, token)` serves the [audit tools over HTTP](../research/connect.md#http-for-hosted-agents). Supply a nonempty bearer token. |
| `runs` | `RecordedRun.own_retrieval` holds the agent’s own search log for comparison. It doesn’t change the results the audit returns. |

The `Retriever` interface, `FrozenIndex`, `EmbeddingIndex`, `HybridIndex`, `hashed_embedding` and `sentence_transformers_embedder` are Python building blocks. The [audit CLI](cli.md#isitright-research-check-corpus) selects a built-in retriever and serves its own tools. Connecting an agent over MCP doesn’t switch the audit to the agent’s external search server.

## Evidence and eval cases

Use the top-level imports for reports and the evidence module for exported cases.

```python
from isitright import AuditReport, CaseReport
from isitright.core.evidence import EvalCase
```

The [report example](report.md#reading-a-report-in-code) loads a complete audit. For exported SQL cases, use `export_eval_cases` and `rerun_eval_case` from `isitright.packs.sql.replaying`. See [how to recheck the original disagreement](../guides/replay-and-export.md#what-to-do-with-an-exported-case).

## Core extension API (experimental)

The extension interfaces may change. Pin the version you test when adding your own implementation.

| Protocol | Method | Module |
|---|---|---|
| `Mutator` | `family`, `target`, `consumes`, `propose(spec, world, hints)` | `isitright.core.mutations` |
| `Host` | `fidelity`, `prepare(spec, world)` (a context manager) | `isitright.core.hosts` |
| `Subject` | `kind`, `run(handle, task)` | `isitright.core.subjects` |
| `Oracle` | `kind`, `name`, `description`, `judge(task, before, run)` | `isitright.core.oracles` |
| Constraints | `Range`, `OneOf`, `NotNull`, `Unique`, `FunctionalDependency`, `Aggregate`, `RowExpr`, `JsonSum`, `Pattern` and `PythonConstraint` | `isitright.core.constraints` |
| `register_hint_kind` | Add a [hint](../concepts/hints.md) kind | `isitright.core.hints` |
| `search` | `search(spec, base, hints, mutators, evaluate, *, budget, seed=0, depth=2, ...)` | `isitright.core.search` |

Use `status="proposed"` for a draft declarative rule. A `PythonConstraint` checks a candidate after generation. Its `reads` list specifies which fields it covers and `reads_when` can restrict coverage to particular records. Use `WorldSpec.coverage_exempt` for [bookkeeping fields](../concepts/validity-and-fidelity.md#exempt-bookkeeping-fields) that need no rule.

See [Write a mutator or host](../guides/extending.md).
