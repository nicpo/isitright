# Write a mutator or host

Suppose a sales report drops the fractional part of every average. If all the averages in your example are whole numbers, the report looks right. You could expose the mistake by changing a sale by one cent. Or you might already have the right test data and need a way to run the reporting program.

| What you need | Where to start |
|---|---|
| Try a new change to the data | A *mutator* proposes edits. Try the example below. |
| Run a program in a different environment | A [host](../write-your-own-host.md) loads the data and gives the program access to it. |
| Restrict the records that can occur | Add a [constraint](../concepts/validity-and-fidelity.md#constraints-saying-what-is-allowed). |
| Tell the search which fields matter | Use a [hint](../glossary.md#hint){.ir-term}. |
| Decide what output to expect | Supply an [oracle](../concepts/oracles-and-roles.md). |

## A mutator

From the repository root, use the sales table from the [command-line host example](../write-your-own-host.md). The following Python code proposes adding one cent to each sale separately, then applies just the first proposal. You can check the changed amount before running the reporting program.

```python
from collections.abc import Iterator

from examples.hosts.table_cli.host import HINTS, SPEC, initial_state
from isitright.core.hints import Hints
from isitright.core.mutations import Mutation, SetField, World
from isitright.core.spec import WorldSpec

class AddCent:
    family = "add_cent"
    target = "state"
    consumes = frozenset()

    def propose(self, spec: WorldSpec, world: World, hints: Hints) -> Iterator[Mutation]:
        """Propose one edit per sale in this world, independent of spec and hints."""
        for sale in world.state.entities("sales"):
            if sale["amount"] is None:
                continue
            yield Mutation(
                family=self.family,
                description=f"Add one cent to sale {sale['id']}",
                edits=[SetField(
                    collection="sales",
                    key=sale["id"],
                    path=["amount"],
                    value=round(sale["amount"] + 0.01, 2),
                )],
                touches=["sales.amount"],
            )

base = World(initial_state())
change = next(AddCent().propose(SPEC, base, HINTS))
changed = base.apply(change)
print(change.description)
print(changed.state.entities("sales")[0]["amount"])
```

```text
Add one cent to sale 1
10.01
```

The northern sales are now 10.01 and 20, so their mean is 15.005. To check the program, run this in the same session.

```python
from examples.hosts.table_cli.host import CliTableHost, compare

with CliTableHost().prepare(SPEC, changed) as prepared:
    print(compare(changed.state, prepared.run([])).matches)
    print(compare(changed.state, prepared.run(["--integer-mean"])).matches)
```

```text
True
False
```

The second run truncates the mean to 15. You’ve checked one edit by hand. To have the search try all proposals, replace `default_mutators()` with `[AddCent()]` in the example’s `search` call. Its `evaluate` function runs the program and returns an `Evaluation` with the verdict and validity.

The search checks proposed worlds against the rules and can call `propose` again on an already changed world. For example, a second edit could affect a newly copied sale. If a family raises an exception, check the report for a skipped family. An `INCONCLUSIVE` comparison doesn’t establish a counterexample.

## A host

The `prepare` block above creates a temporary CSV file and gives the subject a handle for running the program. If your program reads a spreadsheet instead, change how the host loads each world. Keep the search and comparison if the expected result stays the same. See [Write your own host](../write-your-own-host.md).

## Hint kinds and constraints

Before creating a hint kind, check the [built-in kinds](../concepts/hints.md#hint-kinds). To register a new one, pass a `HintKind` to `register_hint_kind` in `isitright.core.hints`. List the kinds your family reads in `consumes`. The example needs none.

A constraint that specifies allowed values can guide generation. A Python predicate can reject a proposed world but can’t tell the search which values to try. In a SQL case report, you’ll find these rules under **Rules generation could not use (check-only)**.

## Trust

Review extensions before running them. Direct imports execute Python in your process. The CLI requires `--trust-code` for scenarios that load Python. The core extension interfaces are experimental, so pin the version you test and check the [changelog](https://github.com/isitright-ai/isitright/blob/main/CHANGELOG.md) before upgrading.
