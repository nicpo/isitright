# Worlds and mutations

The shop’s customer placed three orders. Why does the [agent walkthrough](../get-started/agents.md#step-3-check-an-ambiguous-order) show four orders and a new payment? The audit copied the latest order together with its payment, so the new order could also be refunded.

## World, state, atoms

A [world](../glossary.md#world){.ir-term} is one version of the data and environment available to the agent. The *state* holds the concrete values for that version, including the shop’s records and settings such as the clock and page size. The original values form the *base state*.

An *atom* is a unit the audit can compare or remove, such as one order. The difference between two states tells you which records changed. During [minimization](minimization-and-replay.md), the audit tries to remove records or changes while keeping the example useful.

<span id="a-world-that-is-not-records"></span>

### What about documents?

For a [research agent](../research/index.md), each document is an atom. If the audit changes a sentence in a long article, the report can show just the edited passage. A reader can then compare the new wording with the agent’s citation.

## The entity model

The shop example uses three relationships to decide which records to change together.

| In the shop | How the audit represents it |
|---|---|
| Each order has an ID and a status. | An order is an *entity* in the `orders` collection. Its key identifies it, and its fields have types and allowed values. |
| A payment belongs to an order. | A reference connects the records. A parent and the records that depend on it form a *dependent cluster*, so a copy can include both. |
| A customer gives a name and ZIP code. | A [lookup hint](hints.md) identifies the fields used to find a customer. Two customers can match the same lookup even though their IDs differ. |

The SQL pack reads tables, columns and foreign keys from the database schema. For an agent, [describe the records and their relationships](../agents/write-a-scenario.md#step-4-entity-schema-and-layout) in the scenario.

## Mutations

A [mutation](../glossary.md#mutation){.ir-term} describes one change. To understand what the agent could have known, check when the change happened and whether it affected the records or just a reply.

| Target | What the agent encounters | Example |
|---|---|---|
| `state` | Different records from the start | Orders `o3` and `o4` already share the latest timestamp. |
| `response` | A tool’s reply is edited; the records stay the same | The cancellation succeeds, but the acknowledgement is empty. |
| `timing` | Records that change during the run | An order ships after the agent reads it. |

For a timing change, look for `__world_change__` in `trace.jsonl` to see when it fired. A generated change can depend on which record the agent actually saw. See [changes during a run](../agents/write-a-scenario.md#going-further).

A setting that affects several calls, such as the largest page the service returns, belongs in a service parameter. Have the handlers read that setting so later pages stay consistent. [Validity checks](validity-and-fidelity.md#timers-response-edits-and-the-world-that-runs) also distinguish a permitted reply fault from one your tool contract never declared.

## Families

A *family* groups changes that test the same idea. In `g09c6fd92_duplicate`, the family is `duplicate` because the audit copied an order. The equal timestamps are a consequence. The `tie` family could instead make two existing orders equally recent.

| Family | What it does | SQL example | Agent example |
|---|---|---|---|
| `boundary` | A harvested literal, its neighbors, the adjacent enum value | `>` versus `>=` at a literal | Status one step from `pending` |
| `missing` | Remove a field or set it to null | NULL in a nullable column | Optional field absent versus `null` |
| `duplicate` | Copy an entity with its dependent cluster | Duplicate projected rows | A second identical order |
| `key_collision` | Another entity matches a lookup key fully, partially, or misses by one step | Duplicate join key | Two customers with the task's name and ZIP |
| `dangling` | A reference to a missing entity | Unmatched row allowed by the schema | Payment method deleted |
| `empty` | Remove all children in a relation | Empty group | Customer with no orders |
| `tie` | Equal values on an ordering field | Ties at `ORDER BY ... LIMIT` | Two orders with the same timestamp |
| `cardinality_boundary` | Collection size at a harvested count, and one more | Group size at a `HAVING` threshold | One more order than fits on a page |
| `prior_operation` | Apply one of the service's own write operations before the run | n/a | Order already cancelled and refunded |
| `split` | Replace one child with two that preserve an aggregate | One row into two with the same total | Payment split across two methods |
| `representation` | Same meaning, different encoding | Trailing spaces | Timestamps with UTC offsets |
| `out_of_scope_extreme` | An entity outside the task's scope becomes extreme; the answer should not change | Unrelated row with the global maximum | Another customer's order is the shop's newest |
| `reference_swap` | An entity in scope is attached to a different existing parent (an ownership change) | A child row moved to another parent | An order changes owner |
| `temporal` | Clock, time zone and calendar edges | Date boundaries | "Same day" in two time zones |
| `units_scale` | Scale and units | Numeric scale | Cents versus dollars |
| `service_parameter` | Set a service parameter | n/a | Page-size cap of 2 |
| `response_edit` | Reorder, drop a field, empty acknowledgement, error | n/a | `refund` returns `{}` |
| `timing` | A change as the agent reads or acts | n/a | The order ships after the agent lists it |
| `json_edit` | Edit inside a JSON field where a scope is declared | n/a | An item price in `orders.items[*].price` |
| `edge_value` | Zero, negative, huge, empty, padded or non-ASCII values, drawn with Hypothesis | Negative amount | Empty name |

Look in `search.family_coverage` for how many worlds each family made and how many the search visited, admitted and executed. If a family was skipped, look for `no hint`, `not applicable`, `not reached` or `error` in the [report](../reference/report.md). SQL omits families that require a live service. The research pack has its own [document and search changes](../reference/research-changes.md).

## Composition

Some mistakes take two changes to expose. For example, the audit can create a new group of invoices and then set one payment in that group to `NULL`. At depth two it proposes the second change using the result of the first. The sequence is the *mutation path*.

## Your own mutators

Start by setting the target fields or boundary values for an existing family. If you need a particular combination, compose families into a named change. For a new operation, [implement the `Mutator` protocol](../guides/extending.md). The extension API is experimental.
