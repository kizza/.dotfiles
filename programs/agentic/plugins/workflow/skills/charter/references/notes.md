# The notes

The shapes of what the roles write down: a brief, the manager's `Working notes`, and an epic's notes. Read when writing one. The vault is read and written through the **`obsidian`** skill.

## The brief

`BRIEF.md` at the worktree root, kept out of git through `.git/info/exclude`. The manager writes a slice's from product's proposal; a lead writes a task's.

```markdown
# <slice or task, as a label>

Source: <card url, note, remark, or "follow-up to PR #n">
Branch: <area/kebab-description>
Base: <main, or the reference branch and the sha it was branched from>

## Goal
One paragraph: what ships, and why it is valuable on its own.

## Slice
What is in. What is explicitly out, so the engineer does not eat more of the elephant than this.

## Shape
The files and areas it touches, and the commits as they are expected to fall — so that the history is
obvious before the work starts. A shape that cannot be written here is not yet a slice.

## Decisions
For a task only: each decision the work rests on, quoted in full with its ID, so the builder never opens
the epic's notes.

## Done when
Tests, screenshots if there is UI, the pull request description. Anything the work specifically needs.

## Log
- <date> manager: brief written, engineer started
- <date> engineer: …
```

A task's brief keeps the heading `Slice` for what is in and out. Its log also records the builder it was given to, so remarks can go back to the same one.

## The manager's `Working notes`

One workflow runs under one effort note, `Workflow`, given when the manager is started. The manager appends to its `Working notes`, all dated:

```markdown
- <date> proposed #agent
    - Export filter remembers its last values — card …; shape: 2 commits; touches `reports/exports`
    - ~~Retry on stale cache — card …~~ declined: already half-done on #412
    - Empty state for archived accounts — card …
- <date> picked: Export filter → `reports/export-filter-remembers-values`
- <date> outcome: Export filter — 3 commits (shaped 2), 1 review pass, widened: no, 2 days
- <date> release reader: <epic> at `<sha>` — proposed 1, lead agreed
- <date> standup — <the board>
```

## An epic's notes

An epic's understanding lives in its effort note and two topic notes in the effort's own folder. The lead is the only agent that writes any of them.

```
<Epic>.md            the hub
Decisions.md         what is decided, as it stands now
Decisions log.md     every decision, in the order it was made
```

Link to the topic notes with the folder in the link, `[[<Epic>/Decisions]]`: every epic has notes of these names.

### The hub

The effort note, with the headings the `obsidian` skill gives it. `Links` and `Direction` are the human's: `Direction` says where the epic is going, and is the limit of what the lead decides alone. Under `Links`, a **documentation links** list has the outward documents the epic relates to, each with the permission the human has given for it, once they have given one. The `Decisions` heading only links to the two topic notes. The lead writes `Open questions` and `Working notes`.

```markdown
## Open questions
- Q007 <question> · recommend: <answer> · needs: human | architect | lead
- ~~Q004 <question>~~ answered: D012
```

A question keeps its ID for good. Answered, it is struck out with the decision that answered it. A release the lead refused is a question too: the reason it is not ready, so the same release is not proposed again. Such a one often waits on more work and on nobody's answer, which is `needs: lead`.

### `Decisions log.md`

The ledger. Lines are only ever added, newest last, and never edited. A change of mind is a new line.

```markdown
- <date> D014 <decision>, because <reason> · easy | hard | permanent
- <date> D021 <decision>, because <reason> · hard · architect: agreed · supersedes D014
```

The grade says how hard the decision is to undo: `easy`, `hard`, or `permanent` once shipped — it destroys data or breaks an outside contract. `architect: agreed` or `architect: disputed, see Q009` is added when the architect was consulted.

### `Decisions.md`

The position: what is decided as things stand now, in the present tense, rewritten in place, with no history. Each statement cites the log lines behind it.

```markdown
- Refunds round half-even, to the cent (D021).
- A refund's net amount is stored, not derived on read (D009, D015).
```

The two notes check each other. Every decision that has not been superseded is cited somewhere in `Decisions.md`; a statement there with no ID is an assumption nobody decided, and becomes an open question. The lead writes both in the same pass as the decision is made. A restarted lead, the architect and the release reader read `Decisions.md`; the log is for IDs, grades and reasons.

## The shared architecture note

One effort note for what crosses epics, in the same shape, written only by the architect. A lead cites it from `Decisions.md` where an epic rests on it.

## `Blind spots.md`

Written only by the `blind-spots` skill, in the effort's folder. The lead reads it; nothing is copied into the hub.
