# Run your agent

Your booking agent already knows how to look up a reservation. An audit runs it on several versions of the booking records, called [worlds](../glossary.md#world){.ir-term}. In each run, the agent needs to look up the copy that belongs to that world. If it keeps calling your usual service, it will see the same booking every time and could change real records.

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

For every run, isitright creates a new directory, `runs/<world>/<trial>/`, and puts the task and the tool configuration in it. It then starts your command from the directory where you launched the audit. Your command doesn’t inherit your API keys, so [pass the variables it needs](#environment) with `--pass-env`.

Your command does the rest:

1. **Read the task** from the file whose path is in `ISITRIGHT_TASK_FILE`.
2. **Connect to the tools.** The file at `ISITRIGHT_MCP_CONFIG` describes one MCP server, named `isitright`, in the standard `mcpServers` format. Your agent starts it and communicates with it over standard input and output.
3. **Do the task, then exit.** Exit code `0` means the run completed. The report records any other code as `SUBJECT_ERROR`.
4. **Report the cost, if you can.** Write [`transcript.json`](#reporting-the-stack-and-the-cost) to the directory at `ISITRIGHT_RUN_DIR`.

You can also put these paths directly in the command. isitright replaces `{task_file}`, `{mcp_config}` and `{run_dir}` with the real paths, as in the example above. If your program needs to know which world it’s running in, read `ISITRIGHT_WORLD`.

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

isitright changes the arguments for each world, so don’t have your program read meaning into them. Use the file only to start the server.

Most agent SDKs that support MCP accept an `mcpServers` file, or the same command and arguments for a server that uses standard input and output. For the smallest complete example, read the scripted agent `examples/agents/demo_agent.py`. For a real one, `examples/agents/tau2_openai/run_agent.py` connects the OpenAI Agents SDK and simulates the user.

If your agent doesn’t support MCP, write a small wrapper that offers it the server’s tools. [Agent setup](../onboarding/agents.md#wrap-your-agent) has a prompt that drafts one for you.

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

If another model plays the user, record its calls under `user_usage` in the same format. The report keeps the user’s calls and tokens separate from the agent’s, but `--max-money` limits the cost of both together.

## Timeouts and failure

Set `--timeout` to limit one run in seconds. The default is 300. When time runs out, isitright stops the agent and server, records `TIMEOUT` and prints `E`. The run counts toward the budget but supplies no pass or failure for the [paired comparison](../concepts/live-agents.md#baseline-first).

For example, with a one-second timeout on the booking script, both the baseline and the first fixed world timed out in our test. The command returned `1` and reported `INCONCLUSIVE`. If you see that pattern, allow enough time for server startup before investigating the agent’s decisions.

## Environment

If the agent works in your terminal but fails during the audit, check which variables it needs. The runner leaves out model keys, proxies and certificate settings by default. Pass each one by name, for example `--pass-env OPENAI_API_KEY`. A missing variable or an attempt to replace a reserved run variable stops the audit with exit code `2`.

??? note "Which variables does the command receive?"

    The runner supplies `ISITRIGHT_MCP_CONFIG`, `ISITRIGHT_TASK_FILE`, `ISITRIGHT_RUN_DIR` and `ISITRIGHT_WORLD`. It also passes `PYTHONPATH` so the server can import the same installation.

    When set, the command inherits `PATH`, `HOME`, `USER`, `LOGNAME`, `SHELL`, `LANG`, `LANGUAGE`, `LC_ALL`, `LC_CTYPE`, `TERM`, `TZ` and `TMPDIR`.

    On Windows it also inherits `SYSTEMROOT`, `SYSTEMDRIVE`, `WINDIR`, `COMSPEC`, `PATHEXT`, `TEMP`, `TMP`, `USERPROFILE`, `USERNAME`, `HOMEDRIVE`, `HOMEPATH`, `APPDATA`, `LOCALAPPDATA`, `PROGRAMDATA`, `PROGRAMFILES`, `PROGRAMFILES(X86)`, `PROGRAMW6432`, `COMMONPROGRAMFILES`, `NUMBER_OF_PROCESSORS`, `PROCESSOR_ARCHITECTURE` and `OS`. Windows matches names without regard to case and passes each once in uppercase. The same environment rules apply to `research check --agent-command`.

Before you choose where to run the command, check what it can reach.

- **Your files and network.** isitright limits the environment variables your agent receives, but it doesn’t sandbox the agent. The command runs with **your permissions, files and network**. Give the agent only the [scenario](write-a-scenario.md)’s tools, so it can’t change a real system.
- **Your credentials.** The agent can still find credentials stored elsewhere in your account, for example if an SDK reads a configuration file in your home folder. isitright never writes credentials to its reports, but `agent.log` contains whatever the agent prints.
- **Processor threads.** isitright limits OpenBLAS, OpenMP and MKL, the libraries NumPy uses for calculations, to one thread each. Without this limit, several agents running at once can fail to start on a small machine. To choose another number, set `OPENBLAS_NUM_THREADS`, `OMP_NUM_THREADS` or `MKL_NUM_THREADS` before the audit.

## Conversations with a user

For tasks where a user model drives the conversation, your command runs the conversation. The tau2 example does this and reports `user_usage`. If the user stops right after the agent asks a question, the agent command exits with code 3 and the run counts as incomplete. Use `--accept-unanswered-stop` to count that run as completed. The example also passes the turn limit (`max_turns`) to the SDK. The default is 30, and you can change it with `ISITRIGHT_AGENT_MAX_TURNS`.
