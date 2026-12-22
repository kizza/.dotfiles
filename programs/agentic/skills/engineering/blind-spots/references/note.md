# The note

One note, `Blind spots.md`, in the effort's own folder beside its other topic notes, written through the `obsidian` skill: one write per iteration, `tags: [agent]` in its frontmatter, wikilinks to the effort and to the plan rather than restating them, nothing in it that would need redacting before a public paste. It is the whole of this skill's state, so an iteration that loses its session loses nothing.

The top half is the handover and is kept short enough to read every iteration; the bottom half is the log and is searched, not reread.

```markdown
---
tags: [agent]
---
Back to [[<Effort>]]. What already works that the reference branch has not accounted for — explored one hypothesis at a time, with the experiments and findings below.

## Context
- Reference branch: `<branch>` in `<worktree>` · target `<sha>` · baseline `<ref>` at `<sha>`, because <why this baseline>
- Brief: [[<plan note>]] · <cards or docs the plan links>
- Experiment worktree: `<path>`, isolated · reproductions under `<directory>`
- Reference data: <how it is reached, no secrets> · schema at <migration or sha>
- Mode: single | loop · last iteration <date>

## Understanding
- <a changed interface or relationship, and what the reference branch now assumes of it>
- <a preserved contract the plan states, or an intentional change>
- <an expectation inferred from a consumer — labelled inferred until a run confirms it>

## Explored
- <consumer or workflow> — E003 — preserved for <scenario>
- <consumer or workflow> — E004 — needs revalidation since `<sha>`

## Avenues
1. <the next investigation, with the evidence for it and why it beats the rest>
2. <the one after>

## Status
active | dormant since <date>, resume when <trigger> | blocked: <what, and what would unblock it>

## Experiments

| ID | Date | Target | Hypothesis and evidence | Outcome | Finding |
| --- | --- | --- | --- | --- | --- |
| E001 | <date> | `<sha>` | <consumer> may lose <context>; <caller> exists, <n>% of <records> have the shape | Regression | F001 |
| E002 | <date> | `<sha>` | <consumer> may assume <old cardinality> | Preserved for <scenario> | — |

## Findings

### F001 — <what is at risk, as a label>
- Status: regression | suspected regression | contract question | pre-existing | resolved at `<sha>`
- Evidence: E001; target `<sha>`; baseline `<sha>` or not tested
- Usage: <the legitimate existing workflow, and how it is known to be used>
- Blind spot: <what the reference branch overlooked, and the line or commit where>
- Expected: <outcome, and on whose authority>
- Observed: <outcome>
- Impact: <the business consequence, and prevalence if the data says>
- Reproduction: `<spec path>` at `<sha>` · `<command>`, then the spec's full text in a code block
```

Rules that keep it useful:

- **`Understanding` separates what is confirmed from what is inferred**, and an inspected area from a scenario a run has validated.
- **`Explored` is the index of what need not be done again.** An area is revisited only when new evidence or a commit that reaches it says the earlier conclusion no longer stands.
- **`Experiments` is append-only.** Stable sequential IDs; a changed target gets a new row that cites the old one, never a rewritten outcome. An interrupted experiment is recorded as incomplete and resumed or abandoned explicitly next time. A run that did not happen is never recorded as passed.
- **A finding is updated, not duplicated.** Revalidation after the reference branch moves records the new sha against the same ID; `resolved` is written only after a run shows it, and the original evidence stays. Impact is stated plainly; there are no severity labels to inflate.
- **The effort note is not written.** The epic's lead is its one agent writer, and reads this note for findings; nothing is copied into the hub.
