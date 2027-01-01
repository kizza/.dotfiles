# Rails queries

What to vary, and what each choice costs. Measure each before recommending it.

## Loading an association

| | Queries | Rows | Suits |
| --- | --- | --- | --- |
| `preload` | one more for each association | each table's own | showing records with their associations |
| `eager_load` | one, with a `LEFT OUTER JOIN` | parents repeated for each child, and multiplied by a second `has_many` | filtering or ordering by the association and also reading it |
| `joins` | one | parents repeated for each child, childless ones dropped | filtering only: it loads nothing, so reading the association afterwards is an n+1 |
| `includes` | `preload`'s, or `eager_load`'s once a condition refers to the association | either | leaving the choice to Rails. A later scope can change it unnoticed, so measure what it became |

- `eager_load` of a `has_many` with a `limit` runs a `DISTINCT` query for the ids first. Count it.
- `preload` sends the parents' ids as a list. For a page of records that is nothing; for an export, load in batches.
- To filter by a `has_many` without repeated parents, use a subquery, `where(id: Child.where(…).select(:parent_id))`, rather than `joins` with `distinct`, which builds the duplicates and then sorts them away.

## Subqueries

- `where(id: relation)` becomes `IN (SELECT …)`, which Postgres can plan as a join. It composes, and is usually the first alternative to try.
- **Inside an `or`, Postgres cannot plan it as a join.** The subquery becomes a filter tested on each row, and an index on that column goes unused. Compare it with two queries, a union, and `= ANY(ARRAY(subquery))`, which runs the subquery once and can use the index.
- `pluck` followed by `where(id: ids)` is a round trip and a list. It can win where the ids are already loaded, and hides the relation from Postgres where they are not.
- `NOT IN` with a null in the subquery returns no rows. `where.missing` or `NOT EXISTS` says what was meant.

## Default scopes

A default scope is applied to the model's own queries, and to its associations when they are preloaded or joined. So a condition can be in the SQL several times without being in the code being read. In the captured SQL, find each condition nobody wrote, and measure the query without it.

- `unscope(where: :column)` removes the one condition. It is the narrower tool, and says what it removed.
- `unscoped` removes everything, the tenant condition included, and whatever was chained before it. It exposes other tenants' rows unless something else restricts them.
- Neither reaches a condition that a join put in its `ON` clause.

## Tenancy

A tenancy library adds `tenant_id = …` to each scoped model. It is there for safety, and it also changes plans, for better and for worse:

- **It can lead to the wrong index.** Beside a selective foreign key, an index that leads with the tenant can look as good as the foreign key's, above all when statistics are missing or stale. Postgres then reads every row the tenant has. The cost grows with the tenant, so test the largest.
- **It lowers estimates.** A foreign key already implies the tenant, but Postgres counts the condition as narrowing further, and may choose a nested loop for rows it does not expect.
- **It can be what makes an index usable**, when the index leads with the tenant and nothing else in the query is selective.

So compare the two consistent forms:

- **every joined table** restricted to the same constant tenant
- **none but the outermost**, the joins relying on the foreign keys

A mixture is usually an accident of which models have the scope. Measure it where the code already has it, and do not introduce one.

Removing a tenant condition is a decision about safety as well as speed. Recommend it only where the outer query still restricts the rows to the tenant, prove the results equal with other tenants' rows present, and state in the finding what now guarantees the boundary. Never recommend removing the last one.

## Indexes

- Columns compared for equality first, then the range or the order.
- A partial index is used only where the query's own conditions imply its `WHERE`. A generic plan with that value as a bind cannot show that they do.
- An index leading with the tenant serves queries for a tenant; a lookup by foreign key usually needs only the foreign key.

## Leaving the idiom

Try, in order, and stop at the first that is good enough:

1. another idiomatic shape, which may be able to use an index already there
2. an index
3. a SQL fragment inside a scope that still composes
4. Arel, or a whole statement

Each step down needs a larger win to justify it. In the recommendation, show the Ruby of the idiomatic shape beside the Ruby of the faster one: the reader judges the cost by seeing both.
