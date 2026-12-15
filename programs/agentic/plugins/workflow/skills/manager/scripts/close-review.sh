#!/usr/bin/env bash
# workflow-close-review <pull request number>...
#
# Clears a finished review: the window and the reviewer session in it, the worktree, the local branch it checked
# out, its paddck annotation, and its tab in the Zen folders. The window is found by the worktree its pane sits
# in and killed by id; a `session:window` target fails silently once titles repeat.
#
# Refuses a review with anything of the human's in it: a local change besides `.remarks/`, or an outstanding
# remark. Those are asked about, not cleared.
set -euo pipefail

REPOSITORY="$HOME/Code/lookout"
WORKTREES="$HOME/Code/worktrees/lookout"
ANNOTATIONS="$HOME/.config/paddck/annotations"

cleared=0
for number in "$@"; do
  worktree="$WORKTREES/pr-$number"

  if [[ ! -d "$worktree" ]]; then
    echo "#$number: no review worktree"
    continue
  fi

  if [[ -n "$(git -C "$worktree" status --short -- . ':!.remarks')" ]]; then
    echo "#$number: local changes, ask first"
    continue
  fi

  if ! (cd "$worktree" && remarks list 2>&1 | grep -q 'No outstanding remarks'); then
    echo "#$number: outstanding remarks, ask first"
    continue
  fi

  branch="$(git -C "$worktree" branch --show-current)"
  tmux list-panes -a -F '#{window_id} #{pane_current_path}' \
    | awk -v w="$worktree" '$2 == w { print $1 }' | sort -u \
    | xargs -r -n1 tmux kill-window -t
  git -C "$REPOSITORY" worktree remove --force "$worktree"
  [[ -n "$branch" ]] && git -C "$REPOSITORY" branch -D "$branch" >/dev/null
  rm -f "$ANNOTATIONS/pr-$number.json"

  echo "#$number: cleared"
  cleared=$((cleared + 1))
done

if (( cleared > 0 )); then
  workflow-folders sync
fi
