---
summary: The session retro — a read-only agent the manager starts when a slice or a review reaches done, or a release merges, reading the whole session against its outcome to find the loops a skill edit would remove.
read_when:
  - A slice or a review window reaches done
  - A release from an epic's reference branch merges
  - The human asks for a retro of a session, a slice or a pull request
---

# Session retro

A correction says what went wrong once. A session says how many rounds it took to get there, and which of them a rule already written down should have saved. The manager starts this, read-only and at the craft model tier, when a slice or a review reaches _done_ or a release merges; its proposals go to the human as diffs, one at a time, like any other retro edit.

An epic's lead is restarted often, so its retro reads every transcript under the reference worktree's project directory written since the release before merged, or since the last retro on that epic, not one session. It leaves the builders' work alone: the remarks left on tasks are already in the remarks archive, which `remarks-retro` reads monthly.

## Inputs, in order of value

1. `BRIEF.md`'s log, when there is one. It is already a dated timeline of every loop.
2. The transcript, under `~/.claude/projects/<worktree path, slashes as dashes>/*.jsonl`. It is large: never read it whole. Digest it first, then search it:
   - `python3 -I scripts/digest.py <jsonl> > digest.md`: one timeline of human turns (in full), peer messages, skill loads, forks, compactions and push, rebase and PR events, with per-day time and tokens
   - `scripts/grep.py <jsonl> <regex>`: text, tool calls and results, with timestamps
   - `scripts/toolres.py <jsonl> <from> <to> <cmd-regex>`: the output of matching commands, such as `remarks list`, which is the only record of remarks once they are resolved
   - `scripts/atext.py <jsonl> <from> <to>`: the assistant's reports in a window
3. `gh pr view <n> --json commits,reviews,comments` and the GraphQL `userContentEdits` of each PR.
4. The role skills, the craft skills, both `CLAUDE.md` files and the memory index, read against each correction.

## The prompt

> Run a session retro on `<worktree or pull request>`. Read only: edit nothing, message no one. Produce, at `~/.local/share/workflow-retro/session-retro-<slug>.md`:
>
> 1. a timeline with each loop marked (reviewer pass, human correction, Copilot round, rebase, split, description rewrite) and, for each, its trigger, what changed and the earliest point the information existed;
> 2. a corrections table: the correction, where it was already written (if anywhere), where it belongs;
> 3. wasted motion, including compactions that lost a rule or an edit;
> 4. what was lost or duplicated between manager, engineer and reviewer;
> 5. the smallest edits as unified diffs, not applied, each tied to the loops it removes, and which first.
>
> Return 8 lines: loops counted, the top three avoidable, the first edit.

## Copilot as a regression check

A Copilot finding on the human's own pull request that the reviewer did not raise is a miss, not input. The session retro says which lens should have caught it, and adds it as a fixture to the review eval in `~/.local/share/workflow-retro/eval/` (`fixtures.json`: the pull request, the commit Copilot reviewed, the finding as expected), so the next edit to the review skills is measured against it.
