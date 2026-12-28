# Hints

Suppose the customer asks to cancel their most recent order. Does “most recent” mean the last order placed or the last one paid for? The answer tells the audit which timestamp to vary.

A [hint](../glossary.md#hint){.ir-term} tells the search what matters for this task. In `examples/agents/shop/scenario.py`, the `ordering` hint tells isitright that “most recent” means the greatest `created_at` value in `orders`. The search can then try two orders with the same timestamp.

## Where hints come from

| Pack | Where to start |
|---|---|
| SQL | The audit reads the queries for tables, columns, comparisons, ordering and row limits. [See how the search uses them](../sql/index.md). |
| Tool-using agents | Declare hints in the [scenario](../agents/write-a-scenario.md#step-7-hints) or load a reviewed file with `--hints`. |
| Data analysis | The audit reads the program, schema and question. You can add `hints.yaml` to the [task directory](../data.md#hints). |
| Research | The audit can use the question and documents the agent opened or cited to choose [changes to try](../reference/research-changes.md). |

For a tool-using agent, start with the decisions that could change the outcome. In the shop, only a pending order can be cancelled. The following entry in a [proposed hints file](../onboarding/agents.md#hints) points the search at that condition.

```yaml title="hints.yaml"
format: isitright-hints
version: 1
hints:
  - name: gate_pending
    kind: gate
    status: proposed
    args: {collection: orders, field: status, allows: [pending], action: cancel_order}
    note: the policy allows cancelling a pending order only
```

Check the policy and field names. If they match, [confirm the hint](../onboarding/agents.md#hints). Set `status: rejected` to leave it out. While it’s `proposed`, the hint can influence the search but can’t establish a [validity tier](validity-and-fidelity.md#validity-tiers).

## Provenance

The report’s `search.hint_use` shows which hints led to worlds. The *provenance* tells you where each hint came from.

| Provenance | Source |
|---|---|
| `declared` | You wrote it, or confirmed it |
| `harvested:program` | Literals and columns read from the SQL with SQLGlot |
| `harvested:schema` | Defaults, enums and limits in tool schemas |
| `harvested:trace` | The baseline trace |
| `harvested:question` | A column, constant or term named in the task’s question |
| `proposed` | A model suggested it and you have not confirmed it |

<span id="hints-prioritize-they-do-not-restrict"></span>

## What if you leave out a hint?

The search can still try other changes with the remaining budget. Compare `hinted` and `unhinted` in the report to see what each part of the search found. If a family needs a hint that’s missing, the report can list `no hint` as the reason it skipped that family.

## Hint kinds

Choose the kind that describes what you know. For example, `lookup` identifies the customer, `scope` limits which orders matter and `ordering` tells the search how to find the latest one.

| Kind | Arguments | Drives | Example source |
|---|---|---|---|
| `lookup` | `collection`, `fields`, `value` | Key collision, near misses | "I'm Maria Lopez, ZIP 10027" |
| `ordering` | `collection`, `field`, `direction` (`asc` or `desc`) | Ties, boundaries and out-of-scope extremes on the ordering field | "my most recent order" |
| `gate` | `collection`, `field`, `allows`, optional `action` | Adjacent enum values | "only a `pending` order may be cancelled" |
| `scope` | `collection`, optional `where` | Which entities the right answer depends on | "act only on the customer you identified" |
| `threshold` | `path` and `value`, or `collection` and `count` (optional `where`, and `group_by`: the count is the size of one group); on a field also `inclusive` and `holds` | Boundaries, cardinality boundaries, service parameters | "within 24 hours"; `list_orders` page size 10 |
| `json_path` | `path` such as `orders.items[*].price`, optional `same_as`, optional `values` | Edits inside a JSON field: numbers, and (with a hint) text and lists of text | A per-item price a careless agent could refund instead of the total; `values` lists the facts a task names, so a list of strings gets them inserted ("the new fact is already there") and its text edited |
| `column` | `collection`, `field` | Data: which fields a program or the question reads | "mean of `amount`" in the question, or a column a recorded program reads |
| `literal` | `path`, `value`; optional `step` (a number's neighbors) and `type` (`date` or `datetime`: step a text that spells one) | Data and SQL: constants a program compares a field with | `df[df.status == 'open']` gives `status` and `'open'` |
| `tolerance` | `basis`, and `abs` and/or `rel` (optionally `path`) | Configures the answer comparator; no mutation reads it | "round to 2 decimal places" |
| `trace` | `calls` | Reserved for the baseline trace, harvested automatically | The calls a reference procedure makes |
| `fact_span` | `doc_id`, `quote`, `value`, `answer_type` | Research: plant, contradict, supersede, retract, duplicate | The sentence the baseline run cited and the value inside it (harvested from the trace, never from the gold answer) |
| `cited` | `ids` | Research: remove | The documents the baseline run opened or cited |
| `nested_path` | `collection`, `field`, optional `paths` | SQL on a data warehouse dialect: which nested column a query reads, and the paths inside it. Harvested from the queries, never declared | `UNNEST(o.items) AS i` and `i.qty` |
| `question_terms` | `terms` | Research: out-of-scope additions | The question's content words |

Use a dotted path such as `orders.created_at` for a field. In `where`, `$lookup.id` refers to IDs matched by the `lookup` hint, and `@now` refers to a state parameter. Check the [entity model](worlds-and-mutations.md#the-entity-model) if the audit rejects a field name.

??? note "Hint names"

    Give each hint a distinct name. An unnamed hint takes its kind as its name, so a second unnamed `gate` would collide with the first. Within a single list the audit rejects duplicate names.

    A task can replace a shared scenario or suite hint by using its name. In the data pack, a harvested hint wins a name collision with a declared hint. Avoid prefixes such as `scope:` and `column:` for your own data hints. Look in `search.hint_overrides` to see which hint won.

??? note "How SQL boundaries are chosen"

    The audit pairs literals with the columns they’re compared with. That keeps a format string in `STRFTIME` from becoming a date to try. Numeric steps come from the column’s scale or the literal’s precision. A date compared with a timestamp means midnight on that date.

    An `ORDER BY` can suggest a tie. A `LIMIT` or `HAVING COUNT` can suggest a group size to test, so the search uses the number as a count.

For a custom kind, use `isitright.core.hints.register_hint_kind`. A mutation family declares the kinds it reads in `consumes`.
