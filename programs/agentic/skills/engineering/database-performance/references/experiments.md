# Experiments

## Changing one thing

- **A setting** (`enable_seqscan`, `jit`, `work_mem`) is changed with `SET LOCAL` in the `--setup` file, to learn something about the query. `enable_…` settings answer "what would the other plan have cost".
- **An index** on the shared copy is tried as `shared-copy.md` says. In an isolated database, create it between two measurements: in a `--setup` without `--setup-once`, every run builds it again.

**A generic plan** is worth testing where the connection uses prepared statements: after a few executions Postgres may settle on one plan for every tenant. To measure that plan, give `scripts/explain.py` the statement `EXECUTE …` and this `--setup` file:

```sql
DEALLOCATE ALL;
PREPARE … AS …;
SET LOCAL plan_cache_mode = force_generic_plan;
```

## Equal results

Compare each alternative with the original, for every tenant, both ways round:

```sql
(SELECT …original… EXCEPT ALL SELECT …alternative…)
UNION ALL
(SELECT …alternative… EXCEPT ALL SELECT …original…);
```

No rows means equal. `EXCEPT ALL` keeps duplicates, which plain `EXCEPT` hides. Where the caller relies on order, compare the ordered ids as well.

A rewrite most often goes wrong in a join:

- **It multiplies rows**, where more than one matches.
- **It drops rows**, where an inner join replaces a subquery in the `SELECT` list that gave null for no match. That needs a left join.

Check that the data has the rows that tell shapes apart: a null foreign key, a parent with no children, a parent with several, a record belonging to another tenant. Insert any it lacks inside the same rolled-back transaction as the comparison. For a write, compare the rows affected.

## What an index costs

Every index is maintained by every insert, and by updates that touch its columns or cannot stay on the same page. A delete leaves its entries for vacuum to remove. Measure, with and without the new index, as `shared-copy.md` says:

- its size
- the time and WAL of a bulk insert, and of the update or delete the application makes most
- whether an update that used to leave the indexes alone no longer does, because the column it changes is now in one

Then check whether a wider index already there serves the query, and whether the new one makes a narrower one redundant.

## An isolated database

Stop if the worktree cannot be isolated, and check the connection again: an isolated worktree's shell can still default to the shared copy.

### The data

Load it with `INSERT … SELECT … FROM generate_series`, not through factories: the size is the point. Bring these as near to production as the question needs:

- **Scale**: enough rows that a scan of the table and a use of the index differ clearly. Record the fraction of production's size.
- **Skew**: the largest tenant's share of the rows, a middle tenant's, and a long tail of small ones.
- **Proportions the query filters on**: how many rows are null, in each status, recent.
- **Row width**, since buffers follow it.
- **Order on disk**, where production's rows arrive in time order.
- **The indexes production has**, all of them that touch these tables.

Take the proportions from aggregate queries on the shared copy, never by copying rows.

A table that has never been vacuumed has no visibility map, so an index-only scan still visits the table. `VACUUM` the synthetic tables once where that matters, and again between two shapes of a write.

### The states of the statistics

A plan follows what Postgres believes about the table, so the same query on the same rows can have a good plan one day and a bad one the next. Where that is the question, measure each shape in each state:

| State | How to produce it | When production is in it |
| --- | --- | --- |
| missing | load a new table and never analyse it | a table or column just added |
| stale | analyse, then load the rows the change will bring | a feature just turned on, or a tenant just arrived |
| fresh | `ANALYZE` after loading | the ordinary case |

- Turn autovacuum off for the synthetic tables (`ALTER TABLE … SET (autovacuum_enabled = false)`), or it moves an experiment from one state to another.
- Analysing an empty table, or a column that is still all null, tells Postgres nothing about the values that will come.
- Stale for one tenant is the case most often missed: statistics gathered while only the first tenant had rows say that the second has almost none.

A shape that is good in every state is worth more than one that is best in the fresh state.
