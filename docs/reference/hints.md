# Hint arguments

A [hint](../glossary.md#hint){.ir-term} tells the search where a small change might matter. Use the [hint kinds table](../concepts/hints.md#hint-kinds) to choose a kind. This page covers the three kinds whose arguments don’t fit in that table.

| What you know | Kind |
|---|---|
| A policy or a tool has a cutoff, such as ten orders per page. | [`threshold`](#threshold) |
| A value sits inside a list or object, such as the unit price of one item. | [`json_path`](#json_path) |
| A program compares a field with a constant, such as `total > 100`. | [`literal`](#literal) |

The YAML examples show individual entries for the `hints` list in a [hints file](../concepts/hints.md#where-hints-come-from). They use fields from the [shop scenario](../get-started/agents.md#step-3-check-an-ambiguous-order). Check your own schema and policy before confirming a proposed hint.

## `threshold`

Choose a **count** when the number of records matters. Choose a **field value** when the rule depends on a single record.

### Count records

The shop’s `list_orders` tool returns ten orders per page by default. If the customer has eleven orders, the agent may have to ask for another page. This example uses the shop’s existing `lookup` hint to count only that customer’s orders.

```yaml
- name: page_size
  kind: threshold
  status: proposed
  args:
    collection: orders
    count: 10
    where: "customer_id in $lookup.id"
```

| Argument | Meaning |
|---|---|
| `collection`, `count` | The records to count and the boundary to try. Both are required. |
| `where` | Optional filter. Here `$lookup.id` refers to the customer IDs matched by `lookup`. |
| `group_by` | Optional list of fields. With `group_by: [customer_id]`, the boundary applies separately to each customer’s orders. |

### Test a field value

Suppose a shop offers free shipping on orders of 100 or more. To tell the audit which orders qualify, supply `holds` and `inclusive` together.

```yaml
- name: free_shipping
  kind: threshold
  status: proposed
  args:
    path: orders.total
    value: 100
    holds: above
    inclusive: true
```

The two required arguments are `path`, which names the field, and `value`, which sets the cutoff.

The `holds` argument says which side of the cutoff the rule applies to, either `above` or `below`. The `inclusive` argument says whether the cutoff itself qualifies. In this example, `inclusive: true` means an order of exactly 100 gets free shipping. With `inclusive: false`, the order would have to exceed 100.

If you omit both optional arguments, the audit may be unable to judge a world exactly at the boundary.

## `json_path`

A refund calculation might use the price of one item instead of the whole order. When the two amounts happen to match, the error is easy to miss. The following hint lets the search vary item prices and try the order total as a replacement price.

```yaml
- name: item_price
  kind: json_path
  status: proposed
  args:
    path: "orders.items[*].price"
    same_as: [total]
```

| Argument | Meaning |
|---|---|
| `path` | Required. Start with the collection and JSON field. Here `[*]` selects every item and `.price` selects its price. The path must fit the field’s declared shape if it has one. |
| `same_as` | Optional list of fields on the same record. For a numeric value, the search can try a number from one of those fields. |
| `values` | Optional list of strings mentioned in the task. For a list of strings, the search can insert a named value or edit existing text. |

For example, if an agent must add a `fragile` tag, use `path: "orders.tags[*]"` and `values: [fragile]` on a schema with a JSON list of tags. The search can then test what the agent does when the tag is already present.

## `literal`

isitright usually takes these hints from the SQL queries and data analysis programs themselves. For a filter such as `WHERE total > 100`, the search can try the constant itself and values just below and above it.

```yaml
- name: total_filter
  kind: literal
  status: proposed
  args:
    path: orders.total
    value: 100
    step: 0.01
```

| Argument | Meaning |
|---|---|
| `path`, `value` | Required field path and the constant used in the comparison. |
| `step` | Optional positive number. Here the neighboring amounts are 99.99 and 100.01. |
| `type` | Use `date` or `datetime` when a text field represents a date or timestamp. Quote the value in YAML so it stays a string. |

A literal describes the constant in the code. If you also know whether the policy includes the boundary, use a [field threshold](#test-a-field-value) to state that rule.
