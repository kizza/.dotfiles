# The shared copy

## Before the first statement

1. Check the database: `SELECT current_database()`. The scripts refuse any database but the one `--database` gives.
2. Check who is using it: `pg_stat_activity`, for long transactions and index builds. If a long job is running, ask whoever started you before a long run, an index or a write.
3. Check that its schema has every column the query refers to. For one it lacks, see _Adding a column_ below.
4. Check the tables' statistics: `last_analyze` and `last_autoanalyze` in `pg_stat_user_tables`. A restored copy can have none. `ANALYZE` a table that was never analysed, before the first measurement and never between two that will be compared.

Pick tenants by counting the rows each has in the tables the query reads.

Say in the report what was run there, any `ANALYZE` included. Leave any vacuum or repair of it to the human.

## Trying an index

Put the `CREATE INDEX` in a `--setup` file and add `--setup-once --write`. The index is built once, every statement is measured in the same transaction, and it is all rolled back. The scripts print how long the build took and the index's size.

- **Measure everything that needs it in one go**, the writes included: give `scripts/snapshot.py` a directory. Writes to the table wait from the build until the rollback, so have every statement ready first.
- **A build longer than `--timeout`** needs its own `SET LOCAL statement_timeout = '…';` at the top of the setup file. Each statement measured goes back to `--timeout`.
- **A lock not granted within two seconds fails the run**, which means something is using the table. Ask, and try later.
- **Leave out `CONCURRENTLY`**, which cannot run in a transaction. The migration still needs it.
- **An unused index is not yet shown to be useless.** Postgres ignores an index in the transaction that built it when the build met recently updated rows. Try it in an isolated database.

## Adding a column

A nullable column that the new SQL refers to can be added with the same flags. **It blocks every read and write of that table by anyone else, from the `ALTER TABLE` until the rollback**, where an index blocks only writes. Check again that nothing is using the copy, have every statement ready, and keep the runs few.

Every row in the column is null, so the figures say nothing about the values to come. Where those matter, use an isolated database.

## Measuring a write

With `--write` each run is rolled back, which does not undo everything:

- **Dead rows** stay in the table and its indexes, so later runs read more pages. Keep the runs few.
- **Sequences** stay advanced.

Two more things to know:

- **Locks** on the rows it writes last until the rollback, and anyone else writing them waits.
- **Deferred constraints** are checked at commit, so a rolled-back write never measures them.
