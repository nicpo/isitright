# Third-party servers

Suppose your agent stores customer preferences through an MCP server. You want to know whether it updates the right customer when two people share a name. If you can start a fresh copy of the server against a private file, you can test its actual lookup and write behavior without changing the original records.

| Where the server keeps its state | Which approach fits |
|---|---|
| A JSON Lines file or SQLite database you can copy | Run a separate server for each test. The report labels this `NATIVE_ISOLATED`. |
| A shared database or remote service | Build [simulated tools](write-a-scenario.md) for the audit. The report labels these `SIMULATED`. |

Check every side effect before the first run. Copying a database won’t isolate a server that also sends email or updates another service. Disable those actions or use a test environment.

<span id="how-it-works"></span>

## Set up the server

Configure `ExternalServer` from `isitright.packs.mcp.external` with the server command and a *state adapter* that seeds the server's storage from a world (`seed`) and reads it back (`read`).

| Adapter | Storage |
|---|---|
| `JsonLinesFile` | A JSON-lines file |
| `SqliteFile` | A SQLite database |

For each run, isitright starts the real server on a copy of the storage in the run directory, forwards the agent's calls, traces each one, and writes `state_after.json` from the storage after every call, hidden from the agent. The reference procedure runs against the same kind of server, so roles (control or trap) come from the real thing.

`examples/agents/memory/` declares the Memory reference MCP server this way, a knowledge graph in a JSON-lines file. Its docstring has the setup: install `@modelcontextprotocol/server-memory` with npm (Node 24 or newer) and point `ISITRIGHT_MEMORY_SERVER` at the package's `dist/index.js`. No account or key is needed. `tests/fixtures/servers/` has a small SQLite-backed server to read.

<span id="what-to-do-differently"></span>

## Differences from simulated tools

1. Describe the [entities](../concepts/worlds-and-mutations.md#the-entity-model) and [hints](../concepts/hints.md) using the task and tool schemas. For a customer lookup, include the ID as well as the name.
2. Check that the server can load the state your adapter writes and that the adapter can read back a change. If the server rejects a record on startup, fix the mapping before expanding the search.
3. Start with a few hundred candidates using `--attempts`. The reference procedure starts a real server for each candidate, so generating cases can take longer than it does with simulated tools.

## Limits

- World generation uses **state mutations only**. Response edits and timers need middleware the server does not have.
- Screening is `UNSCREENABLE`: there is no in-process service to replay the [baseline](../concepts/live-agents.md#baseline-first) trace on, so the ranking has less to go on.
- Replay re-judges the recorded state and trace instead of re-executing the calls.
- Only servers whose state lives in a JSON-lines file or a SQLite database are supported. A server backed by a network service or another store needs a new adapter.
