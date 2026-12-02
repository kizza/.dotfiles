# Workflow

A small team of Claude roles that takes work from a pile to a pull request, with you deciding only two things: **which slice to pick up**, and **when a pull request is ready for review**. Everything between those runs on its own, and keeps running once colleagues start commenting.

The roles are skills, not agents. Each is a lens over the craft skills that already exist — `commit`, `pr`, `test-clarity`, `code-reviews`, `remarks`, `triage`, `worktrees` — saying who reads what, what they produce, and who they hand to. `skills/charter/` is the charter they all read first.

It is packaged as a Claude Code plugin, so the skills are `workflow:manager`, `workflow:product` and so on — loaded from this directory through `CLAUDE_CODE_PLUGIN_DIRS`, or installed from a marketplace.

## The team

| Role | Runs as | Job |
| --- | --- | --- |
| **manager** | one long-lived named session, wherever you keep it, woken by `workflow-state` when something moved | the standup: reads the world the watcher gathered, moves what is in flight, keeps three slots, tells you what needs you |
| **product** | a read-only subagent the manager forks when a slot is free | reads the piles and proposes three slices that are almost no-brainers |
| **engineer** | one session per slice, in its own worktree and tmux window; or the session in an arc's worktree | brief → build → commits → ready → remarks addressed → draft → every round of feedback answered |
| **reviewer** | a read-only subagent the manager forks when an engineer says ready; or a session per pull request you are asked to review, in the `Review` tmux session | reviews the team's branch against its brief and your own past remarks, as remarks, at most two passes; reviews a teammate's PR as a briefing you read in its window |
| **retro** | on demand, from any session | takes one "this shouldn't happen again" to the one skill it belongs in |

Each is usable alone. `/workflow:engineer` on a card is today's "spin up a worktree and go"; `/workflow:product` is "what should I pick up next?"; `/workflow:retro` is "update the right skill".

## The flow

```
                 pile(s)                 the effort note names them
                   │
            product proposes 3           → vault, Working notes
                   │
   ┌─── you pick one ────────┐            gate 1
   ▼                        │
in flight                   │            worktree + BRIEF.md + engineer window
   │  engineer builds       │
   │  reviewer passes (≤2)  │
   │  "ready for you"       │
   │  you: push ────────────│            draft PR opens; CI runs; the engineer pushes from here on
   │  you leave remarks ──→ │            engineer addresses, pushes
   ▼                        │
   you: ready for review ───┘            gate 2
   ▼
in review                                colleagues and Copilot comment in rounds
   │  each round ──→ engineer judges each comment, fixes what is right, rebases, pushes,
   │                 drafts a reply to every one for you to submit
   ▼
done                                     outcome line written beside the proposal
```

Three in flight at most. The stage says whose hands a slice is in, and that is all the board needs.

An **arc** is the exception the charter makes for a destination months out: one evergreen branch in one worktree, never in review and never done, taking no slot, owned by whichever session sits in its worktree. Pull requests are **cuts** from it: branches pushed from that same worktree, marked off on the arc by `PR [tier]` commits, with no worktree, brief or engineer of their own. Everything about a cut, remarks and comments alike, goes back to the arc's session, so every fix lives in the whole rather than in a slice of it. When a cut merges, the arc rebases over main and the next cut is the bottom of the stack.

## Starting it

```bash
claude --name manager '/workflow:manager <Effort>'
```

That is all: the `workflow-state` watcher (the manager skill's `scripts/state.py`, a launchd timer) re-reads the world every five minutes and messages the manager only when something moved, so a quiet day starts no Claude at all. `workflow-state status` shows what it last saw.

`<Effort>` names the **effort note** the workflow runs under — `Effort*/<Effort>.md` in the vault: the workflow's own note, `Workflow`, whose `Links` name the tracker project the piles come from and the initiatives' notes behind them. One note, one manager. The manager opens each engineer in its own `Agentic` window, in the worktree, and paddck's sidebar shows them all.

It also watches for pull requests you have been asked to review by name — a request to a team you belong to is left alone. Each one with no window yet gets a window named for its title in a `Review` session, in a worktree of that branch, with a reviewer reading it (`workflow-review`, the manager skill's `scripts/review.sh`). By the time you look, the briefing is waiting, already argued down by an adversarial second pass to what is worth raising: what it does, the risks that survived, the questions to ask, the comments worth posting, and a line for each finding dropped. Nothing is posted; you do that.

Comments on your own pull requests — Copilot's, a colleague's — go to whichever session sits in that branch's worktree, whether this workflow started it or you did. The engineer judges each one, changes what a right one asks, the reviewer takes one more pass, the branch is rebased and pushed, and a reply to every comment waits in a pending review for you to finish and submit.

## Where things are

|  |  |
| --- | --- |
| the piles, and what "valuable" means this month | the effort note's `Links` and `Mental model` — **yours to write** |
| proposals (declined ones struck through with your reason), picks, outcomes, standup boards | the effort note's `Working notes`, appended by the manager |
| a slice's goal, scope, shape, log | `BRIEF.md` at the worktree root, outside git |
| a slice's stage | a paddck annotation on the worktree path |
| review findings | remarks in the worktree |
| pull requests you were asked to review | one window each, named for its title, in the `Review` tmux session, the briefing in the window |
| replies to comments on your pull requests | the engineer's window, one per comment, after it has pushed |
| corrections to the mechanics | the skill they belong in, logged in `~/.local/share/remarks/retro.md` |

The manager remembers nothing between ticks on purpose. Kill it and start it again; the vault, paddck and the watcher's `state.json` are the state.

## Intervening

- **In a branch:** switch to the engineer's window, or go into the worktree, review the commits, leave remarks, and say "address them". Your own edits to the branch are treated as the baseline.
- **In a review:** go to its window and ask for more — "look harder at the migration" — then post what you agree with. Close the window when you are done; the manager only reports it stale.
- **In a proposal:** decline with a reason. It is struck through, and product reads the reason next time.
- **In the mechanics:** `/workflow:retro "the engineer keeps …"` from wherever you are. It finds the one home, shows the diff, applies on your yes, and leaves a row the monthly `remarks-retro` can mark.

## What it leans on

Craft skills: `commit`, `pr`, `test-clarity`, `code-reviews`, `remarks`, `remarks-retro`, `triage`, `worktrees`, `worktree-isolation`, `obsidian`, `run`, `cherry-rebase`, and whichever skill owns the tracker (`basecamp` here). Tools: tmux, `gh`, the `remarks` CLI and its archive, paddck for the sidebar and annotations, an Obsidian vault with `Effort*/` notes. Swap any of them for your own equivalent; the charter names what each is for, not how it is built.

## Measuring product

Every slice that reaches _done_ gets an outcome line beside the proposal that promised it: commits landed against commits shaped, review passes, whether it widened, days in flight. Product reads those before proposing again. A proposal that was a no-brainer lands as shaped in one pass; one that was not shows up here, and that is what the monthly retro reads.
