# Migrations

A migration that finishes at once on a development database can stop every request on a busy one.

## `strong_migrations`

Where the application has the gem, its verdict is the first input. It refuses operations known to block for long or to break running code. Read its initializer as well, for what is turned off.

It does not:

- know the table's size or traffic
- read SQL in `execute` or the body of `change_table`: it only asks for them to be checked
- notice a backfill
- check a rollback, unless `check_down` is set
- check a migration older than its `start_after`, or run with `SAFETY_ASSURED` set
- know in which order the code and the migration are deployed

**`safety_assured` turns the checks off for its block.** Find what it is claiming, such as that the column is already ignored or the table is small, and verify that.

## By operation

A brief lock can still stop a table. A lock is granted only when every open transaction that has a conflicting one ends, and each later query that conflicts with it queues behind it. For a lock that blocks reads, that is every query on the table, behind the longest transaction that has read it. Most of the safe forms take such a lock briefly, which is what `lock_timeout` is for.

| Operation | What is blocked, and for how long | Work | Safe form |
| --- | --- | --- | --- |
| add an index, as `add_reference` does by default | writes, for the build | scans | `algorithm: :concurrently` with `disable_ddl_transaction!`. A failed build leaves an invalid index to drop |
| remove an index | reads and writes, briefly | none | `algorithm: :concurrently`, likewise |
| add a foreign key | writes to both tables, for the check | scans | `validate: false`, then validate in a later transaction, which lets writes through |
| add a check constraint | reads and writes, for the check | scans | as for a foreign key |
| add a unique constraint | reads and writes, for the build | scans | a unique index built concurrently, then the constraint with `using_index` (`add_unique_constraint`, Rails 7.1 and later) |
| add a column, nullable or with a default that is not volatile | reads and writes, briefly | none (before Postgres 11, a default rewrites) | as it is |
| add a column with a volatile default, such as a random UUID | reads and writes, for the rewrite | rewrites | a plain column, then its default, then a backfill |
| add a stored generated column | reads and writes, for the rewrite | rewrites | a plain column that the application or a trigger fills, then a backfill |
| add a serial or identity column | reads and writes, for the rewrite | rewrites | a new table: write both, copy, read the new |
| change a column's type | reads and writes, for the rewrite | rewrites, except for a few widenings such as `varchar` to `text` | a new column: write both, backfill, read the new, remove the old |
| set `NOT NULL` | reads and writes, for the check | scans | a check constraint added unvalidated, validated, then `NOT NULL`, which uses it and does not scan (Postgres 12 and later), then drop the constraint |
| rename a column or table | reads and writes, briefly | none | a new column or table, as for a type, or a rename only in the model: running code breaks at once otherwise |
| remove a column | reads and writes, briefly | none | deploy `ignored_columns` first, remove it in a later deploy |
| remove a table | reads and writes, briefly, and on tables its foreign keys refer to | none | deploy the code that no longer uses it first |
| backfill rows | other writes to those rows, until the commit | writes | batches, outside the migration's transaction |

Operations in one transaction keep every lock until it ends. A brief one followed by a backfill is no longer brief.

A new table, empty and unused, needs none of this, except a foreign key from it, which briefly blocks writes to the table it refers to.

## Its size

On the shared copy:

1. **The table**: `reltuples` from `pg_class` and `pg_total_relation_size`, and how many indexes a rewrite would build again.
2. **A scan**: time the check as a query with `scripts/explain.py`, such as one that selects the rows that are null or have no parent. Any row it returns would fail the constraint. Where it used an index, time a full scan instead, which is what the operation does.
3. **A build**: try the index as `shared-copy.md` says, and take the time it prints. A concurrent build scans twice and waits for older transactions, so it takes longer.
4. **A rewrite**: the time of a full scan is the least it could take. Where the real time decides something, run the operation on a table of that size in an isolated database.

The time says how large the risk is, not how long production will take: the hardware and the traffic differ.

Then check the timeouts the migration runs with. They belong to its own session, so they are part of the change:

- **`lock_timeout`** of a few seconds, with a retry, so that a migration that cannot get its lock gives up before many requests queue behind it
- **`statement_timeout`** long enough for the scan or build, where the application's own is shorter

## While it is deployed

Old and new code both run for a while, whichever goes first:

- **Old code on the new schema**: does it still write a removed column, omit one that is now required, or read a renamed one?
- **New code on the old schema**: does it start before the migration has finished, and need the column or the index?
- **Jobs already enqueued**, with the old code's arguments
- **Rolled back**: does `down` run, does it block as the table above says, and does the data written since survive it?

Where either direction fails, it takes more than one deploy. Say which step goes in which.

## Data migrations

- **Batches**: by primary key, each its own transaction, small enough that its row locks are brief. Take the size from the time of one batch, measured as a write on the shared copy. Pause between them where replicas have to keep up.
- **Run twice**: the second run does nothing. The condition that selects the rows is the one the update makes false.
- **Stopped halfway**: the finished batches stay, the rest still satisfy the condition, and the application accepts both. A job or an email sent from inside is not sent again.
- **Rows written while it runs**: the new code already writes the new value, or they are missed.
- **Default scopes**: a tenant condition or an archived flag can leave rows out unseen. Capture its SQL to check.
- **Its own models**: one that uses the application's validations, callbacks or methods changes meaning when they do.

Snapshot the statement that finds each batch, for the first batch and for one near the end, where few rows still match.
