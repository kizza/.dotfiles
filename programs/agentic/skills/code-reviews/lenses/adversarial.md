---
summary: The adversarial lens — assume the change is wrong outside its own lines, and prove it by running it.
read_when:
  - Running the adversarial lens
---

# Adversarial

Every other lens reads the diff and asks whether its lines are right. This one assumes they are, and asks
what they **displace**: the method they replace without saying so, the value whose type changed under its
callers, the write that now happens on a read, the outcome nobody exercised. The lines look correct, and the
damage happens somewhere the diff does not show.

The posture is opposition. Take each new declaration as guilty and try to make it misbehave. Two values that
agree in every fixture are the first thing to pull apart. A finding here is one you have **made happen**, not
one you suspect.

## Shadowing and resolution

Declarations that win silently, because Ruby and Rails resolve names by order and nesting, not intent.

- A `delegate`, `def`, `alias` or `attr_*` that redefines a reader something above it already generated:
  `belongs_to`, `has_one`, a column attribute, an `enum`, a `scope`, a concern's method. The last definition
  wins, and the association's own reader is gone.
- A concern or module included whose methods replace the class's own, or the reverse, so behaviour depends
  on the order of `include` lines.
- A local variable or block parameter that shadows a method of the same name. Bare `funding_scheme` then
  means the local, and the method is never called.
- A constant resolved through new lexical nesting to a sibling rather than the top-level one it used to
  reach. See `CLAUDE.md` on `::` qualification.
- A `scope`, class method or `attribute` named like a column or an existing method.

For each one, list every caller of the name and check which definition each now gets.

## Data types and shape

What comes back has changed, and the callers were not walked.

- `nil` where a value always came back, or a value where callers checked for `nil`.
- A relation where an array came back, or the reverse. Laziness, `count` versus `size`, and chaining all
  change with it.
- A record where an id came back, or an id where a record did. A `BigDecimal` that became a `Float`, an
  `Integer` that became a `String`, a `Symbol` that became a `String`.
- A reader that returned the receiver's own value and now returns a value derived from somewhere else:
  a parent's, a default's, a cached copy's. The two agree until the data lets them differ.

## Side effects

Work a caller does not expect from the call it makes.

- A reader that now queries, writes, memoises or enqueues work.
- A callback added or reordered, or a `touch`, `dependent:` or `counter_cache` that now fires from a new path.
- An argument mutated in place: a hash merged with `!`, an array appended to, a default argument that is a
  shared literal.
- Memoisation that survives a `reload` or an assignment it should not, or that caches the first answer
  for a receiver whose inputs change.
- A global changed: `Current`, a class-level setting, `ENV`, `I18n.locale`, `Time.zone`. These are not
  restored on every path out.

## Transitions and write paths

A guard is only as good as the paths that reach it.

- For each guard, validation or derived value the change adds, list every write that reaches the state:
  `<assoc>_ids=`, `<<`, `delete` (no destroy callbacks) against `destroy`, the join model directly, a form
  with its own checks, and `valid?` on its own (an `_ids=` on a persisted record saves at once).
- On reassignment, check the guard against the owner it leaves (`*_in_database`), not only the new one.
- Walk create, move, remove the last child, cancel and reopen. What does the other side still hold?
- Aggregate over a mixed collection, where some elements take each branch, and check the total.

## Untested outcomes

The specs pass. The question is what they never asked.

- For every changed public method, list its callers and find the spec that observes each caller's
  outcome. A caller with no spec is a finding only if the change can alter what it gets.
- A spec whose fixtures make two values coincide, such as the visit's scheme and the client's scheme, or
  the period start and the billing date. The branch where they differ is untested.
- A spec that asserts a stub was called rather than the outcome the real collaborator produces.
- A changed branch, guard or default with no example that takes it.

## Prove it

Reading suggests the finding. Running it proves the finding. Where reading leaves it open, make it happen
in the test environment, without touching the branch:

```bash
# A throwaway probe, under the gitignored tmp/, deleted afterwards
direnv exec . bin/rails runner -e test tmp/adversarial_probe.rb
direnv exec . bin/rspec tmp/adversarial_probe_spec.rb
```

Build the case where the values diverge, call the public interface, and print what came back. The remark
then says what you ran and what it returned, as a fact rather than a suspicion. Delete the probe when done.
Never write the probe into `spec/` or `app/`. A probe that needs a migration or a seed you do not have is
reported as unproven, with what would prove it.

## Do not flag

- Shadowing that the change intends and that every caller is better for. Say so in a line and move on.
- A type or shape change no caller can observe.
- Side effects the method's name already promises: `save`, `sync!`, `enqueue_*`.
- An untested caller the change cannot reach.
- Anything you could not make happen and cannot point to a concrete path for. That is a question for the
  author, not a remark.

## Severity

- **Critical**: a reader now returns another record's data, or a write happens on a read, where money,
  funding or a claim depends on it.
- **Major**: proven divergence under data the product already allows or is about to allow.
- **Minor**: displacement that is harmless today because every value still coincides. Worth a remark, since
  the next change is what separates them.
