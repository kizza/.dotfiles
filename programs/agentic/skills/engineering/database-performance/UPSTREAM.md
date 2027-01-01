- Drawn on: https://github.com/neondatabase/postgres-skills
- Tree: 63c9c429b5363ab9328bf881b37012fa6ca833b1
- Read: 2026-12-31
- Licence: Apache-2.0

Not vendored: everything here is written in our own words and edited here. The upstream files read were `query-optimization.md`, `performance-diagnostics.md` and `indexing.md`, under `skills/postgres-best-practices/references/`.

**Taken**: the vocabulary for reading a plan, in `references/reading-a-plan.md`. Which nodes there are, what each suggests, and which signs to look for: rows removed by a filter, estimates far from actual rows, spills to disk, subplans with many loops.

**Not taken**:

- Server settings, vacuum, bloat, connections and monitoring. They are site reliability, which this skill is not.
- The statistics queries for unused indexes, scan ratios and cache hit rates. They mean nothing on a development copy.
- The rewrite of a correlated subquery as an inner join, which drops the rows that have no match.
- The advice to find the slowest node by its printed time, which includes its children's and is for one loop.
- A plain `SET` for a setting changed in an experiment.

**Not from upstream**: before and after, the experiment method, the states of the statistics, n+1s, migrations, everything about ActiveRecord and tenancy, and the scripts.
