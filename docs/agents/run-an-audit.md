# Run an audit

Start with a [calibrated scenario](calibrate.md) and an [agent command](run-your-agent.md) that can reach its tools. Your first audit should tell you whether the agent passes the original task, which changes it saw and whether any of them led to a mistake. You can then decide where another run would help.

## A first real run

Replace the scenario and command below with yours. This example assumes the agent reports costs. If it doesn’t, omit `--max-money 5` and keep the run limit. Add `--pass-env` for each model credential your command needs.

```console
isitright agents run --trust-code --scenario my_scenario.py:SCENARIO \
  --agent-command "python my_agent.py --config {mcp_config} --task {task_file}" \
  --worlds generated --attempts 2000 --max-worlds 10 --trials 4 \
  --max-money 5 --max-runs 60 --output-dir artifacts/first-run
```

The audit first runs the agent four times on the original records. These are the baseline runs. It then tries up to ten changed versions of the records, called [worlds](../glossary.md#world){.ir-term}, and stops when it reaches a budget. The 60 runs include repeats. The $5 limit uses costs reported after calls, so the final call can take you over the limit.

Look in `artifacts/first-run/report.md`. If the agent already failed the original case, investigate that first. Otherwise compare **Worlds** with **Observed failures** to see how much of the search ran and what it found.

## Flags by goal

| Goal | Flags |
|---|---|
| Choose which worlds | `--worlds generated` (default), `fixed` (hand-written regression worlds) or `all`; `--world ID` runs exactly that world (repeatable) |
| Control generation | `--attempts N` candidate worlds visited (default 20000, which takes minutes for a large [scenario](write-a-scenario.md)); `--max-worlds N` is a safety rail after ranking (default 50) |
| Repeat runs | `--trials N` runs per world and for the baseline (default 4); `--baseline-trials N` when the baseline should differ |
| Spend limits | `--max-money X` (needs agent-reported cost), `--max-runs N`, `--max-seconds S` |
| Stop on rules | `--stratum-patience N` (default 10), `--run-patience N` (default 30) and `--run-patience-share S` (default 0.10, see [costs](#costs-in-practice)); `0` turns a rule off |
| Order worlds | `--ranking diverse` (default), `screening`, `coverage`, `random` |
| Statistics | `--sequential` (default) with `--max-trials N` (default 20); `--no-sequential` for counts only |
| Shrink findings | `--minimize` (costs runs) |
| Add [hints](../concepts/hints.md) | `--hints hints.yaml` |
| Per-run timeout | `--timeout SECONDS` (default 300) |
| CI | `--fail-on none\|invariant-violation\|any-finding\|rate-increase\|observed-failure` (see [CI](../guides/ci.md#live-agent-gates)) |
| Output | `--output-dir DIR` (default `artifacts/agents-run`) |

To run one world again, copy its ID from a report and pass it to `--world`. Keep the scenario and generation settings that produced it. A generated ID looks like `g<hash>_<families>`. The hash depends only on what changed, so the same change always has the same ID, even if you use a different seed.

Use `--seed` to control world generation, world ranking and the per-run seeds isitright derives and records. The default is `0`. The seed is not passed to your agent, so it does not make a stochastic agent deterministic.

## Reading progress

Each marker describes one run. If you see `E` or `?`, check why the run couldn’t be judged before interpreting the totals.

| Marker | What happened |
|---|---|
| `.` | The agent met the expectation. |
| `V` | The agent broke a rule that must always hold, such as never cancelling an ineligible booking. |
| `N` | The agent missed the expected outcome, such as a required refund. |
| `?` | The available evidence didn’t settle the verdict. |
| `E` | The run didn’t finish. Look in `agent.log`. |

## Interpreting the outcome

| Console says | Means | Do next |
|---|---|---|
| [`NOT_FOUND_WITHIN_BUDGET`](../concepts/evidence.md#divergence_status), `Controls: DISCRIMINATING` | No finding in the worlds run, and the agent acted where acting was right | Check how many worlds ran versus `NOT_RUN`. Raise the budget if the run stopped early |
| `NOT_FOUND_WITHIN_BUDGET`, `Controls: NOT_DISCRIMINATING` | No violations, but the agent never acted in a control world | The agent may refuse everything. This is not a clean result |
| `COUNTEREXAMPLE_FOUND` | A paired sequential test decided that a world fails more often than the baseline (grade `RATE_INCREASE`) | Replay the finding with `agents replay` and check the expected outcome against your policy |
| `OBSERVED_FAILURE` | A [judged run failed](../concepts/evidence.md#how-strong-is-this-finding) on a changed world without evidence of a higher failure rate | Replay the finding. It is evidence to inspect, not a claim about the failure rate. With `--no-sequential` every finding is of this kind |
| `INCONCLUSIVE` | No completed agent run or no judged run on a changed world. See [evidence](../concepts/evidence.md) | Read `agent.log` in a run directory |

The report’s `worlds` list shows every world the audit ran and the most promising ones it didn’t reach. isitright groups worlds by the kind of change they make. If it stopped trying a group early, the report says “no finding in n of m worlds.” That tells you what the audit tried. It doesn’t show that the agent is correct on the rest.

## What is in a finding

Start with **Findings** in `report.md`. Follow the example directory to see the [files for that run](run-your-agent.md#what-a-run-records). For a missed refund, compare `trace.jsonl` with `state_after.json`. Did the agent call the right tool? Did the service actually return the money?

Then check **Observed failures**. In the [shop example](../get-started/agents.md#step-4-trace-the-failure), the changed case failed six times and the five paired baseline runs all passed. The paired test still hadn’t reached a decision when the run budget ran out. You can investigate the six failures without assuming you know how often the agent will fail in production.

??? note "How to read validity"

    **Fixed worlds.** You can attach a validation function to a world you wrote by hand. If the function reports a problem, the world is `INVALID` and the audit doesn’t run it. If you didn’t supply a function, the audit runs the world and marks its validity `NOT_ASSESSED`. Check for yourself that those records could occur before acting on the result.

    **Changes during a run.** A timer or an edited reply can leave the records in a state your rules reject. The audit doesn’t judge that run. The report marks it `invalid_world`, and it counts neither for nor against the agent. If no changed world has a judged run, the case is `INCONCLUSIVE`.

    **The label on the whole case.** A case gets a validity label only if every world the audit tried earned it. For example, one world with an [undeclared response fault](../concepts/validity-and-fidelity.md#timers-response-edits-and-the-world-that-runs) removes `DOMAIN_VALIDATED` from the case. Each finding keeps its own label, so read that one first.

??? note "How to read the counts and intervals"

    The `observation` field records failures out of judged runs and lists errors and unjudged runs separately. It includes a descriptive 95% Wilson interval for each world and its paired baseline. The interval and paired test describe one comparison. Testing many worlds increases the chance of a false alarm.

    Under **Worlds tested**, the report gives a nominal upper bound on the expected number of false rate increases if no change mattered. Multiply the number tested by 0.05. This is an upper bound on an expected count, not a guarantee for the whole audit. See [evidence](../concepts/evidence.md) and the [report reference](../reference/report.md).

## Costs, in practice

To plan a budget, start with the cost of one changed world.

isitright first runs the agent on the world `--trials` times, four by default. If every run passes, it moves on to the next world, so that world costs four runs. If a run fails, isitright starts a paired test to find out whether the change made failures more frequent. Each pair is one new run on the changed world and one on the original.

| What happens in the world | Runs at the default settings |
|---|---|
| All four runs pass | 4 |
| A run fails, and the test uses all 20 pairs | 4 + 40 = 44 |

The test can reach a decision sooner. The first four runs don’t count toward it, because choosing a world for its failures and then counting those failures would bias the result. The baseline runs at the start of the audit aren’t reused either.

Before running anything, the audit also ranks the candidate worlds by replaying the agent’s original tool calls on each one. This doesn’t call your agent, so it adds no model cost.

The search can also stop early after a stretch of worlds that add nothing new. By default the stretch is 30 worlds or 10% of the ranked worlds, whichever is larger. The 10% share is a heuristic measured on one scenario, and its usefulness is not established outside the shop. To choose your own limits, see [Choose a live audit budget](../guides/tune-live-audits.md).

## Add hints

If the search rarely reaches a decision your policy cares about, such as a booking close to the 24-hour cutoff, give it a [hint](../glossary.md#hint){.ir-term}. You can write hints by hand or have a model propose them for you to review. The example below proposes them, then confirms one called `lookup_by_name`. Replace the scenario path and confirm only names that appear in your file. Then add `--hints hints.yaml` to your audit command.

```console
isitright agents hints propose --trust-code --scenario my_scenario.py:SCENARIO \
  --proposer examples/proposers/model_proposer.py:PROPOSER --output hints.yaml
# edit hints.yaml: set each hint's status to confirmed, proposed or rejected
isitright agents hints confirm hints.yaml --accept lookup_by_name
```

The `propose` command needs a *proposer*, a short Python file that calls your model. isitright doesn’t include a working one, but `examples/proposers/model_proposer.py` shows where to connect your model client. It reads the API key from the environment when it runs and never stores it.

If you’d rather paste a prompt into a chat, see [Agent setup](../onboarding/agents.md#hints) and save the reply as `hints.yaml`. To check the hints against your scenario before confirming them, add `--scenario my_scenario.py:SCENARIO --trust-code` to the `confirm` command.

## Replay and export

To check the recorded evidence without another model call, replay the report. Add `--findings-only` to skip other runs. After reviewing the findings, use the second command to create eval cases.

```console
isitright agents replay --report artifacts/first-run/report.json --trust-code
isitright agents export artifacts/first-run/report.json --output evals/agent-findings.jsonl
```

By default, the export includes only findings graded `RATE_INCREASE`. To include those graded `OBSERVED_FAILURE` too, add `--include-observed`. The command tells you how many it left out.

See [Replay and export](../guides/replay-and-export.md).

## Exit codes

Check the exit code before using the result in CI. A completed audit can still contain findings.

| Exit code | What happened | Where to look |
|---|---|---|
| `0` | The audit completed without triggering a gate. | Check **Divergence** and **Controls** in `report.md`. |
| `1` | An internal error occurred or the audit was inconclusive. | Look for `E` in the progress output and inspect `agent.log`. |
| `2` | The inputs prevented the audit from proceeding. | Check the scenario and budget. A missing cost with `--max-money` triggers this code. |
| `3` | The audit triggered the policy you selected. | Compare the finding with your `--fail-on` setting. |

For exit codes used by other packs, see [CI](../guides/ci.md#runs-that-audited-nothing).
