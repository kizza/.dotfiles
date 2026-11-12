---
summary: The intent lens — what the author is going for, read and written down before any line is judged.
read_when:
  - Always, before choosing the other lenses
---

# Intent

A review serves the change the author is making, not the change the reviewer would have made. So before any
other lens, read for what they are going for and write it down. That reading is the frame every other lens
reads through, and it opens the report: a reader who sees only the findings has no way to tell an oversight
from a decision.

## Sources

Read, in this order, and say which you used: the pull request description and its thread, the linked card or
issue, the commit bodies, the code. Where the author said nothing, infer it and mark it as inferred. An
inference about intent is a question for the author, never a finding against them.

## The reading

Five short parts. A line or two each, in the author's own terms where they gave them.

1. **Outcome.** What is true once this merges that is not true now. Not what the diff does; what it is for.

2. **Where it sits.** One of:
   - a complete change;
   - a step towards a larger outcome — name the outcome, and what is deliberately left for a later step;
   - a temporary measure — name what it holds in place, and what the author says replaces it.

   A consideration the author has named as known, deferred or out of scope is known. It is not a finding,
   however much a lens would otherwise have to say about it.

3. **Decisions.** The choices this branch makes that could have gone another way: a name, a home for the
   code, a shape (a concern, a service, a column on the model), an ordering, a boundary, what is validated
   and where. Say what each decided and, where the author said so, why. These are what the review can
   refine; they are not what it re-litigates.

4. **Concepts introduced.** Every new noun the codebase gains: a model, a column, a concern, a method on a
   public surface, a scope, a term in copy or in a comment. For each, what it means here and which existing
   concept it sits beside. The alignment lens picks these up; this is where they are listed.

5. **Assumptions.** What the change takes as true about the rest of the codebase: that a value is always
   present, that one record has one source, that a scheme is the client's, that a tenant is set. The
   guarantees and alignment lenses test these; this is where they are named.

## How the other lenses use it

A finding is one of three things, and the reading decides which:

- **An oversight** — something the outcome needs that the code does not do, or does differently from what
  the author described without saying so.
- **A risk** — something the change exposes that the reading does not acknowledge. A risk the author has
  already named is not a risk; it is a decision.
- **A refinement** — a decision that could be made better than it was, offered as "have you considered",
  with what it would buy. The author's shape stands unless they take it.

Anything that is none of these is not a finding.

## Do not

- Grade the change against an ideal end state. A step towards it is judged as a step.
- Mark a temporary measure as incomplete. It is complete when it holds what it was meant to hold.
- Reconstruct the intent from the diff and then check the diff against it. The reading comes from what the
  author wrote; where they wrote nothing, say so and ask.
- Spend the reading narrating the diff. The diff is below it; the reading is what the diff is for.
