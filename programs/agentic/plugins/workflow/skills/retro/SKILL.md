---
name: retro
description: >
  The retro for this workflow. Runs `remarks-retro` over the remarks since the last one and adds what is
  the workflow's own: agent memory, what the human said that nobody recorded, the comments on their pull
  requests, and where a change goes. Also takes one steer to its home when they ask for the edit now.
  Use on "run a retro", "what do the remarks say", "make sure that doesn't happen again", "the engineer
  keeps doing X", "update the right skill", "that's a process thing".
---

# Retro

Read the **`workflow:charter`** skill first, then **`remarks-retro`**. That skill is the method: read the remarks, group them, propose the least change, show the diff, log it. This one adds only what belongs to this workflow, and runs at the model tier of the session it is asked in.

A steer is the human correcting, qualifying or redirecting an agent. Whoever they were talking to recorded it as their remark, so the evidence is written before a retro starts. One remark is evidence, not a rule.

## A retro

Run `remarks-retro` over everything since the last section of `~/.local/share/remarks/retro.md`, with three more sources beside the archive:

- **Memory.** Read each memory added or changed in the period, whatever its type: most began as a steer. A group's diff includes any memory its change makes redundant. A memory no change covers is left alone.
- **What they said that nobody recorded.** `python3 -I scripts/corrections.py <since>` lists their own words across every transcript. Read it against the archive, list the steers that have no remark, and count them into the groups.
- **Comments on their pull requests.** `python3 -I scripts/github_comments.py <since>` prints them in the shape of a remark, from every GitHub author. They are read from GitHub and stored nowhere.

Guidance is `AGENTS.md`, every skill and memory together. A retro must not leave that total longer; if it has to, say so at the top.

What the retro itself leaves open goes in `retro.md`'s "Noted for the next retro" list, and the next one opens with it.

## Where a change goes

| The steer is about | Home |
| --- | --- |
| one initiative | that epic's decisions, through its lead |
| a business rule or invariant | a test, else that repository's `CONTEXT.md` |
| engineering taste everywhere | `AGENTS.md`, or the craft skill it belongs to |
| how a role works | that role's own `SKILL.md`; a stage, a gate or a limit is the charter's |
| the words a skill triggers on | that skill's `description` |

A change that seems to belong in two homes goes in the more specific one. `Direction` and the rest of the effort note are theirs to word: suggest the wording and stop. Skills take effect wherever this directory is installed from; if that needs a sync or a switch, say so.

## One steer, now

"This shouldn't happen again" waits for the next retro, unless they ask for the edit or it is a business rule or invariant. Then restate it in one sentence as the thing to do, confirm that sentence, find its home above, and show one diff as `remarks-retro` does, with what it displaces and its row in `retro.md`.

## An epic

A reference branch is never _done_, so its retro is by release: when one merges, the manager starts the session retro (`references/session-retro.md`) over the lead's sessions since the release before. The human can ask for one at any time, on any epic, and it reads from the last retro on that epic. What it finds goes to the homes above.

## Never

- Edit the effort note. It is where their head is; the finding is reported to them instead.
- Make two edits for one group. Pick the home.
- Skip the `retro.md` row. An unrecorded edit cannot be marked, so it will be rewritten.
