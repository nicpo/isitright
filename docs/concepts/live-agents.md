# Live agents

In all six attempts, the shop agent cancelled an order when it should have left both orders alone. Why does the report stop short of saying the change made the agent more likely to fail?

A live agent can take different actions on the same records. To tell whether a change makes mistakes more frequent, isitright compares fresh runs on the changed records with fresh runs on the original ones.

## Observed failure versus rate claim

!!! example "Scenario: Six failures, five pairs"

    In the [shop walkthrough](../get-started/agents.md#step-3-check-an-ambiguous-order), two orders share the latest timestamp. The scenario says to choose neither, but the agent cancels the one listed last.

    The budget allows 12 runs. One checks the original case and one discovers the failure. That leaves ten runs, enough for five more attempts on each version.

| Stage | Original orders | Tied orders |
|---|---|---|
| First check | 1 pass | 1 failure |
| Five fresh pairs | 5 passes | 5 failures |
| Total | 6 passes | 6 failures |

Only the five fresh pairs enter the test. The first failure is what prompted the comparison, so counting it again would favor the very effect you’re trying to measure. With the default test, even five pairs that all go against the changed world fall short of the threshold. The finding’s `stability.sequential.decision` is `CONTINUE` because the budget ran out.

In `artifacts/shop/report.md`, look under **Observed failures**. You can investigate the agent’s choice immediately. If you need a claim about the failure rate, check the finding’s `evidence_grade` before deciding whether to spend more.

| Grade | What the evidence supports | Export and CI for `agents run` |
|---|---|---|
| `OBSERVED_FAILURE` | A judged run failed. The test hasn’t established a higher rate. | Export with `--include-observed`. The `observed-failure` gate includes this grade. |
| `RATE_INCREASE` | The paired test found evidence that the changed world fails more often. | Exported by default. The `any-finding`, `rate-increase` and `observed-failure` gates include it. |

A rate increase gives the case status `COUNTEREXAMPLE_FOUND`. If the audit found only observed failures, the case status is `OBSERVED_FAILURE`. If it couldn’t judge any run on a changed world, the case is `INCONCLUSIVE`.

## Baseline first

The [baseline](../glossary.md#baseline){.ir-term} tells you how reliably the agent handles the original task. If it already fails intermittently, inspect those runs before blaming a change. For tool-using agents, `--trials` sets the initial run count and `--baseline-trials` lets you choose a different count for the original case.

The audit also records the original tool calls and replies. This *trace* helps it decide which changes to try first.

## Choosing which worlds to run

For a simulated service, isitright can repeat the recorded calls on a changed world without calling the agent. This is *screening*. In the shop, the list of orders changed, so the recorded choices no longer tell you what the agent will do. The report labels that trace `STALE`.

| Screening result | Why it matters |
|---|---|
| `WRONG_IF_UNCHANGED` | The replies look the same but the old actions now fail. Screening gives this high priority. |
| `STALE` | A reply changed, so the agent might choose a different next step. |
| `UNSCREENABLE` | There’s no usable trace, the oracle can’t judge the result or the change is hidden. |
| `RIGHT_IF_UNCHANGED` | Repeating the same actions still works. A fresh run could still go wrong. |

By default, `--ranking diverse` groups worlds by the kinds of changes, what they affect and whether the reference acts. Each group is a *stratum*. The search takes the highest-ranked world from each group before coming back for a second from each. Look for `NOT_RUN` to see what the budget left out.

??? note "What can screening save?"

    Screening has not been shown to reduce live runs without losing genuine findings. In the one comparison on data tasks, the agent wrote new code on the changed files and the frozen findings didn’t carry over. To measure savings you’d need to compare the same worlds, model and budgets with and without screening and count the findings each approach missed.

    Use `--ranking screening` for strict screening order, `coverage` to prioritize feature coverage or `random` for a seeded shuffle. The `agents order` command reorders executed worlds offline. It can’t tell you what would have happened on skipped worlds.

## Tuning the run rule

The search can stop after a stretch of worlds adds neither a finding nor a previously unseen feature. The default stretch is the larger of 30 and 10% of the ranked worlds. With 1,000 worlds that’s 100, so the default `--max-worlds` cap of 50 for tool-using agents can stop the audit first.

The 10% share is a heuristic. Its usefulness is not established outside the shop. Read the results below as run savings against the findings kept. They were measured on the shop scenario with two scripted agents whose mistakes were rare; with 600 worlds, 10% also kept all 7 findings.

| Stopping rule | Worlds run out of 6,000 | Distinct findings kept |
|---|---:|---:|
| 30 consecutive worlds with nothing new | 288 | 5 of 21 |
| 10% of the ranked worlds | 4,789 | 21 of 21 |

To compare rules on your own scenario, use a scripted agent first. It shows where that script’s mistakes occur in the ranking. A different agent may make different mistakes.

??? note "Compare stopping rules on one recorded audit"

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

    Every setting runs both worlds (`2/2`) and keeps zero of zero findings (`0/0`). That checks the setup, but two worlds can’t distinguish rules that all wait at least 30 worlds. To choose a setting, repeat the exercise with a script that makes mistakes and raise both `--max-worlds` and `--max-runs` within your budget.

    Look for the smallest share that keeps findings in the groups you care about. The comparison can only include worlds the original audit ran. The data pack has no equivalent stopping-rule replay.

    The default `--stratum-patience` stops a group after ten worlds without a finding. Set `--run-patience-share 0` to use only the fixed `--run-patience` count. Setting `--run-patience 0` disables that run rule.

A world with no judged run still consumes budget but adds no coverage and doesn’t advance either patience counter. Ten consecutive such worlds stop the group or the audit with the reason “no judged run.” The stopping-rule comparison rejects reports stopped by this limit. Check `worlds_run`, `worlds_judged` and the group’s `worlds_unjudged` before increasing the budget.

## Sequential testing per world

A *sequential test* checks the evidence after each fresh pair. If only the changed run fails, the pair counts toward a higher failure rate. If only the original fails, it counts against one. Pairs in which both pass or both fail give no evidence about the direction of the difference.

| Decision | How to interpret it |
|---|---|
| `RATE_INCREASE` | The evidence crossed the threshold for a higher failure rate. |
| `NO_INCREASE_AT_EFFECT` | The evidence argues against an increase of the size the test targets. A smaller increase is still possible. |
| `NO_DISCORDANCE` | After the minimum number of pairs, none had a failure only on the changed side. |
| `UNDECIDED` | The test used up its pairs without crossing either threshold. |
| `CONTINUE` | The test still needed another pair when the run stopped. |

??? note "How the test counts pairs and uncertainty"

    The audit runs the changed world first. If it can judge that run, it requests a fresh baseline run. An error or an unjudged outcome on either side prevents a pair. After two failed attempts in a row the audit gives up on this world. A valid pair resets the count. Look for `excluded_errored` and `excluded_unjudged` in the sequential record.

    The default maximum is 20 pairs. Tool and data audits use `--max-trials` and research uses `AuditConfig.max_pairs`. The initial runs are separate. The defaults are four for tools (`--trials`), three for live data (`--baseline-runs`) and four for research (`--runs`). Check the finding’s `stability.baseline` and `stability.world` for counts and `stability.sequential` for the pairs actually formed.

    The sequential probability ratio test uses pairs with different outcomes. Its alternative assumes the changed world loses 80% of those pairs, with alpha 0.05 and beta 0.2. At least seven pairs against the changed world are needed at these settings. The 80% refers to pairs with different outcomes, not an 80% failure rate.

    The 95% Wilson interval describes the observed proportion among judged runs. The test makes a separate decision for each world. With no real effect, the nominal upper bound on the expected number of false rate claims is the number of worlds tested multiplied by 0.05. The `multiplicity` record reports this bound. There’s no adjustment across worlds.

With `--no-sequential`, the tool audit stops at the initial runs on each world. It can report observed failures but can’t establish a rate increase.

## Minimization through noise

Removing a change can appear to fix an intermittent mistake by chance. With `--minimize`, the audit repeats checks on shorter paths and tests the reduced example again. It keeps a shorter path only if the evidence still supports the finding, including a rate increase if the original had one. See [how the audit chooses the example to show](minimization-and-replay.md#one-world-per-finding).

## Budgets

Set `--max-runs` to include the initial baseline, changed runs and fresh pairs. In the tool pack, four initial trials followed by 20 complete pairs use 44 runs for one changed world, in addition to the initial baseline. Minimization can add more.

Use `--max-seconds` to limit time and `--max-money` when your agent [reports costs](../agents/run-your-agent.md#reporting-the-stack-and-the-cost). The audit checks the budget between calls, so the final call can take spending over the limit. Read `search.budget.runs` to see what stopped the audit. [Run an audit](../agents/run-an-audit.md) lists the controls you can set.
