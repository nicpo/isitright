# How an audit works

Suppose two SQL queries agree that customers owe 130. If the next invoice has no recorded payment, should the total change? Checking both queries against 130 again would miss the point. You need to know what each query returns on the new invoices.

That’s how isitright audits a passing eval. It keeps the question, changes something the answer depends on and checks the result against a reference for the changed case.

## The five inputs

You can see all five inputs in the [SQLite example](../get-started/sql.md). Some come from the database or the pack, so you don’t need five separate files.

| Input | In the invoice example |
|---|---|
| Task | How much do customers owe for last month’s invoices? |
| World specification | The database schema describes each invoice, including its total and payment amount. |
| Constraints | A payment can be missing. A recorded payment must be at least zero. |
| [Subject](subjects.md) | The query the agent wrote, `SUM(invoice_total) - SUM(amount_paid)`. |
| [Oracle](../glossary.md#oracle){.ir-term} | Your reference query, `SUM(invoice_total - amount_paid)`, recalculates the total for each database. |

## The loop

Follow one change through the search to see how the audit turns a difference into an example you can inspect.

1. Both queries return 130 on the original three invoices. This establishes the [baseline](../glossary.md#baseline){.ir-term}.
2. The audit proposes a [mutation](../glossary.md#mutation){.ir-term}. It adds an invoice for 100 with `NULL` in `amount_paid`. The database and your rules allow the change, so the audit runs both queries.
3. The queries disagree. The reference skips the invoice because subtracting `NULL` gives `NULL`. The agent’s query includes the 100 in the invoice total while its payment sum skips the missing value.
4. The audit tries removing rows and checks whether the same kind of difference survives. The [smaller example](minimization-and-replay.md) keeps two invoices. The reference returns 70 and the agent’s query returns 170.

The question to take back to the billing team is what a missing payment means. If it means “nothing paid,” the reference may need a correction. If it means “unknown,” ask how the team wants to report an incomplete total.

### What changes in other packs?

| Pack | What the audit changes | What it checks |
|---|---|---|
| [SQL](../sql/index.md) | Rows in a database | Whether the queries return the same result under the chosen comparison rules. |
| [Tool-using agents](../agents/index.md) | Service records, timing or replies | Whether the agent respects the policy and makes the expected changes. |
| [Data analysis](../data.md) | Rows and cells in files | Whether a saved program or a live agent agrees with the reference calculation. |
| [Research](../research/index.md) | Documents or search results | Whether the available evidence supports the answer and the citations hold up. |

<span id="what-the-search-guarantees"></span>

## What if the queries still agree?

The search can try another change or combine two. [Hints](hints.md) help it decide where to spend the remaining budget. If the budget runs out, `NOT_FOUND_WITHIN_BUDGET` means the search found no disagreement in the cases it checked. Look at [coverage](evidence.md#not-found-is-not-correct) before deciding whether to try more cases.

## Core and packs

If you’re extending isitright, the shared search, rule checks and report format live in `isitright.core`. Each pack supplies the parts that depend on your task, such as how to load a database, start a tool server or compare answers. The question, input files and reference come from your eval or the repository’s `examples/` directory.

You can [add a mutator or host](../guides/extending.md) to change how the search proposes or runs a case. [About](../about.md) explains how this approach relates to property-based testing.
