# Worlds and mutations

To test an agent, isitright changes the records it works with. In the [agent walkthrough](../get-started/agents.md#step-3-check-an-ambiguous-order), a shop’s customer has placed three orders and asks to cancel the most recent one. The audit copies the latest order together with its payment. The customer now has four orders, two of them equally recent, and either could be refunded.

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

These are the families you’ll see most often. When isitright looks for a value to test, it starts with those in your query, program or scenario.

| Family | What isitright does | SQL example | Agent example |
|---|---|---|---|
| `boundary` | Tries a value you compare with, and the values just above and below it. For a status, it tries the next allowed value. | An amount of exactly 100 when the query says `> 100` | An order that is no longer `pending` |
| `missing` | Removes a value or sets it to null. | `NULL` in a column that allows it | An optional field that is absent |
| `duplicate` | Copies a record and the records that depend on it. | A second, identical row | A second, identical order |
| `tie` | Gives two records the same value in the field used for sorting. | Two rows tied at `ORDER BY ... LIMIT` | Two orders with the same timestamp |
| `empty` | Removes everything that belongs to a record. | A group with no rows | A customer with no orders |
| `key_collision` | Adds a record that matches, or nearly matches, the details used for a lookup. | Two rows with the same join key | Two customers with the same name and ZIP code |
| `cardinality_boundary` | Changes how many records there are, to the number you compare with and one more. | A group exactly at a `HAVING` threshold | One more order than fits on a page |
| `prior_operation` | Applies one of the service’s own actions before the run. | Not used | An order already cancelled and refunded |
| `response_edit` | Edits a tool’s reply: reorders it, drops a field, empties it or returns an error. | Not used | A refund that returns `{}` |
| `timing` | Changes a record while the agent is working. | Not used | An order that ships after the agent lists it |

??? note "Other families"

    | Family | What isitright does | SQL example | Agent example |
    |---|---|---|---|
    | `dangling` | Points a record at another one that doesn’t exist. | An unmatched row, if the schema allows it | A deleted payment method |
    | `split` | Replaces one record with two that add up to the same total. | One payment recorded as two rows | A payment split across two methods |
    | `representation` | Writes the same value in a different way. | Trailing spaces | Timestamps with UTC offsets |
    | `out_of_scope_extreme` | Gives an unrelated record the highest or lowest value. The answer shouldn’t change. | The largest amount belongs to a row the query should ignore | The shop’s newest order belongs to another customer |
    | `reference_swap` | Moves a record to a different existing owner. | A row moved to another parent | An order that changes owner |
    | `temporal` | Tries clock, time zone and calendar edges. | Dates on either side of midnight | “Same day” in two time zones |
    | `units_scale` | Changes the unit or scale of a number. | A different numeric scale | Cents instead of dollars |
    | `service_parameter` | Changes a setting of the service. | Not used | A limit of two orders per page |
    | `json_edit` | Changes a value inside a JSON field you described. | Not used | An item price in `orders.items[*].price` |
    | `edge_value` | Tries unusual values, such as zero, negative or very large numbers and empty, padded or non-ASCII text. | A negative amount | An empty name |

Look in `search.family_coverage` for how many worlds each family made and how many the search visited, admitted and executed. If a family was skipped, look for `no hint`, `not applicable`, `not reached` or `error` in the [report](../reference/report.md). SQL omits families that require a live service. The research pack has its own [document and search changes](../reference/research-changes.md).

## Composition

Some mistakes take two changes to expose. For example, the audit can create a new group of invoices and then set one payment in that group to `NULL`. At depth two it proposes the second change using the result of the first. The sequence is the *mutation path*.

## Your own mutators

Start by setting the target fields or boundary values for an existing family. If you need a particular combination, compose families into a named change. For a new operation, [implement the `Mutator` protocol](../guides/extending.md). The extension API is experimental.
