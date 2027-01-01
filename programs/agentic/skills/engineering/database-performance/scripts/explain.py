#!/usr/bin/env python3
"""Measure one SQL statement with EXPLAIN ANALYZE, several times, each run rolled back.

    scripts/explain.py query.sql --database <name>
    scripts/explain.py query.sql --database <name> --runs 9 --timeout 30s
    scripts/explain.py query.sql --database <name> --setup setup.sql     run setup.sql first, in the same transaction
    scripts/explain.py delete.sql --database <name> --write              a statement, or a setup, that writes
    scripts/explain.py query.sql --database <name> --setup index.sql --setup-once --write     try an index

The file has one statement, without EXPLAIN. The connection is `DATABASE_URL`, else the `PG*` variables, through psql.
`--database` does not choose the database: it is the one you mean to run in, and any other is refused.

Each run is a transaction of its own: BEGIN READ ONLY (BEGIN with --write), SET LOCAL statement_timeout, the setup,
EXPLAIN (ANALYZE, BUFFERS, SETTINGS, FORMAT JSON, and WAL with --write), ROLLBACK. With --setup-once there is one
transaction, rolled back at the end, and each run is undone by a savepoint; the setup's time and the size of each index
it built are printed. The first run is the warm-up. The nodes printed are those of the median warm run:

    self ms             the node's time multiplied by its loops, less its children's
    estimated, actual   rows, each multiplied by loops
    apart               how many times larger one is than the other
    buffers             shared and local pages the node touched itself, in the cache or not

To keep a measurement and compare it with another, use snapshot.py and compare.py.
"""

from __future__ import annotations

import argparse
from pathlib import Path

import measurement


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("statement", type=Path, help="file with one SQL statement")
    measurement.add_arguments(parser)
    arguments = parser.parse_args()

    texts, setup = measurement.check(arguments, [arguments.statement])
    database, version = measurement.connect(arguments.database)
    [plans], setup_line = measurement.measure(texts, setup, arguments)

    print(f"{database}, Postgres {version}")
    if setup_line:
        print(setup_line)
    print_runs(plans)
    median = measurement.median_run(plans)
    print(f"\nrun {plans.index(median) + 1}, the median warm run\n")
    measurement.print_nodes(median)
    if len({measurement.shape(plan["Plan"]) for plan in plans}) > 1:
        print("\nThe plan was not the same in every run.")
    return 0


def print_runs(plans: list[dict]) -> None:
    print(f"\n{'run':<4} {'planning ms':>12} {'execution ms':>13} {'buffers':>9} {'not cached':>11}")
    for number, plan in enumerate(plans, start=1):
        root = plan["Plan"]
        notes = ["warm-up"] if number == 1 else []
        if "JIT" in plan:
            notes.append(f"JIT {plan['JIT']['Timing']['Total']:.1f} ms")
        print(
            f"{number:<4} {plan['Planning Time']:>12.3f} {plan['Execution Time']:>13.3f} "
            f"{measurement.buffers(root):>9,} {root.get('Shared Read Blocks', 0):>11,}  {', '.join(notes)}".rstrip()
        )


if __name__ == "__main__":
    measurement.run(main, "explain")
