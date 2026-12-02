---
name: commit
description: >
  Turn a working tree into a clean commit history by grouping related changes into logical,
  reviewable commits and generating commit messages that explain why each commit exists.
---

Review the uncommitted changes, determine how they naturally group into a set of reviewable commits, then make those commits.

# Guidelines:

- Group changes by intent, not by file.
- Build towards a change, introducing elements or foundations, before their use
- A new method lands in the commit with its first caller. A commit that adds a method nothing calls yet asks the reader to trust its use; folded together, the caller shows what it is for.
- Rename or remove as a clean commit _before_ a refactor for clarity
- A commit whose subject names a refactor, an extraction, a rename or a removal changes no behaviour. Diff it against its parent and ask what a caller gets differently; a behaviour change found inside it moves to a commit of its own, before or after, named for what it changes. Only then the fewest commits.

  ```
  # Don't
  Extract price validation into Priceable      # and makes Refund priceable in the same diff

  # Do
  Extract price validation into Priceable      # Order and Subscription pass the same specs as before
  Allow Refund to validate its price
  ```

- Do not create commits for incidental fixes made while developing the branch (typos, formatting, small corrections).
- Create separate commits when a change solves a different problem, represents an important design decision, or would reasonably be reverted independently.

* Specs covering a change MUST always be within the commit that they are covering, they are a coherent and logic change.
* Before committing, any test file in the tree gets a `test-clarity` read — each example judgeable from one screen, preconditions stated rather than produced, no helper for a single call site. Fold the cleanup into the commit that owns the test, never a follow-up.

- Each commit should be understandable in isolation and answer:
  - What changed?
  - Why did it change?

## Commit messages

Read `references/commit-messages.md` before writing any message — it owns the subject and body rules: the 50-column label naming the operation, the artefact spelled as the code spells it, the 72-column body that only appears when it earns one.

Before committing, briefly explain the proposed commit plan and why the chosen boundaries exist.

## Output

A set of commits that are ready to be pushed to the remote repository, each with a clear message and a well-defined scope.
