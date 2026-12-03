---
name: browser
description: >
  Arranges the human's live browser, Zen, so the context for a piece of work is laid out where they read
  it: a review stack as a folder of its pull requests, in stack order, named for the stack. Through
  `zen-folder`, which hands Zen a request on disk; no port, no remote control. Use when the human asks to
  "open that stack in Zen", "put those PRs in a folder", "lay these out in my browser", or to re-sequence a
  folder this skill made. Only on their ask: the browser is theirs, and nothing is opened in it unasked.
---

# Browser

Zen is the human's browser and stays theirs. This skill puts things into it on request and touches nothing it did
not put there.

## How it reaches Zen

```bash
zen-folder "<label>" <url>...
```

The request is written to `~/.local/state/zen-folders/inbox/`. A watcher Zen loads at startup checks that inbox
every ten seconds and builds a folder called `<label>` in the current space, one tab per URL, **in the order
given**. A folder already called `<label>` is closed and rebuilt, so running it again with a new order or a new
member re-sequences it rather than adding a second.

`zen-folder` waits up to fifteen seconds and says which happened:

| It says | Meaning |
| --- | --- |
| `Opened n tabs in <label>` | done; tell the human where to look |
| `Zen couldn't build <label>: …` | Zen tried and failed; relay the message verbatim |
| `Zen didn't pick it up …` | Zen is closed or still starting; the request waits and builds when it opens |
| `Zen hasn't got the folder watcher …` | a Zen update replaced the loader: the human runs `! zen-folders-install` and restarts Zen |

`~/.local/state/zen-folders/watcher.log` shows when the watcher started and every folder it built. The
mechanism is `programs/zen/` in the dotfiles; a new kind of arrangement is a change to its `watcher.js`, not
something to improvise from here.

## A review stack

The folder mirrors the stack's review session, `Review · <stack>` (the review groups in `workflow:charter`), so
the browser and tmux read in the same order:

- **Label:** the stack's name alone, without `Review · `: the sidebar is narrow.
- **Order:** the session's windows, which `workflow-review` already put base first. Each window's pane sits in its
  `pr-<number>` worktree, so the numbers come straight off it:

  ```bash
  tmux list-windows -t "=Review · <stack>" -F '#{pane_current_path}' | sed -E 's/.*pr-([0-9]+)$/\1/'
  ```

  Turn each number into its URL with `gh pr view <number> --json url --jq .url`.
- **A stack with no session yet** — the human names pull requests directly: order them as `workflow-review`
  would, base first along the chain of `baseRefName` and `headRefName`, and say the order used.

When the stack changes — a member merged, one added — rebuild it only when the human asks; say in the roll-up that
the folder is behind.

## Standing folders

Some folders stand in the browser for good, and the human moves them where they like: the review folders the
manager keeps (`workflow-folders`, in the `workflow:manager` skill). These are synced, never rebuilt:

```bash
zen-folder --sync "<label>" <url>...
```

The folder stays where it is; tabs it should no longer hold close, missing ones open, and the rest are reordered
without reloading, matched by pull request even if the human has moved to its Files tab. A sync naming no URLs
empties it, and Zen may drop an empty folder; the next sync with members builds it again, at the end of the space.
A sync is made on the manager's own events, not on the human's ask: the folders are the workflow's, by their
standing agreement.

## Never

- Open, close or move anything unasked, beyond syncing the standing folders. Offering is fine; doing waits for their yes.
- Use a label the human's own folders already use, such as their `Pull Requests` live folder. Rebuilding
  replaces whatever is called that.
- Reach the browser any other way: no Marionette, no remote debugging port, no automation that listens.
