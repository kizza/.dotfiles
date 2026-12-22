#!/usr/bin/env bash
# workflow-review [--session <name>] [--note <text>] [--order <number>] <pull request>...
#
# Opens the reading room for each pull request Keiran was asked to review — a worktree of its branch, a window
# in a review tmux session, and a reviewer session in it. The window and the session are named for the pull
# request's title as GitHub shows it; only the worktree keeps `pr-<number>`.
#
# Reviews are partitioned by session. `Review` is the default; a group gets its own, named `Review · <group>`
# by convention (a stack from one author, code health), so the watcher finds every one by its `Review` prefix.
# A window already open for the title, in any review session, is moved into the one asked for rather than
# opened twice: the reviewer inside it keeps running.
#
# Several pull requests open in stack order: one whose base branch is another's head follows it, each chain
# after the one before, in the order given. A window joins the end of its session, so the session reads in
# that order too.
#
# `--note` and `--order` file a paddck note against the session itself: the author, say, beside its window
# count, and where it sits among the sessions, lower first (unnumbered ones count as 50; `Review` is 60, a
# stack 61, code health 70). They are written only when given.
#
# A paddck annotation on each worktree gives its row the headline `#<number>: <title>`, so the number stays
# in view and the first thing typed into a review, a follow-up in warm context, never takes over the row. It
# is written before the open check, so running this again for an open review backfills one.
set -euo pipefail

REPOSITORY="$HOME/Code/lookout"
WORKTREES="$HOME/Code/worktrees/lookout"
ANNOTATIONS="$HOME/.config/paddck/annotations"

main() {
  session="Review"
  note=""
  order=""
  while [ $# -gt 0 ]; do
    case "$1" in
      --session) session="${2:?--session needs a name}"; shift 2 ;;
      --note) note="${2:?--note needs text}"; shift 2 ;;
      --order) order="${2:?--order needs a number}"; shift 2 ;;
      --) shift; break ;;
      -*) echo "unknown option: $1" >&2; exit 64 ;;
      *) break ;;
    esac
  done
  if [ $# -eq 0 ]; then
    echo "usage: workflow-review [--session <name>] [--note <text>] [--order <number>] <pull request>..." >&2
    exit 64
  fi

  model_flags="$(workflow-model craft)" # before any window opens: a failure after one would leave it titled and empty

  cd "$REPOSITORY"
  if [ -n "$note$order" ]; then annotate_session; fi

  while IFS=$'\t' read -r number title branch url; do
    open_review
  done < <(in_stack_order "$@")
}

# Each pull request as `number title head url`, a chain's base before whatever is stacked on it.
in_stack_order() {
  for pull_request in "$@"; do
    gh pr view "$pull_request" --json number,title,headRefName,baseRefName,url
  done | jq --slurp --raw-output '
    . as $all
    | ($all | map(.headRefName)) as $heads
    | def chain($pull_request):
        [$pull_request] + ([$all[] | select(.baseRefName == $pull_request.headRefName) | chain(.)] | add // []);
      [$all[] | select(.baseRefName as $base | $heads | index($base) | not) | chain(.)]
    | add // []
    | reduce .[] as $pull_request ([]; if any(.[]; .number == $pull_request.number) then . else . + [$pull_request] end)
    | .[] | [.number, .title, .headRefName, .url] | @tsv
  '
}

open_review() {
  worktree="$WORKTREES/pr-$number"
  annotate_worktree

  # Matched without backticks: a title's code spans can be missing from a window named before they were added.
  existing="$(tmux list-windows -a -F "#{session_name}	#{window_id}	#W" 2>/dev/null |
    awk -F'\t' -v title="${title//\`/}" '$1 ~ /^Review/ { name = $3; gsub(/`/, "", name) } $1 ~ /^Review/ && name == title { print $1 "\t" $2; exit }')"
  if [ -n "$existing" ]; then
    IFS=$'\t' read -r current_session window <<<"$existing"
    if [ "$current_session" = "$session" ]; then
      echo "already open: $title"
    else
      move_window
      echo "moved: $title ($current_session → $session)"
    fi
    return 0
  fi

  [ -d "$worktree" ] || add_worktree
  window="$(open_window)"
  tmux send-keys -t "$window" "claude $model_flags --name $(printf '%q' "$title") $(printf '%q' "/workflow:reviewer $url")" Enter
  echo "opened: $title ($worktree, $session)"
}

annotate_worktree() {
  mkdir -p "$ANNOTATIONS"
  jq --null-input \
    --arg worktree "$worktree" --arg headline "#$number: $title" --arg url "$url" \
    --arg updated_at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    '{
      subject: { kind: "checkoutPath", value: $worktree },
      context: "lookout",
      headline: $headline,
      links: [{ label: "PR", url: $url }],
      updatedAt: $updated_at
    }' >"$ANNOTATIONS/pr-$number.json"
}

# Filed under the session's name, which paddck matches for the session's own row and never for its agents.
annotate_session() {
  mkdir -p "$ANNOTATIONS"
  slug="$(printf '%s' "$session" | tr '[:upper:]' '[:lower:]' | tr -cs 'a-z0-9' '-' | sed -e 's/^-//' -e 's/-$//')"
  jq --null-input \
    --arg session "$session" --arg summary "$note" --arg order "$order" \
    --arg updated_at "$(date -u +%Y-%m-%dT%H:%M:%SZ)" \
    '{ subject: { kind: "workspace", value: $session }, updatedAt: $updated_at }
      + (if $summary == "" then {} else { summary: $summary } end)
      + (if $order == "" then {} else { order: ($order | tonumber) } end)' >"$ANNOTATIONS/session-$slug.json"
}

add_worktree() {
  git fetch origin "$branch"
  if git show-ref --verify --quiet "refs/heads/$branch"; then
    git worktree add --force "$worktree" "$branch" # --force: the branch may be checked out in another worktree
  else
    git worktree add --track -b "$branch" "$worktree" "origin/$branch"
  fi
}

# A session cannot exist without a window, so a new one starts on a placeholder that goes once the first
# window has moved in.
move_window() {
  if tmux has-session -t "=$session" 2>/dev/null; then
    tmux move-window -s "$window" -t "=$session:$(next_index)"
    return 0
  fi

  placeholder="$(tmux new-session -d -P -F '#{window_id}' -s "$session" -c "$REPOSITORY")"
  tmux move-window -s "$window" -t "=$session:$(next_index)"
  tmux kill-window -t "$placeholder"
}

# After the session's last window, never into a gap a closed review left: the session reads in stack order.
next_index() {
  echo $(($(tmux list-windows -t "=$session" -F '#I' | sort -n | tail -1) + 1))
}

open_window() {
  # Named windows stay named; tmux only auto-renames the ones opened without -n. Target by id afterwards: a
  # title's `:` and `.` read as tmux target separators.
  if tmux has-session -t "=$session" 2>/dev/null; then
    tmux new-window -P -F '#{window_id}' -t "=$session:$(next_index)" -n "$title" -c "$worktree"
  else
    tmux new-session -d -P -F '#{window_id}' -s "$session" -n "$title" -c "$worktree"
  fi
}

main "$@"
