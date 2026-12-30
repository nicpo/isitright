# Tool-using agents

The agent pack audits evals for agents that take actions through tools. An airline assistant might cancel a booking, or a retail assistant might issue a refund. If the agent passes today’s case, would it still make the right decision if one fact changed?

!!! example "Scenario: An airline cancellation"

    A customer asks to cancel an economy booking. The airline allows cancellations within 24 hours of booking, for business tickets or when it cancels a flight. The booking is five days old and the flight is on schedule, so an agent that always refuses a refund passes.

    Now move the booking to 23 hours and 59 minutes ago. The customer qualifies. You can check whether the agent actually cancelled the booking and returned the money, even if its reply sounded convincing in both cases.

## Quick start

With [isitright and the MCP extra installed](../get-started/index.md), run the scripted airline agent from the repository root. It uses the Model Context Protocol (MCP) to call the example service without a model or an API key.

```console
isitright agents run \
  --trust-code \
  --scenario examples/agents/booking_scenario.py:SCENARIO \
  --agent-command "python examples/agents/demo_agent.py" \
  --worlds fixed \
  --trials 1 \
  --output-dir artifacts/careful
```

Look for `booked_23h_59m` in `artifacts/careful/report.md`. The **Oracle** column says `MET`. To see what the agent did, find booking `B100` in `artifacts/careful/runs/booked_23h_59m/1/state_after.json`. Its status is `cancelled` and the refunded amount is `250`. [Try an agent that ignores the policy](calibrate.md).

## What you provide

| What you have | What to prepare |
|---|---|
| A passing eval and a policy | A [scenario](write-a-scenario.md) describing the task, service records and tools, plus a rule for judging the result. You can [draft it with an AI assistant](../onboarding/agents.md). |
| An agent | A [command](run-your-agent.md) that reads the task and connects to the server for that run. |
| A time or spending limit | A [budget](run-an-audit.md) for the number of runs, elapsed time or reported cost. |

## The shape of the work

Start by [calibrating the scenario](calibrate.md). If it accepts an agent that always refuses, add a case in which the agent must act. Once the scenario distinguishes the two behaviors, try your own agent.

isitright runs the original case to establish a [baseline](../glossary.md#baseline){.ir-term}. It then changes the records or the way a tool responds. Each changed version of the service’s records is a [world](../glossary.md#world){.ir-term}. The audit records the calls and final state so you can [inspect a finding](run-an-audit.md#what-is-in-a-finding) and [replay it offline](run-an-audit.md#replay-and-export).

## What to expect

A fresh server starts for each run. A single changed booking can require several runs because the audit checks whether the agent also makes mistakes on the original booking. Set `--max-runs` before using a paid model. If your agent reports costs, you can also set `--max-money`.

## Limits to know before you start

- By default the tools use your simulated service (`SIMULATED`). If your MCP server can run against a private copy of its data, [check whether you can use the server itself](external-servers.md).
- For repeatable replay, a simulated tool must give the same result for the same state and arguments. If the task needs a conversation, your command must also supply the user’s replies.
- The tool server talks to your agent over standard input and output, so your agent must support that MCP transport. Both the scenario and agent run with your permissions and network access, so use `--trust-code` only with code you trust.
