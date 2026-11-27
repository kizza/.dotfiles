---
summary: The alignment lens — whether the concepts, types and assumptions the change introduces line up with what the codebase already has.
read_when:
  - Running the alignment lens
---

# Alignment

Every change adds to a codebase that already has a way of doing most things. This lens takes each concept,
type and assumption the intent reading listed and finds its nearest existing neighbour: the scope, model,
column or method that already does this job, or the sibling that already answers this question. Then it
asks whether the two line up. Where they do not, the next reader meets two ways of saying one thing, or one
way of saying two things, and has to work out which is which.

This is the lens a diff cannot run. The neighbour is never in the hunk. Search for the shape of what was
written, not its words: an existing scope with the same predicate, a value object with the same fields, a
sibling column with the same role on another model.

## Concept parity

- A new concept that an existing one already covers under another name. "We have a helper for that" is the
  highest-value review comment there is, and it is invisible from the diff by construction. Point at the
  existing one by `file:line`.
- One name with two meanings on the same path: an `invoiced?` that counts drafts beside an `invoiced?` that
  counts published lines, and a caller that reads one meaning while the other applies.
- One name for several different sets across the branch — the concern, the argument, the instance variable
  and the reader all called the same thing, each holding a different kind of object. A reader who meets the
  name cannot tell which set they have.
- A term a mount's `CONTEXT.md` or glossary says to avoid, or a term used for something the glossary already
  names differently.

## Type and shape parity

- A sibling that does the same job with a different type: `Date` beside `Time`, an id beside a record, a
  `decimal` of one scale beside another, a string beside an enum.
- A nullable column whose siblings are `NOT NULL`, or the reverse, with nothing saying why this one differs.
- A collection returned as an array where its siblings return relations, or the reverse.
- A new column, argument or return whose unit, precision or zone differs from the one it will be compared to.

## Assumption parity

- The change assumes something its neighbours do not: that the record has one source, that a visit's scheme
  is its client's, that a tenant is set, that a value is present. Name the neighbour that makes the other
  assumption, because one of them is now wrong.
- Two sources of one model that behave differently through the same path: one `dependent: :destroy`, the
  other left to the database's cascade; one validated, the other not; one translated, the other a literal.
- A rule enforced in one place and assumed in another, with the new code on the assuming side.

## Pattern parity

- A shape the codebase already has a convention for, done another way here: a literal error message beside
  locale keys, a bespoke query beside the query class that holds its siblings, a join table without the
  model its siblings have.
- A deviation from a pattern the same file or module establishes. Cite the line that establishes it.
- A method added to a shared model to serve another model's need, with fewer than three callers outside
  it. The work belongs with the model that asks, such as a concern on the association. A method named for
  its host rather than for the argument it takes (`<host>_*_for(x)`) is the same smell.

## Method

For each item in the intent reading's *Concepts introduced* and *Assumptions*:

1. Find the nearest neighbour. Grep for the predicate, the column role, the method shape, the sibling model.
2. Put the two side by side and say whether they agree: in name, in type, in nullability, in what they
   assume.
3. If they disagree, say which one is the convention. The finding names the neighbour by `file:line`, says
   what differs, and says which way to align; whether to align is the author's call.

## Do not flag

- A departure the author named in the intent reading. A deliberate break from the pattern, with its reason
  written down, is a decision.
- A neighbour that is itself the outlier. Two files doing it one way and twenty doing it another means the
  convention is the twenty; align the finding to that, not to the nearest file.
- Parity with code the branch, or a named later step, removes.
- A concept with no neighbour. New ground is new ground; say so in a line and move on.

## Severity

- **Major** — one name with two meanings on a path where callers read the wrong one, or an assumption
  that contradicts a neighbour's on data the product already allows.
- **Minor** — a concept duplicating an existing one, or a type, nullability or pattern that differs from
  its siblings with nothing saying why. Worth a remark, because the next reader pays for it.
- **Refinement** — a name or shape that would read better aligned, where nothing is wrong. Offered as
  "have you considered", with what the alignment buys.
