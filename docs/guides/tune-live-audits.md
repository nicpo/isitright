# Choose a live audit budget

If you can afford 50 agent runs, you can’t test 50 changes. The audit needs a [baseline](../glossary.md#baseline){.ir-term} on the original records too, and it may repeat a failure to see whether the change made the agent less reliable.

This guide counts **agent runs**. One run can make several model calls, so estimate the cost of a complete run before choosing a limit.

## Decide what you want to learn

| Your question | Start with | What to look for |
|---|---|---|
| Can the agent handle these specific cases? | Fixed worlds, one trial per world and `--no-sequential` in the agent pack | Inspect each failed trace. |
| Can I find an unexpected failure? | Generated worlds and a cap on runs | Check which changes the agent actually saw. |
| Does this change make failures more frequent? | Leave sequential testing enabled and reserve runs for pairs | Look for [a rate decision](../concepts/live-agents.md#sequential-testing-per-world). |

## Count the runs

By default, the agent pack runs the agent four times on the original records. All changes share those four baseline runs. Each change then takes four runs on the changed records. If the first change needs 20 follow-up pairs, that adds 40 runs and brings the total to 48 of your 50 runs. The test can reach a decision sooner.

| Limit | What it controls |
|---|---|
| `--max-worlds` | How many changed [worlds](../glossary.md#world){.ir-term} the agent pack can try. A world may take many runs. |
| `--max-runs` | The total runs available for the baseline, changed worlds and follow-up comparisons. Leave room for minimization if you enable it. |
| `--max-seconds` | Elapsed time. A run already in progress can finish after the limit. |
| `--max-money` | Spending based on the [costs your agent reports](../agents/run-your-agent.md#reporting-the-stack-and-the-cost). The last run can take you over budget. |

For [live data analysis](../data/run.md), start with `--baseline-runs`. For [research agents](../research/connect.md), use `--runs` and `--seconds`. The example below uses the agent pack.

## Compare stopping rules

The agent pack groups worlds by the kinds of changes they exercise. It can stop trying one group after a stretch without a finding, or stop the entire search after a stretch with neither a new finding nor a new feature. The length of that stretch is called *patience*. Before paying for a large audit, use a scripted agent to see how to compare different rules on one recording. You’ll run the script once per world, then examine the saved results offline.

From the repository root, with the [agent quick start](../get-started/agents.md) dependencies installed, run the shop’s careful script on just two worlds. Disabling both patience rules lets you try different stopping points later.

```console
isitright agents run \
  --trust-code \
  --scenario examples/agents/shop/scenario.py:SCENARIO \
  --agent-command "python examples/agents/shop/scripted_agent.py" \
  --worlds generated \
  --attempts 300 \
  --max-worlds 2 \
  --trials 1 \
  --no-sequential \
  --stratum-patience 0 \
  --run-patience 0 \
  --max-runs 5 \
  --output-dir artifacts/tuning-run
```

Compare the rules on the saved report. This command makes no new agent calls.

```console
isitright agents stopping \
  --report artifacts/tuning-run/report.json \
  --trust-code
```

In the first command’s output, look for `Runs: 3`. The script ran on the original records and on two changed worlds. In the second command’s table, every setting shows `2/2` under **worlds run** and `0/0` under **worlds with findings** because the script passed both. That checks the setup, but two worlds can’t distinguish rules that all wait at least 30 worlds. To choose a setting, repeat the exercise with a script that makes mistakes and raise both `--max-worlds` and `--max-runs` within your budget.

By default the audit waits for 30 quiet worlds or 10% of the ranked worlds, whichever is larger. The **share** column lets you compare alternatives to that 10%. Look for the smallest share that keeps findings in the groups you care about. The comparison can only include worlds the original audit ran. The data pack has no equivalent stopping-rule replay.

You can also ask whether a different order would have reached the first failure sooner. This command reorders the worlds in a finished report and shows how many each ordering needed. It makes no agent calls.

```console
isitright agents order --report artifacts/tuning-run/report.json --trust-code
```

The careful script never failed, so this report shows no findings for any ordering. Try the command on a report that contains failures. The comparison includes only worlds the audit ran. If the audit stopped early, the result favors the order it used.

The default `--stratum-patience` stops a group after ten worlds without a finding. Set `--run-patience-share 0` to use only the fixed `--run-patience` count. Setting `--run-patience 0` disables that run rule.

## Check why the audit stopped

In `report.json`, compare `worlds_run` with `worlds_judged` and check `search.budget.runs`. If many runs had no verdict, inspect the errors before adding more runs. Ten consecutive unjudged worlds can stop a group or the whole audit. The offline comparison won’t accept a report stopped this way.

A script can help you test the setup, but your own agent may fail on different worlds. Compare the [shop experiment](../concepts/live-agents.md#tuning-the-run-rule) with your results before adopting its settings.
