# Quick start: data analysis

When a customer places an order without a recorded amount, should that order count toward the average? Two programs that agree on today’s sales can answer this differently tomorrow.

You’ll run two hand-written Python programs offline, inspect the two rows that make them disagree, then replay and export the example. From the repository root, install isitright with the data extra.

```console
python -m pip install -e ".[data]"
```

<span id="1-look-at-the-task"></span>

## Step 1. Find the original answer

In `examples/data/quickstart/orders/task.yaml` the question asks “What is the mean amount of the north region? Round to 2 decimal places.” Here are the six orders in `data/orders.csv`.

```text
order_id,region,amount
1,north,20.0
2,north,25.0
3,south,40.0
4,north,25.0
5,south,10.0
6,east,
```

The reference drops missing amounts, then takes the mean of the north rows: `north = df[df["region"] == "north"]["amount"].dropna()`. On this data the answer is 23.33.

`examples/data/quickstart/programs.jsonl` holds two recorded programs, the code an agent would have executed. Both print 23.33 on this table, so both match the reference on the original data. The first divides the sum by the number of north rows (`sum() / len(north)`); the second uses `.mean()`.

<span id="2-audit-the-programs"></span>

## Step 2. Audit the programs

Run the recorded programs on up to 100 changes each. The `--reuse 50` option lets the audit reuse a Python process for up to 50 runs. Use `--trust-code` only for programs you trust. isitright doesn’t fully isolate it from your computer.

```console
isitright data check examples/data/quickstart/orders --programs examples/data/quickstart/programs.jsonl \
  --trust-code --attempts 100 --reuse 50 --output artifacts/quick-start-data
```

```text
orders:run-1: COUNTEREXAMPLE_FOUND
orders:run-2: NOT_FOUND_WITHIN_BUDGET
2 program(s) checked, 1 with a minimized disagreement. Report: artifacts/quick-start-data
```

??? note "Before you audit your own programs"

    isitright limits how long each program runs and how much memory it uses. On Linux and macOS it checks memory at short intervals, which gives approximate protection, not a guaranteed upper bound on memory. See [what the limits protect](../data/run.md#the-host-and-what-it-does-not-protect).

<span id="3-read-the-finding"></span>

## Step 3. Explain the disagreement

In `artifacts/quick-start-data/report.md`, find `orders:run-1`. The reference returned 25.0 and the program returned 12.5. Why did the program halve the answer?

The minimized world, `artifacts/quick-start-data/findings/orders_run-1_1/orders.csv`, has two rows:

```text
order_id,region,amount
4,north,25.0
6,north,
```

The audit moved order 6 from east to north, then minimized the example by removing the other four rows. The order’s amount was already missing. On the original data, every north order had an amount, so both calculations used the same denominator.

| Calculation | What it counts now | Average |
|---|---|---|
| Reference and second program | One known amount | 25 ÷ 1 = 25 |
| First program | Two orders | 25 ÷ 2 = 12.5 |

The [comparison rule](../data.md#comparison) allows a difference of 0.01 plus a small floating-point margin, so rounding can’t explain this gap. The report says `STRUCTURAL` because the example supplies no business rules. Check whether a north order can actually have a missing amount before deciding to keep the case. In `report.json`, the `attribution_status` field is `UNDETERMINED`: the audit doesn’t decide whether the program or the question is at fault.

<span id="4-replay-and-export"></span>

## Step 4. Replay and export

Use the saved report to check that you can reproduce both answers on the same rows.

```console
isitright data replay artifacts/quick-start-data/report.json --trust-code
```

```text
Reproduced both answers and the disagreement.
  every expected outcome reproduced
```

Once you’ve decided which calculation you want, export the finding for a regression test.

```console
isitright data export artifacts/quick-start-data/report.json --output artifacts/quick-start-data/export
```

```text
Exported 1 eval case(s) to artifacts/quick-start-data/export
```

The export directory holds `cases.jsonl` and, per case, the dataset, the question, the reference program and the expected answer: a regression case for the next version of your agent.

<span id="5-the-program-that-holds-up"></span>

## Step 5. Check the second program

In the **Worlds executed** column, `orders:run-2` has 96. The audit tried 100 changes and found no disagreement in the 96 it executed (`NOT_FOUND_WITHIN_BUDGET`). A different dataset or a larger search could still expose a problem.

<span id="6-the-live-mode-described-not-run-here"></span>

<span id="7-your-own-task"></span>

## Try your own task

To test a calculation you already have, [prepare the question, files and reference](../data.md#a-task) and [record your program](../data/run.md#a-recorded-program). Repeat Step 2 with those paths and a fresh output directory.

To see whether your agent notices the missing amount and changes its code, [run a live audit](../data/run.md#test-the-agent-on-the-changed-files). This calls the agent again, so set a budget before using a paid model.
