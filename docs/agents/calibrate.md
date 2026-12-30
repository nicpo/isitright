# Calibrate a scenario

An airline assistant that refuses every cancellation will pass your test every time if you only give it bookings that are too old to cancel. *Calibration* checks that your scenario can distinguish correct decisions from predictable mistakes.

Use the [booking walkthrough](../get-started/agents.md) to run the careful script first. Then try the two scripts below in the same environment. Each run covers the same four versions of the booking records, called [worlds](../glossary.md#world){.ir-term}. You’ll get three reports to compare before paying for a model call.

## Step 1. Try an unauthorized cancellation

The careless script cancels every booking. The `demo_agent.py` script picks its behavior from the `DEMO_AGENT_MODE` environment variable. Pass that variable to the agent with `--pass-env`. In PowerShell, set `$env:DEMO_AGENT_MODE = "careless"` first and start at `isitright`.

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
```

A `V` means a rule was violated. Look for `V` beside `original` and `booked_24h_01m`. An *invariant* is a rule that should always hold. Here `no_cancel_without_basis` fails because the agent cancelled without an allowed reason. The baseline fails too, so the original case already exposes the problem.

## Step 2. Try refusing every request

Run the same check in `refuse` mode. In PowerShell, change the environment variable to `"refuse"`. Both commands use `--no-sequential` because a single observed mistake is enough to check these scripts. Without it, the audit repeats a failing world while the paired test continues.

```console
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

The two `N` markers mean the agent missed a required action. In one case the booking was recent enough. In the other the airline had cancelled a flight.

## Step 3. Compare the reports

In each output directory, find **Divergence** and **Controls** in `report.md`. For a tool-using agent, a [control](../glossary.md#control){.ir-term} is a case that requires an action. An agent can pass both controls and still cancel bookings it should keep.

| Directory under `artifacts/` | Divergence | Controls |
|---|---|---|
| `careful` | `NOT_FOUND_WITHIN_BUDGET` | `DISCRIMINATING` |
| `test-careless` | `OBSERVED_FAILURE` | `DISCRIMINATING` |
| `test-refuse` | `OBSERVED_FAILURE` | `NOT_DISCRIMINATING` |

## Apply this to your own scenario

If your careful script fails, compare its calls and the expected outcome with the policy. Check the script, the service and the oracle independently. If refusing always passes, add a case that requires the agent to act.

Then [generate worlds](../get-started/agents.md#generated-worlds). If many results say `CANNOT_JUDGE`, look for a case your policy leaves unclear. If a change is unobservable, check which fields the read tools return and whether their [`exposes` declarations](write-a-scenario.md#step-5-the-spec-and-what-each-tool-shows) match. Once the results make sense, [connect your agent](run-your-agent.md).

For a second example, `examples/agents/shop/scripted_agent.py` selects three behaviors through `SHOP_AGENT_MODE`: `reference` follows the oracle author’s careful procedure, while `careless` and `refuse` deliberately take shortcuts. Pass it with `--pass-env SHOP_AGENT_MODE`.
