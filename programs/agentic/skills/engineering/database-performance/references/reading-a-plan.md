# Reading a plan

`scripts/explain.py` has already done the arithmetic for time, rows and buffers. Do it by hand for a plan as Postgres prints it.

## The figures

- **Time and rows are per loop.** A node showing 0.02 ms and 1 row with `loops=50000` took a second and produced 50,000 rows. Multiply both by `loops` before comparing anything. Before Postgres 18 the rows per loop are rounded to a whole number, so a node that finds a row in one loop out of ten can show 0.
- **Time includes the children's.** The slowest node is not the one with the largest time, which is always near the top. Subtract the children to find where the time went.
- **Buffers include the children's too, but are totals already.** Do not multiply them by `loops`.
- **Below a `Gather`, loops are processes.** Time multiplied by loops is work done, not time waited.
- **Cost is not time.** It is the planner's estimate in its own unit, useful for seeing why it preferred one plan to another.
- **Execution time leaves things out**: planning, sending the rows, and ActiveRecord building objects from them. `Planning Time` is paid on every call without a prepared statement, and on a quick query it can be the larger part.

## Buffers before milliseconds

A buffer is one 8 kB page touched. For one plan on the same data the number barely changes between runs, while milliseconds move with whatever else the machine is doing. Compare `shared hit` and `shared read` added together: which of the two a page falls under depends on what ran before. A page visited again on every loop is counted each time, because each visit is work.

Milliseconds still matter where the work is not pages: sorting, hashing, evaluating a filter, JIT compilation.

## Estimated against actual

Find the lowest node where the two part by ten times or more. Everything above it was planned on a wrong number, so that is where the explanation is. Causes, which call for different answers:

- **Statistics missing or stale.** Fresh statistics fix it.
- **Conditions that depend on each other.** Postgres multiplies their selectivities as though they were independent, so a tenant condition beside a foreign key that already implies the tenant makes the estimate too low. Extended statistics can describe two columns of one table, never a join.
- **A value unlike the average**: the largest tenant, a rare status, or a generic plan that cannot see the value.
- **Not an error at all.** Below a `LIMIT`, an `EXISTS` or a semi join the node stops early, so it returns fewer rows than estimated.

## What each node suggests

| In the plan | What it says | What to try |
| --- | --- | --- |
| `Seq Scan` with many rows removed by its filter | the whole table read for a few rows | an index on the filter. For a small table, or a large part of it, the scan is right |
| `Index Scan` with rows removed by `Filter` | the index finds more than is wanted, and the rest is discarded row by row | the filtered column in the index, or a more selective index |
| `Index Only Scan` with many heap fetches | the table is visited anyway | check that the table has been vacuumed before judging the index |
| `BitmapAnd` | two indexes read and intersected | see how many rows each side reads: a selective one gains nothing from a broad one |
| `Bitmap Heap Scan`, `lossy` blocks | the bitmap outgrew `work_mem`, so whole pages are rechecked | fewer rows from the index |
| `Nested Loop` with many loops | the inner side runs once for each outer row | an index on the inner side; or find why so few outer rows were expected |
| `Hash Join`, more than one batch | the hash spilled to disk | fewer or narrower rows into the hash |
| `Sort`, `external merge` | the sort spilled to disk | an index in that order, or sorting fewer rows |
| `SubPlan` with many loops | a subquery run once for each row | a left join, a lateral join or a grouped subquery, proven equal (`experiments.md`) |
| `InitPlan` | a subquery run once, its result reused | usually what is wanted |
| `hashed SubPlan` | the subquery read in full and probed for each row | whether the outer condition can use an index instead |
| `Memoize`, few hits | a cache that is not helping | nothing by itself: look at the estimate that led to it |

Confirm a spill as the cause with `SET LOCAL work_mem`. The recommendation is still about the query.

## Traps

- **Usage statistics mean nothing on a development copy.** Scan counts, unused indexes and cache hit rates describe the queries that database has served, which are not production's. An index with no scans there may be the busiest one in production.
- **JIT appears above a cost threshold**, so it can arrive with scale and add more than it saves. When the script reports it, measure again with `SET LOCAL jit = off` to know how much of the time is JIT.
- **Versions differ.** An index whose leading column the query does not constrain is of little use before Postgres 18, which can skip through that column's values when there are few. Measure on the version production runs.
- **`EXPLAIN` without `ANALYZE` is a guess**, printed in the same format.
