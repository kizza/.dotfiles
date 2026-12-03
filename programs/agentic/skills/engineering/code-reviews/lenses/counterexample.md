---
summary: The counterexample lens — for each thing the change adds, construct the input that breaks it, outside the happy path the specs walk.
read_when:
  - Running the counterexample lens
---

# Counterexample

The other lenses ask whether the change is right, well named and aligned. This one assumes nothing and builds counterexamples: a concrete record, a sequence of calls and the wrong result. It walks out of the diff into the callers and callees it reaches, because that is where the counterexample usually lives.

Write every finding as a scenario, never a category:

> 1. `<setup the product allows>` 2. `<call through the public interface>` 3. `<what comes back>` instead of `<what should>`. `file:line` of the line that lets it through.

## Every path to the state

For each guard, validation, callback or derived value the change adds, list every way the state it protects can be written, and check the guard runs on each:

- the association writer, `<assoc>_ids=`, `<<`, `delete` (no destroy callbacks) against `destroy`;
- the join model written directly, nested attributes, `update_columns`, a form object with its own checks;
- reassignment **away**: the guard must look at the persisted (old) owner as well as the new one;
- `valid?` alone: a validation that writes (an `_ids=` on a persisted record saves immediately).

## Every transition

Create, update, move to another owner, remove the last child, empty a collection, cancel, undo, reopen. For each one the change touches, what does the other side of the transition still show?

## Mixed collections

Where the change aggregates over a collection whose elements can each take a different branch — some with a price and some without, some with a rate and some nil — compute the mixed case. A total that sums only the elements on one branch, or a fallback that applies all-or-nothing, is the finding.

## Callees in a loop

For each value read per element of a collection (a view row, a batch, `map`), follow the call one or two levels into the methods it reaches, **including unchanged ones**, and name every query they make. The preload the change adds covers the association it names, not the association the callee reads next (`price.product`, `scheme.tax`, a `find_by` in a reader). Untouched callees count when the change is what puts them in a loop.

## Failure part way

For each multi-step operation — a job, a service, a transaction around several writes — if step _k_ raises: what has already been committed, enqueued or sent; what follow-up is now skipped; does a retry recover, or does it exit early because the state has already moved?

## Snapshots

Data read before a write, an external call or a lock, then used after it. A cached association on a long-lived instance while another instance writes. Name which copy is stale and what it overwrites.

## nil on the unsaved path

Each new method that dereferences an association or attribute: can it be nil on a built, unsaved or invalid record that still reaches this method (a form re-rendering, a projection, a preview)?

## A bug fix's regression

For a change that fixes a bug, find the regression example and check it would fail without the fix. One that passes for another reason (a different path destroys the record, a factory makes two values coincide) is a finding, with the example that would fail. Other specs are written to the threshold the change needs, not exhaustively, so a guard with no example of its own is not a finding by itself.

## Scoring

A scenario is a finding once it has run: the example under `tmp/review/` failing as the scenario says, on data the product allows (`references/confidence.md`). It then scores at least 70, even when it needs an edge case to bite, and the deflation drops it only when the example builds a state no path writes, not because the scenario is uncommon. Traced by reading and not run, it stays at 25. Races between two processes, deploy windows and inputs no caller sends stay below 70 unless the code itself makes them likely.
