# The rooms

Where the sessions sit in tmux, and how the pull requests the human is asked to review are laid out. Read when starting an engineer, opening or filing a review, or syncing the browser's folders.


## Agentic

One tmux session, **`Agentic`**, created if absent, is where the engineers work: every slice in flight is one window, named for its slug, whose shell sits in the worktree so direnv loads the right environment:

```bash
tmux has-session -t Agentic 2>/dev/null || tmux new-session -d -s Agentic
tmux new-window -t Agentic -n "$SLUG" -c "$WORKTREE_PATH"
tmux send-keys -t "Agentic:$SLUG" "claude $(workflow-model craft) --name $SLUG '/workflow:engineer'" Enter
```

`send-keys` rather than a command argument to `new-window` so the interactive shell runs its direnv hook before Claude starts. Paddck's hooks register the new agent in the sidebar by themselves.

## Review

A second session, **`Review`**, is for the pull requests the human has been asked to review by name, not through a team: one window per pull request, named for the pull request's title as GitHub shows it, whose shell sits in a worktree of that branch. The human places a pull request by its title, not its number. The window name is the state — a request with no window is unhandled, and the manager opens one:

```bash
workflow-review "$PR_URL"
```

`workflow-review` (the manager skill's `scripts/review.sh`) reads the title from GitHub, adds the worktree at `pr-<number>` if there is none, opens the window named for the title and starts the reviewer in it at the craft model tier, `/workflow:reviewer <url>`, in a session named for the title; a window already named for the title means it is open, and it does nothing. The title is the window's name and the session's `--name`, since that is what the human sees in paddck and the prompt box — never the worktree's slug, which is the only thing that keeps `pr-<number>`. Target a window by its id: a title's `:` and `.` read as tmux target separators.

It also writes `~/.config/paddck/annotations/pr-<number>.json` on the worktree's `checkoutPath`, headed `#<number>: <title>` and linking the pull request. The number stays in view with several open at once, and the headline outranks the session's first typed prompt, which in a review is a follow-up in warm context rather than what the session is for. A review is not a slice, so it has none of a slice's stages; its `progress` is only ever `reviewed`, set by `workflow-folders reviewed <number>` once its briefing is in and its pending review settled. That one stage is what paddck groups on and what the browser's folders are built from: the review state lives on the annotation, and tmux, paddck and Zen each show it.

Reviews are partitioned so the human can spend attention by group rather than by window. `Review` takes whatever belongs to no group; a group is its own session named `Review · <group>`, so everything that reads review windows finds them all by the `Review` prefix:

```bash
workflow-review --session "Review · <stack>" --note "<author>" --order 61 <url>...   # a stack, in stack order
workflow-review --session "Review · Code health" --order 70 <url>
```

- **A stack** is a run of pull requests the human lists, usually one author's. GitHub knows only chains (a pull request whose base is another's head), so a stack is named by the human and its members come from that conversation; `workflow-review` orders them base first, chain by chain, and a window joins the end of its session, so the session reads in that order.
- **Code health** is for maintenance pull requests: the ones outside every effort in flight, by the rule the human gave for whose and which, kept in the manager's memory.
- `--note` and `--order` file a note against the session itself, `~/.config/paddck/annotations/session-<slug>.json` on `workspace` by the session's name: the author beside its window count, and where it sits in paddck, lower first. Unnumbered sessions count as 50; `Review` is 60, each stack 61, code health 70, so the review sessions sit together after the working ones, plain first and code health last.
- A window already open in another review session is moved, not reopened; its reviewer keeps running.

Reviewed pull requests also stand in the human's browser as standing folders, kept in sync by `workflow-folders` through the `browser` skill, each in merge order: `Project PRs · <name>` for each project author the human lists in `~/.config/workflow/folders.json`, whose project pull requests the manager files in stack sessions; `Engineering PRs` for everyone else's; and `Code health PRs`. A pull request reaches a folder only when it is reviewed, and leaves it when it is cleared.

These windows are the human's reading room, not slots: they do not count against the limit of three, and nothing in them is posted to the pull request. The human closes a window when they are done with it; once its pull request merges or anyone approves it, the manager closes it and removes its worktree.

## Marking and clearing a review

A review is _reviewed_ once its briefing is in and its pending review is settled: posted as pending, or nothing to post. Mark it, which also brings the browser up to date:

```bash
workflow-folders reviewed <number>...
```

That sets the stage on its annotation, so paddck groups it too, and, with the project's authors named in `~/.config/workflow/folders.json`, and syncs the standing folders in Zen through the **`browser`** skill, each in merge order. Only reviewed pull requests appear in them, so every tab is one ready for the human: pending comments to read, or nothing, and approve.

| Folder | Holds |
| --- | --- |
| `Project PRs · <name>`, one per project author | the project's pull requests by that author: those filed in a stack session |
| `Engineering PRs` | everyone else's, and the project authors' off-project ones left in `Review` |
| `Code health PRs` | the `Review · Code health` group |

The folders are the human's to move; a sync never moves a folder, only its tabs.

A review whose pull request has merged, or which anyone has approved, is finished, and the manager clears it without asking: the window and the reviewer session in it, the worktree, the local branch it checked out, its annotation and its Zen tab. One command does all of it, and refuses a review with local changes or outstanding remarks:

```bash
workflow-close-review <number>...   # scripts/close-review.sh
```

When that leaves a group's session with no window, tmux closes it; remove its `session-<slug>.json` note too.

Say what was cleared in the roll-up. A review worktree contains nothing of the human's, which is why it needs no yes, unlike a slice's. A review the script refuses is no longer only a review: ask before clearing.

Any approval finishes it — theirs or a colleague's — unless the human has said to keep that window open. A request drops off `user-review-requested:@me` at their first review, so an approval after a comment never shows there. `reviews` follows it instead: a `review` line moving `state` to `MERGED` or `his_review` to `APPROVED`, or a `review request` line moving `review_decision` to `APPROVED`, is the signal to clear. A pending draft of theirs stays on GitHub when the window goes. Some windows are stale but not finished, because they may be asked again:

- the pull request was closed unmerged
- their review was a comment or a request for changes

Say so in the roll-up, and leave closing those to them. A request that reaches the human only through a team is not opened: a crew's pull requests would take every reviewer they have. Only a request naming them gets a window.
