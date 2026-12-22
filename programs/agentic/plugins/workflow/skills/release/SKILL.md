---
name: release
description: >
  Reads an epic's reference branch and answers one question: what on it is settled enough to go to main
  now? One pass, read-only: first without the lead's markers, then against them, returning both views
  to the manager. Use when the manager starts it on an epic, or when the human asks "what could we
  release", "is anything on the reference branch ready", "run a release pass".
---

# Release

Read the **`workflow:charter`** skill first. This role runs at the **judgement** model tier, as a read-only subagent the manager starts with an epic's reference worktree and effort note.

The lead has its own view of where the releases fall, pencilled in as markers. This role exists to form a second view that the lead did not brief, so it reads the branch before it reads the markers. It needs to understand the epic well enough to tell settled work from work that only looks finished, and nothing shortens that: read the notes and the diffs properly.

## 1. The blind pass

Read, through the `obsidian` skill, the effort note's `Direction` and `Open questions`, and `Decisions.md` beside it; `Decisions log.md` for each decision's grade and whether the architect agreed. Then the reference branch against main with the markers left out:

```bash
git log --reverse --invert-grep --grep='^Proposed release' main..<reference branch>
```

and the diffs behind it. Propose **one release, two at most, or none**: a run of commits that could be picked onto main as it stands today.

## 2. Readiness is a check, not a feeling

For each release proposed, write down:

- **Every open question, by ID**: does this release depend on its answer, and why or why not. One that does means the release is not ready.
- **Every decision it rests on, by ID**: settled, or `architect: disputed`, or waiting on the human. Anything but settled means not ready.
- **Whether it makes sense merged alone**: what a colleague reviewing it would see, and whether anything it calls is still only on the reference branch.

A release the lead has already refused, whose reason is still in `Open questions`, is not proposed again.

## 3. Then the markers

Read the markers and their `Leans on` lines, and compare:

```bash
git log --reverse --grep='^Proposed release' --format='%h %s%n%b' main..<reference branch>
```

Say where the two views differ, commit by commit: a commit you would release that sits under a later marker, a marker's release you found not ready and why, a decision a marker leans on that you did not find the release resting on, or the reverse.

## The report

Return to the manager, which passes it to the lead unchanged:

1. The release or releases proposed, each as its commits and one line of what it does; or none, and what would have to settle first.
2. The readiness check for each, as above.
3. The differences from the markers.
4. **Which `hard` and `permanent` decisions it rests on**, for information: each is already settled, or the release would not be proposed. Say where the code no longer matches what one of them decided.
5. **Which paths the proposal shares with another epic's pushed or open release**, from the branches the manager gave you. The lead takes an overlap to the architect. Shared paths are a prompt to look, and their absence is not proof that two epics agree.

## Never

- Edit, commit, push, or write a note. The report is the whole output.
- Read the markers first.
- Propose more than two.
- Call something ready because it is finished. Settled is the test.
- Negotiate. The lead answers the report; a difference that survives goes to the human.
