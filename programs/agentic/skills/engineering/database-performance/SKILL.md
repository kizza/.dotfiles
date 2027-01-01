---
name: database-performance
description: >
  Measures what a change does to the database, across Rails and Postgres, on the shared anonymised
  copy of production: a before and after under EXPLAIN for every query a commit changes, an experiment
  with other shapes when the after is worse, a count of statements for an n+1, and whether a migration
  is safe to run against real volume and live traffic. For a query, scope, association, index or
  migration being written or changed. Not a review: `code-reviews` finds a missing index or an n+1 by
  reading. Not site reliability: it recommends no server setting or maintenance. Use on "is this query
  fast enough", "run EXPLAIN on this", "before and after of this query", "preload or eager_load",
  "does this need an index", "is this an n+1", "is this migration safe", "is raw SQL worth it".
---

# Database performance

How a query behaves depends on the data: how much there is, which tenant asks, what Postgres knows about the table. This skill measures it, for the engineer who has to read and extend the code afterwards. It returns a report. It never edits, commits or pushes the branch it examines, or writes on its pull request.

Find the commit in this table. Where several rows match, do each, from the top.

| When | Job | Read first |
| --- | --- | --- |
| a commit changes a query's shape, whether it is sent, or its behaviour | **Before and after**, always | `references/before-and-after.md` |
| that shows a significant regression or a changed plan, or an experiment is asked for | **Experiment** | `references/experiments.md` |
| a commit changes what is read for each record of a collection | **n+1s** | `references/n-plus-ones.md` |
| a commit adds a migration | **Migrations** | `references/migrations.md` |

For any of them, read:

- `references/shared-copy.md` before the first statement on the shared copy
- `references/reading-a-plan.md` before drawing a conclusion from a plan
- `references/rails-queries.md` when choosing which shapes to compare

Each script's `--help` gives its arguments and output. For `capture.rb`, that is `ruby scripts/capture.rb --help`.

## Where it runs

**The shared anonymised copy of production is the default for every measurement.** Its volumes, tenant skew and statistics are the real ones. Check which database a connection reaches before its first statement, and never connect to production.

Others use the copy, so leave its data as found:

- **Reads run freely**, each with a statement timeout.
- **A write, or an index or nullable column to try, goes inside a transaction that is rolled back.** Check first that nothing else is using the copy: others' writes to the table wait until the rollback, and an added column makes their reads wait too.
- **A plain `ANALYZE` of a table is allowed.** Never degrade or reset statistics.
- **Never migrate it, and never leave an object behind.**

**An isolated database is the exception**, given to the worktree with `worktree-isolation`. Its figures show a mechanism, not production's numbers. Use one for:

- statistics that have to be missing or stale
- a schema change that rewrites a table, or whose new columns have to be filled
- an index that Postgres ignores in the transaction that built it

## Before and after

For each commit that changes a query:

1. **Find the changed queries** in its diff: scopes, associations, relation chains and SQL, and the callers that send them.
2. **Make a detached worktree** under the `worktrees` skill's root, with a `database-performance-` prefix.
3. **Capture the SQL** with `scripts/capture.rb`, at the parent commit and at the commit: the same call, for the largest tenant. Never measure a query typed from memory.
4. **Snapshot both** with `scripts/snapshot.py`, one straight after the other.
5. **Compare them** with `scripts/compare.py`, which marks each significant regression and changed plan. Its thresholds are defaults: change them to suit the query, and say so.
6. **Go on to the experiment** for a regression, a changed plan, or a request. A regression only in times sent goes to n+1s. Otherwise report the table and stop.

## Experiment

A query can be written in more than one shape. This finds the best one, and what it costs.

1. **State the shapes**: the base's, the branch's and the alternatives, each one change away from another so that a difference has one cause.
2. **Pick three real tenants by size**: a small, a middle and the largest.
3. **Run each shape for every tenant** with `scripts/explain.py`, which prints each node's own time, rows and buffers. Drop a shape once it is worse for all three.
4. **Prove the results are equal**, duplicates included. A faster query that returns other rows is a different query.
5. **Measure the write cost** of a new index: its size, and what it adds to the writes the application makes.
6. **Check what is already there**: an index in the schema, a scheduled `ANALYZE`, a cache, how often the path runs.

**ActiveRecord's idiom is favoured.** A scope that composes, reads as the domain and picks up the tenant by default is worth some milliseconds. Recommend Arel, a SQL fragment or a whole statement only for a substantial win, with the gain in figures beside the cost to readability, composability and maintainability. Whoever owns the code decides between them.

## n+1s

For each path that reads a collection:

1. **Count the statements** with `scripts/capture.rb`, for one record and for several. A count that grows with the records is an n+1.
2. **Find the call** that sends the repeated statement, in methods the commit left unchanged too.
3. **Recommend a preload in the caller** that knows the collection, and count again with it.
4. **Look for a spec that fails when the count grows**, and propose one where there is none.

## Migrations

For each migration, against the table's real volume and live traffic:

1. **Take `strong_migrations`' verdict** where the application has it, and verify what each `safety_assured` claims.
2. **Find each operation's lock**, how long it lasts, and whether it scans or rewrites the table.
3. **Size it on the shared copy**: the table's rows and bytes, and how long the scan or build takes there.
4. **Check both directions of a deploy**: the old code on the new schema, the new code on the old, and the way back.
5. **Check a backfill** for its batches, for running it twice, and for stopping halfway.
6. **Snapshot the queries a new index is for**, without it and with it.

## The report

A finding has a mechanism and a measurement: what Postgres does, why, and what that costs at a stated size. "This might be slow" is not one. Say when a difference is too small for any user or job to notice, and when the branch's shape is already the right one.

Return these in order, leaving out what does not apply:

1. **Verdict**: a line for each regression, n+1 and unsafe migration, worst first, and the shape to use, which may be the one already there. Say what would change it.
2. **Before and after**: `compare.py`'s table for each commit, and the cause of each regression.
3. **Experiment**: a row for each shape and a column for each size of tenant, each cell milliseconds / buffers, then write cost. The Ruby and the SQL of the recommended shape, and the lines of the plan that explain it.
4. **n+1s**: the statements sent for one record and for several, before and after, and the call that repeats.
5. **Migrations**: for each operation, its lock, the table's size, the time measured, the risk and the safe form.
6. **Still open**: each point the shared copy could not settle, with the statement that would settle it.
7. **How to repeat it**: the commits, the call captured, the scripts and SQL in full, the directory of snapshots, what was run on the shared copy, and how it differs from production.

- **No row, identifier or personal detail from the copy goes in a report.** A plan prints its binds: put a placeholder for each. Identify a tenant only by its size.
- **Never compare milliseconds** from different data, different statistics or a warm-up run.
- **Recommend no server setting.** Say what changing it showed about the query.

Leave the worktree and the snapshots in place and give their paths. Removing them is the human's to ask for.
