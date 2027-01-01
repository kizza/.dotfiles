# Before and after

## Which queries

A commit changes a query when it changes any of these, whether or not a line of SQL is in the diff:

- **its shape**: a condition, join, order, limit, selected column, default scope, or the association it goes through
- **whether it is sent**: a new call, a preload added or removed, a guard that lets a call through or stops it
- **its behaviour**: the same SQL over more records, for another tenant, in a loop, or inside a transaction it was outside of

Follow each changed scope or method to its callers. Capture the callers, since they decide what is chained on and how often it runs.

## Capturing

Write the call once, as a few lines of Ruby that set the tenant as a request or job would and run the real code path. `to_sql` is not enough: it misses the queries `preload` adds and those the caller goes on to make.

1. Check out the parent commit in the worktree and run `scripts/capture.rb` on the call.
2. Check out the commit and run it again on the same call, into another directory.
3. `diff -r` the two directories. The files that differ are the changed queries: their SQL, or how many times they were sent.
4. Delete the files that are the same from both. Snapshotting a whole page's SQL takes time and says nothing new.

What to watch for:

- **A file's name is what pairs before with after.** Files are numbered within a model and operation (`order-load-1`), so a statement added early moves the later ones along by one. Where the diff shows that, rename them so that like meets like.
- **A value that moves shows as a difference and is not one**, such as the time now. Fix it in the call, or in the files.
- **A path that writes** needs `--write`, and the check that nothing else is using the copy.
- **A path that enqueues a job, sends mail or calls another service** is captured from a spec, since a rollback does not undo those. Subscribe to `sql.active_record` with `ActiveSupport::Notifications.subscribed`, then put the shared copy's values into the SQL.
- **A path that needs a column the copy lacks** is captured in an isolated database, and its SQL given the shared copy's values in the same way.
- **A path that is new at the commit has no before.** Snapshot the after, and judge it on its own plan with `scripts/explain.py`.

## Snapshots

Keep one directory for each pass, outside git: the snapshots contain real values from the copy. Take both labels in the same sitting, since an `ANALYZE` or another job between them changes the figures by itself.

For a series of commits, use each commit's short sha as the label. One commit's after is then the next one's before, where both send it through the same call.

For an index, the two labels are the same commit's SQL, without the index and with it (`shared-copy.md`).

## What is significant

`scripts/compare.py` calls a regression significant when a figure grows by a ratio and also by a floor. The ratio alone would report 2 buffers becoming 4; the floor alone would report a large export that grew by a hundredth.

- **Buffers lead.** The floor is a size that matters little when the pages are cached and is noticeable when they come from disk.
- **Milliseconds follow**, for work that is not pages, such as a sort or JIT. They count only when the two labels' warm runs do not overlap, because the copy is shared and its times move.
- **Times sent** counts as well: the same cheap statement sent for every record is a regression no plan shows.

The ratio and the floors are defaults, each with a flag. Lower the floor for a query sent many times in a request or a job, and raise it for a report run once a month. State the flags in the report when they are not the defaults.

What they miss:

- **a small growth in a query sent many times**, since buffers and milliseconds are for one execution
- **a repeat over a small collection**, which stays under the floor for times sent: capture a call with more records
- **a growth spread over a series of commits**, each under the ratio: compare the first label with the last
- **planning time**, which is in the snapshots and in `--json` but is not judged

## What to do with the verdict

- **A regression in buffers, milliseconds or a timeout**: find the node that explains it, then run the experiment. `--plans` prints both plans where the plan changed; where it did not, run `scripts/explain.py` on each statement.
- **A regression in times sent**: find the call that repeats it (`n-plus-ones.md`).
- **The plan changed, with no regression**: run the experiment for the three sizes of tenant. A plan that is harmless for one can be the wrong one for another.
- **The rows changed**: ask whether the commit meant them to. If it did, more buffers may be the price of the right answer.
- **NOT ALIKE**: the two labels were measured differently. Unless that difference is the one being tested, such as an index in the setup, take them again.
- **A new query**: there is nothing to compare. Say what it costs and how often it is sent.
- **No significant change**: say so, with the table. That is a result.
