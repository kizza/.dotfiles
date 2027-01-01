# Workflow

A team of roles that moves work from a pile to main. You set direction and quality; the team keeps going without waiting on you. The rules live in `skills/charter/`, which every role reads first. This page is the map.

The roles are skills, not agents: lenses over the craft skills (`commit`, `pr`, `test-clarity`, `code-reviews`, `remarks`, `triage`, `worktrees`). Packaged as a Claude Code plugin, so each is `/workflow:<role>`, loaded through `CLAUDE_CODE_PLUGIN_DIRS`. Each is usable alone.

## 👥 Roles

| | Role | Runs as | Model tier | Does |
| --- | --- | --- | --- | --- |
| 🏢 | **manager** | one long-lived session, woken by `workflow-state` | coordination | keeps the board and limits, routes what arrives from GitHub, tells you what needs you |
| 💡 | **product** | subagent of the manager | craft | proposes three slices from the piles |
| 🔨 | **engineer** | a session per slice, own worktree and window | craft | brief → commits → pull request → every round of feedback |
| 🔍 | **reviewer** | subagent of the manager or a lead; or a session per PR you're asked to review | craft | remarks against the brief, ≤2 passes; a briefing on a teammate's PR |
| 🧭 | **lead** | a session you start in an epic's reference worktree | judgement | decides, briefs tasks, lands them, records decisions. Never builds |
| 🧱 | **builder** | subagent of a lead, own worktree | craft | one task from its brief, then returns |
| 🏛️ | **architect** | one session, across epics | judgement | a position, its reasons and the strongest objection on anything hard to undo |
| 📦 | **release** | subagent of the manager, one pass | judgement | what on a reference branch is settled enough to go now |
| 🧪 | **qa** | one session you start and direct | judgement | examines a pull request, worktree or branch through skills run in subagents; what stands becomes remarks |
| 🔁 | **retro** | on demand, anywhere | the session's | reads the remarks since the last one, proposes the least change to guidance |

🎚️ Roles ask for a **model tier**, never a model. `models.json` maps tiers to models per harness; `workflow-model <tier>` prints the launch flags.

## 🍰 Slices

A small piece of work built straight from main. **Three in flight**, at most.

```
proposed → in flight → in review → done
     ✋ you pick     ✋ you push    ✋ you mark ready
```

The engineer builds, the reviewer passes, you push and leave remarks, and once it's in review the engineer answers each round of comments with replies pending for you to submit.

## 🗺️ Epics

A destination months out: an effort note, one evergreen **reference branch**, and a **lead**.

- **Task** — one brief's worth of building; lands on the reference branch, never reaches GitHub. Two in progress per epic.
- **Release** — a run of the branch's commits taken to main as one PR. Two pushed or open per epic.
- **Marker** — an empty `Proposed release [tier]` commit where the lead pencils one in.

The lead decides what is easy to undo, agrees with the architect on what isn't, and brings you only what is outside `Direction`, still disagreed, or permanent. Waiting on you never stops an epic: the lead builds on its recommendation and holds back only the releases that depend on it. It may push the reference branch and an agreed release so CI runs; opening the PR is yours.

Decisions go in `Decisions log.md` (append-only) and `Decisions.md` (where things stand); unsettled ones in the effort note's `Open questions`.

## 🚀 Starting

```bash
claude $(workflow-model coordination) --name manager '/workflow:manager Workflow'
claude $(workflow-model judgement) --name architect '/workflow:architect <architecture note>'
claude $(workflow-model judgement) --name qa '/workflow:qa <effort note>'
claude $(workflow-model judgement) --name lead-<slug> '/workflow:lead <effort note>'   # in the reference worktree
```

`workflow-state` (a launchd timer) re-reads the world every five minutes and wakes the manager only when something moved; `workflow-state status` shows what it saw. It finds an epic by the `epic` link on its worktree's annotation and its lead by whichever session sits there, so renaming a lead is fine.

## 📍 Where things are

| What | Where |
| --- | --- |
| piles, links, `Direction` | the effort note — **yours to write** |
| proposals, picks, outcomes, boards | the `Workflow` note's `Working notes`, by the manager |
| a slice's or task's brief and log | `BRIEF.md` at the worktree root |
| an epic's decisions and open questions | `Decisions.md`, `Decisions log.md`, `Open questions`, by its lead |
| what crosses epics | the architecture note, by the architect |
| a slice's stage | a paddck annotation on the worktree |
| review and QA findings | remarks in the worktree |
| QA's own notes | its effort note and that effort's folder, by QA |
| PRs you're asked to review | a window each in the `Review` tmux session |
| what you said to an agent | your remark, in the remarks archive; a retro's changes in `~/.local/share/remarks/retro.md` |

The manager remembers nothing between ticks: the vault, paddck and `state.json` are the state. Kill it and restart freely; `workflow-restart manager` does both in its pane.

## ✋ Intervening

- **A branch** — go to the engineer's window, leave remarks, say "address them". Your own edits are the baseline.
- **A review** — ask its window for more, post what you agree with, close it when done.
- **A proposal** — decline with a reason; product reads it next time.
- **An epic** — talk to its lead: answer a question, overrule with a reason, or change `Direction`.
- **The mechanics** — say it; the agent records your remark. `/workflow:retro` reads them when you want a retro.

## 🧰 Leans on

- **Skills:** `commit`, `pr`, `test-clarity`, `code-reviews`, `pr-humanity`, `blind-spots`, `database-performance`, `remarks`, `remarks-retro`, `triage`, `worktrees`, `worktree-isolation`, `obsidian`, `run`, `cherry-rebase`, and the tracker's skill
- **Scripts:** `workflow-state`, `workflow-review`, `workflow-folders`, `workflow-close-review`, `workflow-model`
- **Tools:** tmux, `gh`, the `remarks` CLI, paddck, an Obsidian vault with `Effort*/` notes

Swap any for your own; the charter says what each is for, not how it is built.
