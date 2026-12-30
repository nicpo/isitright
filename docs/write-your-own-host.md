# Write your own host

A *host* takes the records for one audit run and makes them available to your program. If your program reads a CSV file and writes a table, you can give it a fresh directory for each run and compare the output with an independent calculation.

!!! example "Scenario: A regional sales report"

    The northern sales are 10 and 20. The mean is 15, so a program that drops the fractional part gets the answer right. Add another sale of 10 and the mean becomes 13⅓. Now the program reports 13.

From the repository root, run this Python example to see which records expose the mistake. It uses the [table program and its host](https://github.com/nicpo/isitright/tree/main/examples/hosts/table_cli) and needs no live agent.

```python
from examples.hosts.table_cli.host import audit

result = audit(["--integer-mean"])
print(result["found"], result["rows"])
print(audit([]))
```

```text
True 3
{'found': False, 'attempts': 159}
```

With truncation enabled, the audit kept three rows. With the ordinary calculation, it tried 159 changes without finding a disagreement. The core interfaces used here are experimental.

## What you provide

Start by defining which rows the search can change. Then connect the program and tell the audit how to check its answer. The example lives in `examples/hosts/table_cli/host.py`.

1. **An entity schema and a world spec.** Collections, typed fields, keys, and the domain rules that make a changed state valid.

    ```python
    from isitright.core.entities import CollectionSpec, EntitySchema, FieldSpec
    from isitright.core.constraints import Range
    from isitright.core.spec import WorldSpec

    SCHEMA = EntitySchema(
        collections=[
            CollectionSpec(
                name="sales",
                key="id",
                fields=[
                    FieldSpec(name="id", type="int"),
                    FieldSpec(name="region", type="text"),
                    FieldSpec(name="amount", type="float", nullable=True),
                ],
            )
        ]
    )
    SPEC = WorldSpec(
        id="sales", schema=SCHEMA, constraints=[Range(path="sales.amount", min=0, max=1000)]
    )
    ```

2. **A host.** Set `fidelity` to describe the execution environment. Implement `prepare(spec, world)` as a context manager. In this example it writes `data.csv` to a temporary directory and yields a handle to the program.

    The handle’s `run(extra)` method accepts a list of command-line arguments and returns the rows of `out.csv` as dictionaries. Exiting the context removes the temporary directory. [Try the handle directly](guides/extending.md#a-mutator).

3. **An oracle.** The [oracle](glossary.md#oracle){.ir-term}’s `reference` function skips blank amounts and calculates the mean per region. The `compare` function checks the region names first and then compares the numbers with absolute and relative tolerances of `1e-9` for floating-point noise.

4. **Hints.** The `scope` hint selects the sales collection and the `column` hint identifies `sales.amount`.

## What you get

The `search` function calls `evaluate` on eligible worlds. In this example, `evaluate` runs the program and returns `AGREE` or `DISAGREE` with the validity result. If it finds a disagreement, `minimize_world` tries removing rows while preserving the difference.

The example’s `audit` function returns `found` and either the remaining row count and `state` or the number of attempts. Inspect `result["state"]` to see the sales behind the first result.

## What to decide

- **Fidelity.** The example runs the actual program in a separate process (`NATIVE_ISOLATED`). Choose the [fidelity](concepts/validity-and-fidelity.md#execution-fidelity) that describes your setup.
- **Isolation.** A temporary folder keeps inputs separate. For untrusted code, review the [data host’s execution limits](data/run.md) and use an appropriate sandbox.
- **Missing values.** Check how your program reads a blank field and whether the reference treats it the same way.
- **Precision.** Choose a tolerance that fits the task. A rounding rule for published prices may differ from a rule for intermediate calculations.
