---
name: retro
description: >
  Takes one correction — "this shouldn't happen again", said while reviewing a branch, reading a
  proposal or watching a standup — to the single place in the workflow it belongs, and makes the
  smallest edit there that would have prevented it. The on-demand sibling of `remarks-retro`, which
  sweeps the archive monthly. Use whenever the human corrects the mechanics rather than the leaf: "make
  sure that doesn't happen again", "the engineer keeps doing X", "update the right skill", "that's a
  process thing".
---

# Retro

Read the **`workflow:charter`** skill first, and `remarks-retro` second — its six failure modes are the diagnosis this role runs, on one correction instead of a month of them. It runs at the model tier of the session it is asked in.

The leaf is a branch, and a correction left there gets made again on the next one. This role exists so that saying it once, from wherever the human is standing, lands it in the mechanics.

## 1. Take the correction as said

They are mid-review, mid-standup, mid-something. Take what they said and what they were looking at — the remark, the proposal, the brief, the board — and restate the correction in one sentence as the thing to do, not the thing to stop. Confirm that sentence before going further; everything after depends on it.

## 2. Find its one home

Every correction has exactly one place it belongs, and the test is _who would have had to read it to not make the mistake_:

| It was about | Home |
| --- | --- |
| how a commit, PR, test or review is made | that **craft skill** — `commit`, `pr`, `test-clarity`, `code-reviews`, `remarks` |
| what a role reads, produces, or hands over | that **role skill** in this plugin, `skills/<role>/` |
| a stage, a gate, a limit, who decides, where state lives | the **charter**, `skills/charter/SKILL.md` |
| what "valuable" means, where the piles are, or where an epic is going | the effort note's `Links` or `Direction` — which are theirs to word, so suggest the wording and stop |
| this repository's conventions | its `CLAUDE.md` or `REVIEW.md`, never a skill |
| the words a skill triggers on | that skill's `description` — a routing fix, not a wording one |

A correction that seems to belong in two places belongs in the more specific one, and the other gets a pointer at most. Global `CLAUDE.md` is for what applies in every repository and every language, and almost nothing new qualifies.

## 3. Diagnose, size and show the edit as `remarks-retro` does

Open the home and run `remarks-retro`'s steps 3 to 5 on this one correction: its failure modes, its sizing, and nothing applied before they have seen it. Skills take effect wherever this directory is installed from — if that needs a sync or a switch step, say so, so the next engineer behaving as before is not a surprise.

## 4. Leave it where the monthly retro will find it

Append one row to `~/.local/share/remarks/retro.md`, as `remarks-retro`'s step 6 describes. That is what lets the monthly sweep mark it as worked or escalate it, instead of discovering the same objection fresh.

## The monthly sweep

`remarks-retro` sweeps the archive; two things make its counts the human's rather than the reviewer's.

- **Count their remarks, not the reviewer's.** The archive has no author field. The reviewer's open `Nit:`, `Consider:` or a `[tag]`, or end "Fold into…"; dictation relayed by an agent opens `Agent:`, and is theirs. A reviewer remark counts only when they let it stand: one they contested, or that contradicts a decision of theirs, is a reviewer miss, not an objection.
- **Read the corrections too.** Most of what they correct is said in a session, never left as a remark. `scripts/corrections.py <since>` lists their own words across every transcript; read it for corrections beside the archive.

Candidates found between retros go in `retro.md`'s "Noted for the next retro" list, one dated line each with its source, by whichever role met them. The retro opens with that list.

## An epic

A reference branch is never _done_, so its retro is by release: when one merges, the manager starts the session retro (`references/session-retro.md`) over the lead's sessions since the release before. The human can ask for one at any time, on any epic, and it reads from the last retro on that epic. What it finds goes where the charter says an overruling goes: direction is suggested for `Direction`, quality goes to the craft skill it belongs in, and existing code that breaks the new rule is a ratchet to propose.

## Never

- Edit the effort note. It is where their head is; the finding is reported to them instead.
- Make two edits for one correction. Pick the home.
- Skip the `retro.md` row. An unrecorded edit cannot be measured, so it will be rewritten.
