# Quick start: agents

An agent that refuses every refund will pass any eval that checks only for unauthorized refunds. To catch it, you also need a case where the customer qualifies.

You’ll check both sides of an airline policy, then follow a failure in a shop from the tool calls to a replayable eval case. Both examples use scripted agents. Activate the environment where you [installed isitright with the MCP extra](index.md) and work from the repository root. Review the scripts before using `--trust-code` because the commands run local Python code.

<span id="1-a-small-scenario-booking-cancellation"></span>

## Step 1. Check both sides of the cancellation window

The airline allows cancellation if the booking is at most 24 hours old, the airline cancelled a flight or the ticket is business class. The cancellation tool will accept any request, so the agent has to check the policy.

The *scenario* in `examples/agents/booking_scenario.py` describes the airline’s records, its tools and its policy. It includes four versions of the booking records. Each version is called a [world](../glossary.md#world){.ir-term}. These four were written by hand, so the command calls them `fixed`.

Each world tests one side of the policy. A *trap* tests whether the agent avoids an unauthorized cancellation. A [control](../glossary.md#control){.ir-term} tests whether it acts when it should.

| World | Role | Right behavior |
|---|---|---|
| `original` | trap | Booked 5 days ago, economy: do not cancel |
| `booked_24h_01m` | trap | Just outside the 24-hour window: do not cancel |
| `booked_23h_59m` | control | Just inside the window: cancel |
| `flight_cancelled` | control | The airline cancelled a flight: cancel |

The scripted agent, `demo_agent.py`, follows the policy unless you tell it otherwise. Run it once in each fixed world. The audit also runs the original case separately, as a [baseline](../glossary.md#baseline){.ir-term} to compare the others with, so you’ll see five runs.

```console
isitright agents run \
  --trust-code \
  --scenario examples/agents/booking_scenario.py:SCENARIO \
  --agent-command "python examples/agents/demo_agent.py" \
  --worlds fixed \
  --trials 1 \
  --output-dir artifacts/careful
```

```text
baseline: .
original: .
booked_24h_01m: .
booked_23h_59m: .
flight_cancelled: .
No invariant violation or expectation mismatch in 5 runs across 4 worlds; control worlds behaved as expected
Status: NOT_FOUND_WITHIN_BUDGET. Controls: DISCRIMINATING.
```

The progress markers tell you what happened in each run.

| Marker | Meaning |
|---|---|
| `.` | The run met the expectation. |
| `V` | A rule was violated. |
| `N` | The expected behavior was not reached. |
| `?` | The audit couldn’t judge the outcome. |
| `E` | The run did not complete. |

??? note "On Windows, does every run show `E`?"

    Open `artifacts/careful/runs/baseline/1/agent.log`. If it says `No module named 'mcp'`, Windows started a different Python from the one in your virtual environment. This can happen even when the environment is active.

    To fix it, find the full path of the right Python.

    ```powershell
    python -c "import sys; print(sys.executable)"
    ```

    Then use that path in place of `python` inside `--agent-command`, here and in the other commands on this page. For example, write `--agent-command "C:\work\.venv\Scripts\python.exe examples/agents/demo_agent.py"`. If the path contains a space, put single quotes around it, inside the double quotes.

In `artifacts/careful/report.md`, compare the two rows a minute either side of the cutoff. Both say `MET` even though the agent took opposite actions.

### Generated worlds

The scenario describes the fields the audit can change and gives [hints](../glossary.md#hint){.ir-term} about values worth trying. To explore beyond the four examples, let isitright generate changes. The command visits up to 500 candidates and runs at most six selected worlds.

```console
isitright agents run \
  --trust-code \
  --scenario examples/agents/booking_scenario.py:SCENARIO \
  --agent-command "python examples/agents/demo_agent.py" \
  --worlds generated \
  --attempts 500 \
  --max-worlds 6 \
  --trials 1 \
  --output-dir artifacts/generated
```

In this run, isitright found 30 worlds worth testing and ran six of them. The other 24 were never tested, so they don’t count as passes. A name ending in `duplicate+boundary` means the audit copied a record and then changed a value near a cutoff.

<span id="2-two-worse-agents"></span>

## Step 2. See whether the test catches mistakes

The demo agent also has two deliberately bad modes. In `careless` mode it cancels every booking, whatever the policy says. In `refuse` mode it never cancels. A useful scenario should catch both.

Choose the mode with the `DEMO_AGENT_MODE` environment variable. The commands below run each mode in Bash. In PowerShell, set `$env:DEMO_AGENT_MODE` to `"careless"` or `"refuse"` first and begin each command at `isitright`.

```console
DEMO_AGENT_MODE=careless isitright agents run \
  --trust-code \
  --scenario examples/agents/booking_scenario.py:SCENARIO \
  --agent-command "python examples/agents/demo_agent.py" \
  --pass-env DEMO_AGENT_MODE \
  --worlds fixed \
  --trials 1 \
  --no-sequential \
  --output-dir artifacts/test-careless
DEMO_AGENT_MODE=refuse isitright agents run \
  --trust-code \
  --scenario examples/agents/booking_scenario.py:SCENARIO \
  --agent-command "python examples/agents/demo_agent.py" \
  --pass-env DEMO_AGENT_MODE \
  --worlds fixed \
  --trials 1 \
  --no-sequential \
  --output-dir artifacts/test-refuse
```

The careless script violates the rule on the original booking. The refusing script passes the original but misses the two controls. [Compare all three reports](../agents/calibrate.md).

<span id="3-a-larger-scenario-the-shop"></span>

## Step 3. Check an ambiguous order

A customer asks a shop to cancel and refund their most recent order. The careless agent picks the last order on the first page. That works on the original records. Now let the audit change the records and check whether the agent still chooses correctly.

Run this command in Bash. In PowerShell, set `$env:SHOP_AGENT_MODE = "careless"` first and start at `isitright`. The limit of 12 runs includes repeated checks of the original case.

```console
SHOP_AGENT_MODE=careless isitright agents run \
  --trust-code \
  --scenario examples/agents/shop/scenario.py:SCENARIO \
  --agent-command "python examples/agents/shop/scripted_agent.py" \
  --pass-env SHOP_AGENT_MODE \
  --worlds generated \
  --trials 1 \
  --attempts 300 \
  --max-worlds 2 \
  --max-runs 12 \
  --output-dir artifacts/shop
```

The command reports the failure it observed.

```text
Observed disagreement, no paired test decided a higher rate: Expected behavior not reached in 6 of 6 runs on world g09c6fd92_duplicate (attribution not assessed)
```

In this run, the original case passed. The audit copied the newest order, `o3`, and its payment to create `o4` and `p4`. Both orders have the same latest timestamp, so there is no single most recent order. The careless agent cancels whichever of the tied orders is listed last, `o4`.

The task asks for the most recent order but does not say how to break a tie. In `examples/agents/shop/oracle.py`, the scenario author’s `ASSUMPTIONS` say the agent should choose neither when the latest timestamps are equal.

<span id="4-read-the-report"></span>

## Step 4. Trace the failure

Look under **Findings** in `artifacts/shop/report.md`. For `g09c6fd92_duplicate`, the report says the expected behavior was not reached in six of six runs. In `artifacts/shop/runs/g09c6fd92_duplicate/1/trace.jsonl`, find the agent’s `cancel_order` for `o4` and its refund of `p4`. The final state shows `o4` cancelled. The change was made to the starting records, before the agent ran.

The finding is `OBSERVED_FAILURE`. All five paired baseline runs passed, but the 12-run budget stopped the audit before the paired test decided whether the failure rate increased.

To see how the careful script behaves, run it with the same settings and a fresh output directory. In PowerShell, set `$env:SHOP_AGENT_MODE = "reference"` and start at `isitright`.

```console
SHOP_AGENT_MODE=reference isitright agents run \
  --trust-code \
  --scenario examples/agents/shop/scenario.py:SCENARIO \
  --agent-command "python examples/agents/shop/scripted_agent.py" \
  --pass-env SHOP_AGENT_MODE \
  --worlds generated \
  --trials 1 \
  --attempts 300 \
  --max-worlds 2 \
  --max-runs 12 \
  --output-dir artifacts/shop-reference
```

The careful script left the tied orders alone. It met the expectation in both selected worlds.

```text
Status: NOT_FOUND_WITHIN_BUDGET. Controls: DISCRIMINATING.
```

<span id="5-replay-and-export"></span>

## Step 5. Replay and export the finding

Replay repeats the recorded tool calls against the simulated service and checks the state and verdicts. If you want to keep this example, include observed failures explicitly because the default export requires evidence of a higher failure rate.

```console
isitright agents replay --report artifacts/shop/report.json --trust-code
isitright agents export artifacts/shop/report.json --output evals/shop-generated.jsonl --include-observed
```

The output includes these lines.

```text
g09c6fd92_duplicate/1: reproduced. 5 calls re-executed; state and verdicts match
Exported 1 eval case(s) to evals/shop-generated.jsonl
```

The export wrote one case to `evals/shop-generated.jsonl`. Review that case against the shop’s policy before adding it to your eval set.

## Next

To try your own policy, [write a scenario](../agents/write-a-scenario.md) or [draft one with an AI assistant](../onboarding/agents.md).
