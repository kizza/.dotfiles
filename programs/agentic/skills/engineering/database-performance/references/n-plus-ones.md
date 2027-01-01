# n+1s

## By counting

Run `scripts/capture.rb` on the same path for one record and for several. It prints how many times each statement was sent, and the total.

- **The total should not change with the number of records.** Loading in batches is the exception: it grows by the batch, not by the record.
- **The records must have what the path reads**: children, an optional association that is present, and a different associated record each. Two records that share a parent can hide the repeat behind the query cache.
- **Every kind of record in the collection must be there.** A branch only one kind takes sends its queries only for that kind.

`strict_loading` on the relation raises an error at the first lazy load, which finds the call quickly.

The finding is this count, since a plan shows each statement as cheap. Report it for one record and for several, at the parent commit and at the commit. Say how many records the path really has.

## By reading

The `code-reviews` lenses say how: _Queries and indexes_ in `lenses/guarantees.md`, _Callees in a loop_ in `lenses/counterexample.md`. What reading finds, count before reporting.

These look like a read of what is loaded:

- **They send a query even when the association is loaded**: `count`, `exists?`, `find_by`, `sum(:column)`, `where`, `order`, `limit` and any scope.
- **They send one only when it is not**: `size`, `any?`, `empty?`, `first`, `last`, and `pluck` of the model's own columns.

## The fix

**Preload in the caller that knows the collection.** A memo in the method called saves only the second call on the same record.

- Preload everything the methods called go on to read, not only the association in view.
- Where the method needs a condition or an order, preload an association declared with it, or filter the loaded records in Ruby.
- Count again with the fix, and look at what it loads. Fewer queries is not the aim: one statement that reads the whole tenant is worse than three that each read a few pages.

## The spec that keeps it fixed

Look for one first: a spec of the same path that counts queries, or a detector the suite already runs. Extend it with the record or association it lacks.

Where there is none, propose one:

- **At the lowest layer that can observe the repeat**: the method that loads the collection, else the component or serialiser that reads it, else the request.
- **The same path for one record and for several**, with equal counts. A literal count fails on every unrelated change; allow a bound only where the path loads in batches.
- **Seen to fail** without the preload.

```ruby
it "loads three orders in as many queries as one" do
  account_with_one_order = create(:account, orders: build_list(:order, 1, :with_customer))
  account_with_three_orders = create(:account, orders: build_list(:order, 3, :with_customer))

  queries_for_one_order, queries_for_three_orders = [account_with_one_order, account_with_three_orders].map do |account|
    queries = []
    subscriber = ->(*, payload) { queries << payload[:sql] unless payload[:cached] || payload[:name] == "SCHEMA" }
    ActiveSupport::Notifications.subscribed(subscriber, "sql.active_record") { OrderList.new(account).customer_names }
    queries.count
  end

  expect(queries_for_three_orders).to eq(queries_for_one_order)
end
```

Use what the suite has before writing the subscription out:

- **a matcher that counts the queries in a block**, optionally those matching a pattern, such as the `db-query-matchers` gem's `make_database_queries`
- **a detector that recognises the same query sent from the same place**, such as the `prosopite` gem. It needs at least two records in the example. Check that it raises an error there, since it can be set only to log, and read its list of allowed places before trusting its silence.
