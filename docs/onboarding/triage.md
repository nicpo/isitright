# Reviewing findings

A finding tells you where two results disagree. To decide what to fix, first work out what should have happened on the changed data. The report leaves `attribution_status` at `UNDETERMINED` so you can make that decision.

!!! example "Scenario: Which order should the shop cancel?"

    In the [shop walkthrough](../get-started/agents.md#step-3-check-an-ambiguous-order), two orders share the latest timestamp. The agent cancels `o4`. The reference leaves both orders alone. The customer asked for the most recent order, so where did the rule against choosing one come from?

    The author wrote that rule in `ASSUMPTIONS` in `examples/agents/shop/oracle.py`. If your policy agrees, the agent made a mistake. If your policy says to break ties by order ID, the reference is wrong for your policy. Correct it before grading the agent. If the policy is silent, settle the tie rule before grading the agent.

## Checklist, in order

1. **Could this situation happen?** Inspect the rows in `counterexample.sql` or compare the agent’s starting state with `world_diff`. Check which [rules covered the change](../concepts/validity-and-fidelity.md#what-covers-a-change). If a missing rule allowed an impossible case, add it and rerun.
2. **What answer does the task require?** Calculate the answer or list the actions you expect before reading the reference. Note any assumption you needed.
3. **Where did the results diverge?** Compare both queries or follow the trace to the first decision that conflicts with your answer. Check whether the agent could see the decisive fact through its tools.
4. **Would the real system behave this way?** [Confirm an emulated SQL result](../sql/confirm.md) or compare simulated tool responses with the service contract. For research, check whether [another source supports the answer](../research/interpret.md).
5. **How often did it happen?** For a live agent, compare failures on the original and changed data. A single failure can justify investigating the trace. A claim that the change raised the failure rate needs [paired evidence](../concepts/live-agents.md#observed-failure-versus-rate-claim).

## What to do with each outcome

Keep your [attribution](../concepts/evidence.md#attribution_status) alongside the case ID and the evidence for your decision.

| What you found | What to do next |
|---|---|
| The agent missed a clear requirement (`AGENT_DEFECT`) | [Export the case](../guides/replay-and-export.md#export) and test the corrected agent. |
| The reference gave the wrong answer (`REFERENCE_DEFECT`) | Correct the query or procedure and repeat the audit. |
| The task or policy permits several answers (`AMBIGUOUS_TASK`, `POLICY_AMBIGUOUS`) | Clarify the task or accept each defensible answer. |
| A tool hides a required fact (`TOOL_CONTRACT_AMBIGUOUS`) | Check what the service promises to expose. |
| The simulation differs from the service (`SIMULATOR_DEFECT`) | Fix the simulation and rerun the trace on the corrected service. |

## First read with an LLM

For a second opinion, give an AI assistant the task and a sanitized copy of the changed records first. Wait for its answer before sharing either implementation.

```text
Given this task, policy and starting state, what should the result be? Show the calculation or the actions you expect. Identify any impossible records or decisions the policy leaves open.

[Task, policy and changed records]
```

Then paste the next prompt in the same conversation.

```text
Compare your answer with the two results below. Find the first expression or tool call that explains the difference. Which assumption does each side make? What fact would change your conclusion?

[Reference and result]
[Candidate query or agent trace and result]
```

Check the cited expression or call yourself before recording a decision.

## Reviewing at scale

Group findings by case, change and [validity tier](../concepts/validity-and-fidelity.md#validity-tiers). Start with changes covered by domain rules, then sample the other groups too. If several cases fail because of the same reference error, fix it once and rerun the affected cases.
