# Run your agent

Your booking agent already knows how to look up a reservation. During an audit, it needs to look up the copy for the current run. If it keeps calling your usual service, it will see the same booking every time and could change real records.

Give isitright a command that starts your agent and reads the task and tool configuration from files. First [calibrate the scenario](calibrate.md). Then replace `my_scenario.py` and `my_agent.py` below with your own files and adapt the argument names to your program. This first check limits the audit to two runs.

```console
isitright agents run \
  --trust-code \
  --scenario my_scenario.py:SCENARIO \
  --agent-command "python my_agent.py --config {mcp_config} --task {task_file}" \
  --attempts 100 \
  --trials 1 \
  --max-runs 2 \
  --output-dir artifacts/connection
```

Look in `artifacts/connection/runs/baseline/1/trace.jsonl` for the first tool call. If the trace is missing, read `agent.log` in the same directory. If your agent needs a model key, [pass the variable by name](#environment).

## The contract

For every run, isitright creates a run directory (`runs/<world>/<trial>/`) and starts the command in the directory isitright was launched from, with a scrubbed environment (see [Environment](#environment)): pass what it needs, such as its model API key, with `--pass-env`. The run directory is named by `ISITRIGHT_RUN_DIR` and `{run_dir}`. Your command must:

1. **Read the task** from the file named by `ISITRIGHT_TASK_FILE` (or `{task_file}`).
2. **Connect to the world's MCP server** using the config named by `ISITRIGHT_MCP_CONFIG` (or `{mcp_config}`), a standard `mcpServers` document with one stdio server named `isitright`.
3. **Do the task**, then exit. Exit code `0` is a completed run. Any other code is `SUBJECT_ERROR`.
4. Optionally write `transcript.json` into `ISITRIGHT_RUN_DIR` with the stack and the cost.

The placeholders `{mcp_config}`, `{task_file}` and `{run_dir}` are substituted into the command's arguments. The same values are exported as `ISITRIGHT_MCP_CONFIG`, `ISITRIGHT_TASK_FILE`, `ISITRIGHT_RUN_DIR` and `ISITRIGHT_WORLD` (the world's id).

The runner supplies a file like this one. Your client reads the command and arguments from it for each run.

```json title="mcp.json"
{
  "mcpServers": {
    "isitright": {
      "command": "/path/to/python",
      "args": [
        "-m",
        "isitright.packs.mcp.serve",
        "--scenario",
        "my_scenario.py:SCENARIO",
        "--fixed",
        "original",
        "--run-dir",
        "runs/original/1",
        "--trust-code"
      ]
    }
  }
}
```

The arguments differ per world (this one is a fixed world); do not parse them. Treat the file as the connection details for one stdio server.

Hand this configuration to your agent framework as-is. Most MCP-capable agent SDKs accept an `mcpServers` document or the equivalent command and arguments for a stdio server. The scripted agent `examples/agents/demo_agent.py` is the smallest complete client, and `examples/agents/tau2_openai/run_agent.py` is a real adapter for the OpenAI Agents SDK with a user simulator.

If your agent is not MCP-native, write a small wrapper that exposes the server's tools to it. A prompt for generating that wrapper is in [Agent setup](../onboarding/agents.md#wrap-your-agent).

## What a run records

| File | Written by | Contents |
|---|---|---|
| `mcp.json`, `task.txt`, `world.json` | runner | The config, the task text, and the world (state, response edits, timers) |
| `trace.jsonl` | server | Every tool call: arguments, result, error flag |
| `state_before.json`, `state_after.json` | server | The service state at the start and the end, hidden from the agent |
| `agent.log` | runner | The agent's stdout and stderr |
| `transcript.json` | your agent (optional) | `provider`, `model`, `sdk_versions`, `settings`, `stop_reason`, `usage` |

`agent.log` is the first place to look when a run shows `E`, "did not complete".

## Reporting the stack and the cost

To track model costs, have your program write a file like this in the run directory. The two calls in this example cost $0.0044 together.

```json title="transcript.json"
{
  "provider": "openai",
  "model": "gpt-5-mini",
  "sdk_versions": {
    "openai-agents": "0.4.0"
  },
  "settings": {
    "temperature": 0
  },
  "stop_reason": "end_turn",
  "usage": [
    {
      "input_tokens": 1200,
      "output_tokens": 180,
      "cost": 0.0021
    },
    {
      "input_tokens": 1500,
      "output_tokens": 90,
      "cost": 0.0023
    }
  ]
}
```

Include a `cost` in every entry of the `usage` array when you use `--max-money`. Without it the runner can’t track spending and may stop after the first run with exit code `2`. If your agent can’t report cost, use `--max-runs` or `--max-seconds`.

If a simulated user is itself a model, add `user_usage` with the same entries. The runner records the user's calls and tokens apart from the agent's, and `money` (what `--max-money` counts) is the agent's cost plus the user's.

## Timeouts and failure

Set `--timeout` to limit one run in seconds. The default is 300. When time runs out, isitright stops the agent and server, records `TIMEOUT` and prints `E`. The run counts toward the budget but supplies no pass or failure for the [paired comparison](../concepts/live-agents.md#baseline-first).

For example, with a one-second timeout on the booking script, both the baseline and the first fixed world timed out in our test. The command returned `1` and reported `INCONCLUSIVE`. If you see that pattern, allow enough time for server startup before investigating the agent’s decisions.

## Environment

If the agent works in your terminal but fails during the audit, check which variables it needs. The runner leaves out model keys, proxies and certificate settings by default. Pass each one by name, for example `--pass-env OPENAI_API_KEY`. A missing variable or an attempt to replace a reserved run variable stops the audit with exit code `2`.

??? note "Which variables does the command receive?"

    The runner supplies `ISITRIGHT_MCP_CONFIG`, `ISITRIGHT_TASK_FILE`, `ISITRIGHT_RUN_DIR` and `ISITRIGHT_WORLD`. It also passes `PYTHONPATH` so the server can import the same installation.

    When set, the command inherits `PATH`, `HOME`, `USER`, `LOGNAME`, `SHELL`, `LANG`, `LANGUAGE`, `LC_ALL`, `LC_CTYPE`, `TERM`, `TZ` and `TMPDIR`.

    On Windows it also inherits `SYSTEMROOT`, `SYSTEMDRIVE`, `WINDIR`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, `USERNAME`, `HOMEDRIVE`, `HOMEPATH`, `APPDATA`, `LOCALAPPDATA`, `PROGRAMDATA`, `PROGRAMFILES`, `PROGRAMFILES(X86)`, `PROGRAMW6432`, `COMMONPROGRAMFILES`, `NUMBER_OF_PROCESSORS`, `PROCESSOR_ARCHITECTURE` and `OS`. Windows matches names without regard to case and passes each once in uppercase. The same environment rules apply to `research check --agent-command`.

Keep these details in mind when choosing where to run the command.

- Agents start with one thread each for OpenBLAS, OpenMP and MKL (`OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS`, `MKL_NUM_THREADS`) unless your environment sets them. Several agent processes with a server that imports numpy could not start on a small machine otherwise.
- Only the environment is scrubbed. The agent command runs with **your permissions, files and network**. isitright does not sandbox it. Do not point a live agent at tools that can reach real systems; the [scenario](write-a-scenario.md)'s server is the only thing it should be able to change.
- Credential environment variables are inherited only when explicitly passed with `--pass-env`. Agents can still access credentials available through files, credential stores or other services accessible to your account (an SDK that reads its configuration under your home folder, for example). isitright never writes credentials to reports, but `agent.log` holds what the agent prints.

## Conversations with a user

For tasks where a user model drives the conversation, your command runs the conversation. The tau2 example does this and reports `user_usage`. If the user stops right after the agent asks a question, the agent command exits with code 3 and the run counts as incomplete. Use `--accept-unanswered-stop` to count that run as completed. The example also passes the turn limit (`max_turns`) to the SDK. The default is 30, and you can change it with `ISITRIGHT_AGENT_MAX_TURNS`.
