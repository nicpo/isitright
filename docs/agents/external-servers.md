# Third-party servers

Suppose your agent stores customer preferences through an MCP server. You want to know whether it updates the right customer when two people share a name. If you can start a fresh copy of the server against a private file, you can test its actual lookup and write behavior without changing the original records.

| Where the server keeps its state | Which approach fits |
|---|---|
| A JSON Lines file or SQLite database you can copy | Run a separate server for each test. The report labels this `NATIVE_ISOLATED`. |
| A shared database or remote service | Build [simulated tools](write-a-scenario.md) for the audit. The report labels these `SIMULATED`. |

Check every side effect before the first run. Copying a database won’t isolate a server that also sends email or updates another service. Disable those actions or use a test environment.

<span id="how-it-works"></span>

## Set up the server

To test a real server, isitright needs to know two things: how to start it, and how to load records into its storage and read them back. You supply the first as a command. For the second, choose a *state adapter*, the code that converts between your scenario’s records and the server’s file.

| Where the server keeps its records | Adapter |
|---|---|
| A JSON Lines file | `JsonLinesFile` |
| A SQLite database | `SqliteFile` |

Put both in an `ExternalServer`. This one comes from the example in `examples/agents/memory/scenario.py`, which tests the Memory reference server. That server keeps a knowledge graph in a JSON Lines file and finds the file through the `MEMORY_FILE_PATH` environment variable.

```python
from isitright.packs.mcp.external import ExternalServer, JsonLinesFile

SERVER = ExternalServer(
    command=shutil.which("node") or "node",
    args=[server_path()],
    adapter=JsonLinesFile(
        "memory.jsonl",
        "MEMORY_FILE_PATH",
        {"entities": "entity", "relations": "relation"},
        keyed=("entities",),
    ),
)
```

In that file, `server_path()` returns the location of the server you installed. Pass the finished object to your [scenario](write-a-scenario.md) as `external=SERVER`. For each run, isitright then does the following:

1. It writes the changed records to a new file in the run directory.
2. It starts the real server on that file.
3. It passes the agent’s calls to the server and records each one.
4. After every call, it reads the file and saves the records to `state_after.json`. The agent never sees this file.

The [reference procedure](write-a-scenario.md#step-6-the-oracle), which works out what the agent should have done, uses the same kind of server. The expected outcome therefore reflects how your server really behaves.

To try the Memory example, install `@modelcontextprotocol/server-memory` with npm (Node 24 or newer) and set `ISITRIGHT_MEMORY_SERVER` to the path of the package’s `dist/index.js`. You don’t need an account or a key. The docstring at the top of `scenario.py` has the commands. For a small server that uses SQLite, look in `tests/fixtures/servers/`.

<span id="what-to-do-differently"></span>

## Differences from simulated tools

1. Describe the [entities](../concepts/worlds-and-mutations.md#the-entity-model) and [hints](../concepts/hints.md) using the task and tool schemas. For a customer lookup, include the ID as well as the name.
2. Check that the server can load the state your adapter writes and that the adapter can read back a change. If the server rejects a record on startup, fix the mapping before expanding the search.
3. Start with a few hundred candidates using `--attempts`. The reference procedure starts a real server for each candidate, so generating cases can take longer than it does with simulated tools.

## Limits

- **The audit changes only the starting records.** It can’t edit a tool’s reply or change a record partway through a run, because it doesn’t control what happens inside the server.
- **The audit has less help choosing what to try first.** With simulated tools, isitright replays the agent’s original calls on each changed version to see which look most likely to cause a failure. It can’t do that here, so the report marks every version `UNSCREENABLE`. You may need more runs to reach a failure.
- **Replay doesn’t call the server again.** It checks the recorded calls and records against your rules a second time.
- **Other kinds of storage need a new adapter.** isitright supports JSON Lines files and SQLite databases.
