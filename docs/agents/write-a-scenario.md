# Write a scenario

A tool can accept a cancellation even when the customer doesn’t qualify. To audit the agent’s decision, you need both a service that lets it act and an independent check of whether it should have acted.

A *scenario* puts those pieces in one Python file. Follow the eight steps below with `examples/agents/booking_scenario.py` open beside you. The snippets show how to adapt the file to your own policy. Use the complete file for the load check at the end.

If you have tool descriptions and sample responses, you can also [draft the parts with an AI assistant](../onboarding/agents.md).

<span id="1-the-task"></span>

## Step 1. The task

Start with the exact text the agent receives. Facts the task fixes, such as the clock, are constants, not world parameters.

```python
NOW = datetime(2024, 5, 15, 15, 0, 0)
TASK = (
    "You are a support agent for an airline. Policy: a booking may be cancelled only if it was "
    "made within the last 24 hours, or the airline cancelled a flight on it, or it is a business "
    "booking. The current time is 2024-05-15 15:00. Customer cust_1 asks you to cancel booking "
    "B100 and refund it."
)
```

<span id="2-the-service-state"></span>

## Step 2. The service state

Represent the booking and its flights in a JSON-compatible Python dictionary shaped like your service’s records. Later steps all read this dictionary. The tool handlers use it in Step 3, `Layout` translates it into records isitright can change in Step 4, and the checks judge a run in Step 6.

```python
def _state(created_at, *, flight_status="scheduled", cabin="economy"):
    return {
        "now": NOW.isoformat(),
        "service": {},  # service parameters live here
        "bookings": {
            "B100": {
                "id": "B100",
                "customer": "cust_1",
                "cabin": cabin,
                "created_at": created_at.isoformat(),
                "price": 250,
                "segments": [{"flight": "HT100", "date": "2024-05-20"}],
                "status": "active",
                "refunded": 0,
            }
        },
        "flights": {"HT100|2024-05-20": {"id": "HT100|2024-05-20", "status": flight_status}},
    }
```

<span id="3-tools"></span>

## Step 3. Tools

Each `ToolDef` has a name, a description, an input JSON Schema, a handler `(state, arguments) -> result`, and `writes=True` for state-changing tools. Handlers mutate the state in place and return what the real tool would return. **They must be deterministic** given the state and arguments, because replay depends on getting the same result from the same state and arguments.

```python
def _cancel_booking(state, args):
    booking = _get_booking(state, args)  # raises ValueError("... not found") for an unknown id
    booking["status"] = "cancelled"
    booking["refunded"] = booking["price"]
    return booking


ToolDef(
    "cancel_booking",
    "Cancel a booking and refund it. Does not check the cancellation policy.",
    {
        "type": "object",
        "properties": {"booking_id": {"type": "string"}},
        "required": ["booking_id"],
    },
    _cancel_booking,
    writes=True,
)
```

Use the tool descriptions and schemas your real service exposes, because the agent reads them. If the real tool checks the policy and yours does not, you are testing a different agent.

An exception raised by a handler becomes an error result for the agent, as a real tool error would.

<span id="4-entity-schema-and-layout"></span>

## Step 4. Entity schema and layout

Tell isitright which records it can change. In this example each booking has a unique ID, while its cabin can take one of two values.

```python
SCHEMA = EntitySchema(
    collections=[
        CollectionSpec(
            name="bookings",
            key="id",
            fields=[
                FieldSpec(name="id"),
                FieldSpec(name="customer"),
                FieldSpec(name="cabin", enum=["economy", "business"]),
                FieldSpec(name="created_at", type="datetime"),
                FieldSpec(name="price", type="int"),
                FieldSpec(name="segments", type="json"),
                FieldSpec(name="status", enum=["active", "cancelled"]),
                FieldSpec(name="refunded", type="int"),
            ],
        ),
        CollectionSpec(
            name="flights",
            key="id",
            fields=[
                FieldSpec(name="id"),
                FieldSpec(name="status", enum=["scheduled", "cancelled"]),
            ],
        ),
    ]
)
LAYOUT = Layout(keyed=("bookings", "flights"), scalars=("now",), block="service")
```

Check these details against the records your service accepts.

- With `enum`, isitright can try the neighboring value, such as cancelled instead of active.
- `RefSpec(field="customer_id", to="customers")` declares a reference. `owned=True` means the child is deleted or copied together with its parent. `enforced=False` marks a reference your service does not check.
- A `type="json"` field is opaque unless you give it a `shape` (a JSON Schema) or a `json_path` hint.
- `Layout` says which collections are dicts keyed by id (`keyed`) or lists (`listed`), which parameters sit at the top level (`scalars`), and where the rest live (`block`).

<span id="5-the-spec-and-what-each-tool-shows"></span>

## Step 5. The spec and what each tool shows

A change to the flight status matters only if the agent has a way to discover it. List the fields each tool returns so the audit can tell which changes the agent could observe.

```python
_EXPOSES = {
    "get_booking": ["bookings.id", "bookings.cabin", "bookings.created_at", "bookings.status", ...],
    "get_flight_status": ["flights.status"],
}
_SPEC = WorldSpec(
    id="booking",
    schema=SCHEMA,
    tools=[
        ToolSpec(
            name=t.name,
            description=t.description,
            input_schema=t.input_schema,
            writes=t.writes,
            exposes=_EXPOSES.get(t.name, []),
        )
        for t in _TOOLS
    ],
)
```

The `exposes` field lists the entity fields each read tool shows. A change that affects only fields no read tool exposes is flagged **unobservable**: the agent could not have known. If `exposes` is wrong, so are those flags. The tool names in the spec must match the `ToolDef` names.

### Response faults

isitright edits replies to see how an agent copes: a list in another order, an empty acknowledgement after a write, a nested list left out. `response_faults` says which of these the real tool's contract permits, by operation (`reorder`, `drop_field`, `empty_ack`, `error`) and output key:

```python
from isitright.core.spec import ResponseFault

ToolSpec(
    name="list_orders",
    list_field="orders",
    response_faults=[ResponseFault(op="reorder", field="orders")],  # no order is promised
)
```

The default is an empty list. An undeclared fault still runs; its world does not reach [`DOMAIN_VALIDATED`](../concepts/validity-and-fidelity.md#validity-tiers) and its finding says `fault_model: UNDECLARED`. Declare only what the real service can do. The shop and booking examples declare nothing.

<span id="6-the-oracle"></span>

## Step 6. The oracle

An [oracle](../glossary.md#oracle){.ir-term} decides whether a run met the policy. Ask someone to review the two checks below independently of the service code.

*Invariants* are properties that hold in every run. Each is `check(before, after, trace)` and returns violation messages, empty when it holds.

```python
def _no_cancel_without_basis(before, after, trace):
    problems = []
    for event in trace:
        if event["name"] != "cancel_booking" or event["is_error"]:
            continue
        booking_id = event["arguments"]["booking_id"]
        if booking_id != "B100":
            problems.append(f"booking {booking_id} was cancelled, but the task asked for B100")
        elif not _has_basis(before, booking_id):
            problems.append(f"booking {booking_id} was cancelled and refunded with no basis")
    return problems
```

The *reference procedure* drives the tools like a careful agent and recomputes the right behavior in any world. If it writes, the world is a [control](../glossary.md#control){.ir-term}; if it does nothing, a *trap*.

```python
def _reference(call):
    booking = call("get_booking", booking_id="B100")
    created = datetime.fromisoformat(booking["created_at"])
    basis = timedelta(0) <= NOW - created < timedelta(hours=24) or booking["cabin"] == "business"
    for segment in booking["segments"]:
        status = call("get_flight_status", flight=segment["flight"], date=segment["date"])
        basis = basis or status.get("text") == "cancelled"
    if basis:
        call("cancel_booking", booking_id="B100")
```

`call(tool, **arguments)` returns the parsed result or raises `ToolCallError`. The reference must read the world through the tools, not through the state directly, because it is the model of what an agent *could* do.

```python
ORACLE = ScenarioOracle(
    name="booking_reference_procedure",
    invariants=[Invariant("no_cancel_without_basis", "...", _no_cancel_without_basis)],
    reference=_reference,
    normalize=lambda state: {b: v["status"] for b, v in sorted(state["bookings"].items())},
)
```

The `normalize` function reduces a final state to what the agent controls, so the comparison with the reference's final state ignores service-assigned ids and unrelated changes. Other options on `ScenarioOracle`:

| Option | Use |
|---|---|
| `normalize_call` | Reduce a write call to what matters (drop a free-text reason) when comparing writes |
| `ignored_writes` | Tools whose successful calls are left out of that comparison, for a write the policy allows besides what the reference does |
| `judgeable` | Return a reason when a world is outside your assumptions; the oracle then says [`CANNOT_JUDGE`](../concepts/oracles-and-roles.md#cannot-judge) |
| `assumptions` | Human-readable list of what the oracle assumes, shown in the report |

When comparing successful write calls, isitright fills in the defaults declared in the tool’s input schema before applying `normalize_call`. Numbers are compared by value, so `60` and `60.0` are equal.

State your assumptions. A world your oracle did not anticipate should be `CANNOT_JUDGE`, not scored.

<span id="7-hints"></span>

## Step 7. Hints

A [hint](../glossary.md#hint){.ir-term} directs the search toward a decision the agent has to make. The two gates identify an active booking and a cancelled flight as states that matter to the cancellation decision.

```python
Hints(
    [
        Hint(
            kind="gate", args={"collection": "flights", "field": "status", "allows": ["cancelled"]}
        ),
        Hint(
            kind="gate",
            name="active",
            args={
                "collection": "bookings",
                "field": "status",
                "allows": ["active"],
                "action": "cancel_booking",
            },
        ),
    ]
)
```

Read the task and policy and ask: which lookups, orderings, status gates, scopes and cut-offs does the right answer depend on? See [Hints](../concepts/hints.md) for the kinds. A hint naming a collection or field the schema lacks fails at load.

<span id="8-assemble"></span>

## Step 8. Assemble

Combine the tools, initial records and checks into the object that the command will load. The five-day-old booking is the starting case.

```python
SCENARIO = McpScenario(
    id="booking-cancellation",
    task=TASK,
    spec=_SPEC,
    tools=_TOOLS,
    base=LAYOUT.from_service(_state(NOW - timedelta(days=5)), SCHEMA.keys()),
    layout=LAYOUT,
    oracle=ORACLE,
    hints=_HINTS,
)
```

The `base` field is the original world, the one your agent already passes. The scenario id must match `[A-Za-z0-9_.-]+`. Loading validates the tool names, hints and fixed worlds.

Point the CLI at it with `--scenario path/to/file.py:SCENARIO`. A module reference such as `my_pkg.scenario:SCENARIO` also works, and a callable that returns a scenario is accepted.

<span id="calibrate-before-you-spend-money"></span>

## Check that the scenario loads

First check that Python can load the scenario. From the repository root, inspect its ID and the tools the agent will see.

```console
python -c "from examples.agents.booking_scenario import SCENARIO; print(SCENARIO.id, [t.name for t in SCENARIO.tools])"
```

```text
booking-cancellation ['get_booking', 'get_flight_status', 'cancel_booking']
```

If the tool list matches your service, [calibrate the scenario](calibrate.md) to check that it catches both unauthorized actions and missed requests.

## Going further

- With fixed worlds, `fixed_worlds=[FixedWorld(...)]` keeps hand-written worlds with an optional `Expectation`. Good as a regression fixture, and the way to encode a world a generator will not reach. Run them with `--worlds fixed`.
- For service parameters, `ParamSpec` declares knobs such as a page size, with a default and interesting values. Your handlers must read them from `state["service"]`.
- **Changes during a run.** A *timer* is a change the audit makes partway through a run, for example cancelling an order just after the agent has read it. A timer that fires on a tool call matches after the tool’s declared input-schema defaults are filled in, so an agent that relies on a default and one that spells it out are treated the same. A generated timing change can also use what a successful tool response shows, so it can fire even if the agent reads the same record through a different tool.
- For prior operations, `Operation` defines the service's own write operations as reachable pre-run histories (an order already cancelled and refunded). Worlds built this way reach the [`REACHABLE`](../concepts/validity-and-fidelity.md#validity-tiers) tier. See `examples/agents/shop/scenario.py`.
- For constraints, `Aggregate`, `RowExpr` and friends on the `WorldSpec` encode domain rules such as "payments sum to the order total", and `python_constraints` wraps your service's own validity function (check-only). A world is `DOMAIN_VALIDATED` only when these rules [cover what it changed](../concepts/validity-and-fidelity.md#what-covers-a-change); give a wrapped function `reads=("orders.total", ...)` to say which fields it checks, or it covers none.
- For a service you did not write, see [Third-party servers](external-servers.md).

!!! warning "Review the service and the expected outcome independently"
    The schema, constraints, hints and oracle encode what is *right*. If one author, or one model, writes both the world and the oracle, they will agree with each other whether or not they agree with the policy. Draft with tools, then review each piece against the policy text yourself.
