# Validity and fidelity

A query gives a different total when an invoice has a blank payment. Before you change the query, ask two questions. Can your billing system store that invoice? Would the same difference appear on the database you use?

[Validity](../glossary.md#validity){.ir-term} tells you which checks the data passed. [Fidelity](../glossary.md#fidelity){.ir-term} tells you what ran the query or served the agent’s requests. Either can change your next step.

!!! example "Scenario: A payment with no amount"

    The [SQLite walkthrough](../get-started/sql.md) uses rules that allow a missing payment. The changed rows pass those rules and SQLite runs both queries on a copy. The report shows `DOMAIN_VALIDATED` and `NATIVE_ISOLATED`.

    Remove the rule that covers the missing payment and the same disagreement can still appear. SQLite still ran the queries, but the report now shows only `STRUCTURAL` for validity. Check with the billing team before keeping the example.

## Constraints: saying what is allowed

A *constraint* describes a rule the data must satisfy. The schema can require an order to point to an existing customer. You can add a business rule requiring the payments to add up to the order total.

The search rejects candidates that break a rule and checks the rules again when it [shrinks an example](minimization-and-replay.md). A rule can also guide the search. For example, if the audit knows the total to preserve, it can split a payment into two amounts that add up correctly.

| Where you work | Where to describe the rules |
|---|---|
| SQL | [Domain constraints](../sql/domain-constraints.md) supplied with `--constraints`, alongside the database’s own checks. |
| Tool-using agents | The [scenario](../agents/write-a-scenario.md) and its `WorldSpec`. |
| Data analysis | The task’s [constraints file or imported schema](../data.md#constraints). |
| Research | The [document rules](../research/interpret.md) for dates, sources and revisions. |

## Validity tiers

Read the labels on the finding together. Each answers a different question. For example, a change can be visible to the agent even if no rule covers the changed value.

| Tier | Meaning | Example |
|---|---|---|
| `STRUCTURAL` | Keys, types, references and engine constraints hold | A foreign key points to an existing row |
| `DOMAIN_VALIDATED` | Every domain rule you provided holds, [a declared rule covers everything the world changed](#what-covers-a-change), and no reply was edited in a way its tool does not declare | `income >= 0`; payments sum to the order total |
| `REACHABLE` | The state can arise through the service's own operations | Built by the `prior_operation` family |
| `TASK_CONSISTENT` | The task's story still makes sense in this world | The customer named in the task exists, unless the [mutation](worlds-and-mutations.md#mutations) tests exactly that |
| `OBSERVABLE` | The agent can see the change through some read tool | A refund that no tool exposes is unobservable |
| `SIMULATOR_CONSISTENT` | A simulated user's knowledge matches the world | Reserved in the report format |

If the status is `INVALID`, a check rejected the world. With `INDETERMINATE`, the checks couldn’t establish validity. With `NOT_ASSESSED`, no assessment was made. For example, a hand-written agent world without a validator can run and receive a verdict with no validity tier.

### What covers a change

A rule about invoice totals tells you nothing about a missing payment. To earn `DOMAIN_VALIDATED`, the data must pass the supplied rules and declared domain rules must cover each change.

| The world | Is covered when |
|---|---|
| sets or removes a field | a declared rule reads that field |
| adds a row | declared rules read every field the new row carries |
| removes a row | a declared rule is about that table: it reads one of its fields, or bounds its rows (`RowCount`, `minItems`) |
| changes a parameter | a declared rule reads it (`@name`) |
| changes nothing (the original data) | there is at least one declared domain rule |

A removal only needs coverage at the table level. A rule about prices can therefore cover removing a row without telling you whether the business would allow the row to disappear. Check that separately.

??? note "Which fields count toward coverage?"

    The audit compares the world shown with the original, including edits and removals made during minimization. A rule on `customers.payment_methods.type` doesn’t cover `customers.payment_methods.label`. Replacing a whole embedded record counts every field it declares. For a single `json` field, a rule over the field covers an edit anywhere inside it.

    A declared rule such as `Range`, `OneOf` or `Aggregate` can count. Schema checks such as keys, types and SQL `CHECK` clauses still run, as do proposed rules, but neither establishes domain coverage. See [which SQL rules count](../sql/domain-constraints.md#which-rules-cover-a-change).

    A Python predicate checks candidates but can’t guide generation. Declare the fields it examines in `reads`, for example `reads=("orders.total", "payments.amount")`. A collection name covers membership and `@name` covers a parameter. Unknown names are rejected. Without `reads`, the predicate can reject a world but covers no changes.

    For a top-level field checked only on some records, `reads_when` limits coverage to those records. For example, a research rule that examines text only on retracted documents can’t cover a change to the text of an ordinary article.

### Exempt bookkeeping fields

Use `coverage_exempt` on `WorldSpec` for internal fields that can’t influence the agent, such as `documents.provenance` in the research pack or a synthetic row key in SQL. The default list is empty. Each exemption must name a schema field. An exemption alone can’t grant a tier or cover removing a row.

Keep a document’s title and source in the checks if the agent can use them. When a field lacks coverage, the report’s validity notes identify it. In the [shop example](index.md), look for `orders.items` and `payments.method_id`.

### Timers, response edits and the world that runs

The starting records can pass every check and still become invalid during the run. For example, an agent could change an order before a scheduled update to the same order takes effect.

- For a *timer*, the audit checks the state the change would leave behind. It checks the possible orders in which the timers fire, up to 500 firings in all. Beyond that it marks the world `INDETERMINATE` and skips it.
- After a timer fires, the audit checks again. If the change introduces a violation, the run is marked `invalid_world` and excluded from findings and paired comparisons. A hand-written change uses the fixed world’s validator when supplied.
- For a *response edit*, check whether the tool [declares the fault](../agents/write-a-scenario.md#response-faults). An undeclared edit can still run, but the finding shows `fault_model: UNDECLARED` and the world can’t earn `DOMAIN_VALIDATED`. The research tools declare no such faults.

??? note "What if a rule was already broken?"

    For schema and declarative checks, the audit can tell whether the same violation was present on the same record before the timer fired. A new violation on another record counts against the change. If the same record fails differently, a rule raises an exception or a Python validator was already reporting an error, the audit may be unable to separate the causes. It leaves that run unjudged.

In an agents case, the case tiers are the ones all searched worlds share. Check `validity_summary` and each finding’s own labels. In a research case the case tiers reflect the first finding. If `unobservable` is set, check which fields the read tools exposed before attributing the result to the agent.

## Execution fidelity

The *host* runs the query or program, or serves the agent’s tools. Look at `execution_fidelity.found_on` to see how the host produced the evidence.

| Value | Where it ran |
|---|---|
| `NATIVE_ISOLATED` | The intended engine or service on a disposable copy, or a separate Python process for data analysis. [Check the process limits](../data/run.md#the-host-and-what-it-does-not-protect) before running unfamiliar code. |
| `NATIVE_INLINE` | The intended query engine with example rows embedded in the query during confirmation. |
| `EMULATED` | Another engine, such as DuckDB running translated PostgreSQL, BigQuery, Presto or Trino SQL. |
| `SIMULATED` | A service implemented by your scenario or the research pack’s [built-in retriever](../research/connect.md#compare-search-results). |
| `GENERATED`, `REPLAY_ONLY` | Reserved values in the report format. |

If a native engine reruns an emulated finding, look at `verified_on` and [read the verification status](../sql/confirm.md). PostgreSQL uses `NATIVE_ISOLATED`. Inline confirmation uses `NATIVE_INLINE`. The queries may disagree for a different reason on the target engine. An `EMULATION_ARTIFACT` means the difference disappeared there and won’t trigger a counterexample gate in CI.
