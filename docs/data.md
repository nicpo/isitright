# Data analysis agents

The data pack audits evals for agents that write and run Python to answer questions about files. A sales assistant might calculate an average from a CSV or compare monthly reports. When its answer matches yours, isitright changes the data to see whether the calculation still works. Each changed version of the files is called a [world](glossary.md#world){.ir-term}.

Suppose every order in the north has a known amount. Two programs agree on the average. One divides the sum by the number of orders, while the other counts only orders with a known amount. What happens when an order arrives without a price?

## Quick start

With the [data extra installed](get-started/index.md), run the two supplied programs from the repository root. The command executes the scripts locally, so use trusted code. It makes no model calls.

```console
isitright data check examples/data/quickstart/orders --programs examples/data/quickstart/programs.jsonl \
  --trust-code --attempts 100 --reuse 50 --output artifacts/quick-start-data
```

In `artifacts/quick-start-data/report.md`, look for `orders:run-1`. The audit reduced the example to two north orders. One amount is 25 and the other is blank. The reference averages the one known amount and gets 25. The first program divides by two and gets 12.5. [Follow the walkthrough](get-started/data.md) to inspect the rows and replay the finding.

<span id="two-modes-from-one-subject"></span>

## Frozen and live audits

| Your question | Command | What runs |
|---|---|---|
| Does the calculation hold up? | `data check` | The saved Python code runs on changed files. This is a *frozen audit*. |
| Would my agent repeat the mistake? | `data audit` | The agent sees the changed files and can write different code. This is a *live audit*. |

A failure in one mode doesn’t predict a failure in the other. If the agent notices the blank and changes how it calculates the average, the live answer can be right even though the original code failed. We’ve compared the two modes once, on data tasks, and [frozen findings did not transfer to a live agent that wrote new code](concepts/live-agents.md#choosing-which-worlds-to-run). [Choose how to run the audit](data/run.md) based on which question you need to answer.

## A task

Start with one directory per question. The orders example needs only `task.yaml`, `gold.py` and `data/orders.csv`. Add the other files when you have rules or hints to share.

```text
task.yaml          id, question, files, answer policy, output files
gold.py            the reference program
constraints.yaml   optional domain rules
hints.yaml         optional declared hints
data/              the data files (or data_dir in task.yaml)
```

The task file, `task.yaml`, names the question and the files the program can read. You can also use it to say how close an answer has to be. This one accepts answers within 0.01.

```yaml title="task.yaml"
id: orders
question: What is the mean amount of the north region? Round to 2 decimal places.
files:
  - file: orders.csv        # a collection named orders; add key: id to use a column as the key
answer:                     # optional; defaults come from the question text
  abs_tol: 0.01
  basis: the question asks for two decimal places
```

The gold program, `gold.py`, is your reference. It calculates the right answer from the files, so isitright can run it on each changed version and find out what the answer should be there. Store the answer in `result`, a dictionary that maps each answer name to its value.

```python title="gold.py"
import pandas as pd

df = pd.read_csv("orders.csv")
north = df[df["region"] == "north"]["amount"].dropna()
result = {"north_mean": round(float(north.mean()), 2)}
```

Check the reference against the question. Here it excludes missing amounts. If your team counts those as zero, settle that rule before blaming the program.

## Worlds

isitright changes rows and cells, then writes a new file for the program to read. For example, it can blank out an amount, copy an order, move an order to another region or make two amounts equal. [Mutation families](concepts/worlds-and-mutations.md#families) lists the kinds of changes. The new file keeps the original column order, and the program opens it with its own `pd.read_csv` call, as it did before.

isitright identifies each row by its position in the original file, which appears as `__row` in the report. If your table has an ID column, set it as the `key` in `task.yaml` and the report uses those IDs instead.

??? note "How are values written to the changed file?"

    Use these details when you compare a changed file with the original.

    - **Missing values.** isitright records a missing cell as `None` and writes it as an empty field.
    - **Text that looks missing.** pandas reads text such as `NA`, `null` and `nan` as a missing value, so isitright never writes that text into a cell.
    - **Integers.** pandas chooses each column’s type when it reads the file. An integer column that gains a missing value becomes `float64`, as it would for your agent.
    - **Floats.** isitright writes a decimal point, so a float column stays a float column.
    - **Dates.** Dates and timestamps are text in the file.
    - **Column names.** If a name contains a dot, the report shows a similar character (U+2024) in its place. The file keeps the original name.

isitright reads CSV and Parquet files. Parquet needs the `parquet` extra. The audit skips a table if it has more than 5,000 rows, repeated column names, a custom index or a column that mixes types. The report gives the reason.

## Comparison

Every report records how isitright compared the answers and why. Start with the question. If it asks for two decimal places, isitright normally allows a difference of 0.01. That means 1.20 and 1.21 can pass even though they round differently. If your eval requires an exact match, set the tolerance explicitly.

| What the question specifies | How the audit compares numbers |
|---|---|
| No decimal places specified | Allow for floating-point noise using absolute and relative tolerances of `1e-9`. |
| One precision | Allow one unit in the last decimal place requested. |
| “Round `r_value` to two decimal places and `p_value` to four” | Allow 0.01 for `r_value` and 0.0001 for `p_value`. |
| Multiple precisions with no clear assignment | Try the coarsest and finest. If the verdicts differ, leave the answer unjudged. |

??? note "Resolve ambiguous precision"

    Put each precision after its answer name in the same sentence. If the precision comes first, the question contradicts itself or an answer is left out, check `precision_undetermined` and `precision_undetermined_otherwise` in the report. For example, “to two decimal places for `r_value` and to four for `p_value`” can leave both assignments unclear.

    In `task.yaml`, `per_answer` maps answer names to decimal places. Names ignore case and punctuation. The entries settle only the named answers. Set `abs_tol` to override the question for all remaining answers. Tolerances must be finite and nonnegative.

??? note "How floating-point differences affect a verdict"

    The numeric threshold is `abs_tol + rel_tol * abs(expected)` plus a margin of two units in the last place of the larger floating-point magnitude. This margin absorbs representation error. For example, 2243963.30 and 2243963.31 differ by slightly more than 0.01 in floating-point arithmetic. You can configure the margin with `ulps`.

    At `1e16` the default margin is 4. Distinct integers beyond `2^53` and long decimals can compare equal. Check that the comparison fits your task before relying on it for large identifiers or precise financial amounts.

For other answer types, check the shape of the result. The InfiAgent-DABench format uses `@name[value]` pairs, so a program can return several named values together.

- **Text**: equal after trimming and case folding (`text: none` for exact). One pair of quotes around a single value (`'Kuwait'`) is ignored.
- **Named answers**: names are compared after normalization, values by their kind. A bare value stands for a task with one named answer. A list equals the same items in a comma-separated string, with or without brackets and quotes (`['a', 'b']`), and a list of names has no order.
- **Groups**: when the first answer name comes round again (`@continent_name[...]` `@r[...]` ... repeated per continent) the answer is a list of groups. Groups are matched by the value of their first answer, so their order does not matter. A reference program returns the same shape as a list of dicts.
- **Frames**: columns, dtype kind, values; the index is ignored unless the policy says `strict`.
- **An undefined reference answer** (the mean of an empty column, a division by zero that makes a correlation NaN) is not compared: the world is inconclusive in the frozen audit and is not run on the agent in live mode.

## Hints

A [hint](glossary.md#hint){.ir-term} tells the search which columns and values are worth changing. isitright finds most of them for you by reading three things: the program’s code, the table’s columns and the question. It never uses the gold answer.

| What isitright finds | Hint | Example |
|---|---|---|
| The files the program reads | `scope` | `pd.read_csv("orders.csv")` |
| A column the program or the question uses | `column` | “mean of `amount`” |
| A value the program compares with a column | `literal` or `threshold` | `df["amount"] > 100` |
| A column the program sorts or ranks by | `ordering` | `nlargest(5, "amount")` |

To add your own, write them in `hints.yaml` using the [hint format](reference/hints.md). If a model suggested a hint, mark it `proposed`. It can steer the search but never counts as evidence that a change is realistic.

## Constraints

Some changes can’t happen in your business. A *constraint* tells isitright to leave them out. Declare your rules in `constraints.yaml` using these kinds: `range`, `one_of`, `not_null`, `unique` and `row_count`.

For example, `{kind: row_count, collection: orders, min: 3}` keeps at least three orders in the table. You can set `min`, `max` or both. isitright checks every changed table against your rules, and checks again each time it removes rows to simplify a finding. The example you see will never have fewer than three orders.

Without any rules, a finding is marked `STRUCTURAL`. That means the file is well formed, but you still need to decide whether the change could happen.

If you already describe your table with a pandera schema, install the `data-schema` extra and import the rules from it.

```python
from isitright.packs.data.pandera_import import constraints_from_pandera

rules, notes = constraints_from_pandera("orders", schema)
```

Read `notes` after the import. It lists the pandera checks that have no equivalent in isitright, so the audit doesn’t apply them.

## What a result means

Check **Worlds executed** in `report.md`. For the second orders program, 96 worlds ran and none exposed a disagreement. The status `NOT_FOUND_WITHIN_BUDGET` describes those checks. If no world could be judged, you’ll see `INCONCLUSIVE` instead. Look in `extensions.data.world_counts` for execution and comparison failures.

Before adding a finding to your eval set, check the rows that remain. A correlation calculated on just two rows can be misleading. If your task needs at least three, add a `row_count` rule and rerun. A finding marked `STRUCTURAL` still needs your judgment about whether those rows can occur together.

For a live audit, compare the number of failures with the number of judged runs. If the agent sometimes changes its approach, the same data can produce different answers across runs.

<span id="a-recorded-program"></span>
<span id="the-host-and-what-it-does-not-protect"></span>
<span id="the-memory-limit-by-platform"></span>
<span id="commands"></span>
<span id="long-audits-resume-and-the-run-cache"></span>
<span id="agent-adapters"></span>

## Run and operate

- [Save a recorded program](data/run.md#a-recorded-program) with the code your agent actually ran and its answer.
- [Review how programs run](data/run.md#the-host-and-what-it-does-not-protect), including [memory limits by platform](data/run.md#the-memory-limit-by-platform).
- [Run a recorded or live audit](data/run.md#commands), then replay or export a finding.
- [Resume an interrupted check](data/run.md#long-audits-resume-and-the-run-cache) with the original settings.
- [Connect an agent](data/run.md#agent-adapters) to test its response to changed data.
