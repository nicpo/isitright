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

The audit starts with four baseline runs. It considers up to ten changed worlds and stops when it reaches a budget. The 60 runs include repeats. The $5 limit uses costs reported after calls, so the final call can take you over the limit.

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

Use `--world` to request a specific world. Keep the scenario and generation settings that produced it. A generated world's id is `g<hash>_<families>`; the hash covers what the mutations change, so the same world has the same id under any seed, hint arm or attempt budget, and the id from a report can be used in a later run.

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

The report's `worlds` list shows every world run and the best-ranked worlds not run. A stopped stratum reads "no finding in n of m worlds". Neither is evidence of correctness.

## What is in a finding

Start with **Findings** in `report.md`. Follow the example directory to see the [files for that run](run-your-agent.md#what-a-run-records). For a missed refund, compare `trace.jsonl` with `state_after.json`. Did the agent call the right tool? Did the service actually return the money?

Then check **Observed failures**. In the [shop example](../get-started/agents.md#step-4-trace-the-failure), the changed case failed six times and the five paired baseline runs all passed. The paired test still hadn’t reached a decision when the run budget ran out. You can investigate the six failures without assuming you know how often the agent will fail in production.

??? note "How to read validity"

    A fixed world with no validator runs and is graded, and its `validity` stays `NOT_ASSESSED` (no tier is claimed, in the world's entry, the finding, the case and `report.md`); a world whose validator reports problems is `INVALID` and is not run. Read a grade on a `NOT_ASSESSED` world as conditional on that world as run.

    A run in which a timer or interference left a state your rules reject is not judged: it is listed with `invalid_world`, counted in `report.md`, and is evidence neither way. If no changed world has a judged run, the case is `INCONCLUSIVE`. A case's tiers are those every searched world reached, so one world with an [undeclared response fault](../concepts/validity-and-fidelity.md#timers-response-edits-and-the-world-that-runs) removes `DOMAIN_VALIDATED` from the case; each finding keeps its own.

??? note "How to read the counts and intervals"

    The `observation` field records failures out of judged runs and lists errors and unjudged runs separately. It includes a descriptive 95% Wilson interval for each world and its paired baseline. The interval and paired test describe one comparison. Testing many worlds increases the chance of a false alarm.

    Under **Worlds tested**, the report gives a nominal upper bound on the expected number of false rate increases if no change mattered. Multiply the number tested by 0.05. This is an upper bound on an expected count, not a guarantee for the whole audit. See [evidence](../concepts/evidence.md) and the [report reference](../reference/report.md).

## Costs, in practice

The default stopping rule waits for a stretch of worlds that add nothing new. It uses the larger of 30 and 10% of the ranked worlds. With 1,000 ranked worlds that means 100 quiet worlds, so the default limit of 50 worlds can stop the run first. Set `--run-patience-share 0` for a fixed threshold. The 10% share is a heuristic measured on one scenario. Its usefulness is not established outside the shop. [Check the rule on your own runs](../concepts/live-agents.md#tuning-the-run-rule).

To estimate the cost of a finding, count the calls at each stage.

- Screening costs nothing: it replays the baseline trace on each candidate world without the agent.
- A world is first run `--trials` times (default 4). Only a world with a failed run among them goes on to the sequential test, whose pairs are new runs: a run of the world and a fresh baseline run, so a world that goes the full `--max-trials` pairs costs 4 + 40 runs at the defaults. A world with no failure costs `--trials` runs and no baseline run. The baseline runs made before the search (`--trials`) are not reused as pairs, and the first `--trials` runs of the world take no part in the test: choosing a world because it failed does not bias the test.
- `isitright agents order --report report.json --trust-code` re-ranks a finished run's executed worlds under each ordering and prints how many worlds each needs before the first finding. It runs nothing and costs nothing. Only executed worlds are placed, so a run stopped early is biased toward its own ranking.

## Add hints

If the search rarely reaches a policy boundary, give it a [hint](../glossary.md#hint){.ir-term}. The example below assumes you have connected a model client to the sample proposer. Replace the scenario path and confirm only names that appear in your file. Add `--hints hints.yaml` to your audit command.

```console
isitright agents hints propose --trust-code --scenario my_scenario.py:SCENARIO \
  --proposer examples/proposers/model_proposer.py:PROPOSER --output hints.yaml
# edit hints.yaml: set each hint's status to confirmed, proposed or rejected
isitright agents hints confirm hints.yaml --accept lookup_by_name
```

`propose` needs a proposer, which isitright does not ship: `examples/proposers/model_proposer.py` shows where a model client plugs in (its key is read from the environment when called, never stored). If you would rather paste a prompt into a chat, see [Agent setup](../onboarding/agents.md#hints) and write the file by hand; `confirm` and `--hints` read it the same way. `confirm --scenario REF --trust-code` re-checks each hint against the scenario first.

## Replay and export

To check the recorded evidence without another model call, replay the report. Add `--findings-only` to skip other runs. After reviewing the findings, use the second command to create eval cases.

```console
isitright agents replay --report artifacts/first-run/report.json --trust-code
isitright agents export artifacts/first-run/report.json --output evals/agent-findings.jsonl
```

Export writes the findings graded `RATE_INCREASE`. A finding graded `OBSERVED_FAILURE` is left out, and the command says how many; `--include-observed` exports them too.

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
