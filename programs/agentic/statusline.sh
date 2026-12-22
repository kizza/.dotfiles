#!/usr/bin/env bash
# Claude Code's status line. Reads the session payload Claude Code pipes in and prints one line:
#
#   Fable 5.1  ████████████████████  360k / 400k / 1M · Memory 130 (7.9k)        5h 23% (12:00)  7d 69% (Thu)
#
# The bar is the model's whole context window, with the compaction window drawn into it, and the figures
# are used / compaction / window, then the project's memory index. The five-hour and seven-day quotas sit
# against the right edge. Pure bash: no jq, no API call, no token. The subprocesses are `wc` and `date`.

input=$(cat)

# ── Usage snapshot for the checkin skill ─────────────────────────────────────
# Context and quota percentages reach the machine only here, on statusline stdin. Park each payload by
# session so `checkin-usage` can read back the same numbers.
if [[ $input =~ \"session_id\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]]; then
  usage_file="$HOME/.claude/usage/${BASH_REMATCH[1]}.json"
  mkdir -p "$HOME/.claude/usage"
  printf '%s' "$input" >"$usage_file.tmp" && mv -f "$usage_file.tmp" "$usage_file"
fi

# ── Reading the payload ───────────────────────────────────────────────────────

# The number under key $2 in the object that follows key $1; empty when either is absent or null
extract_num() {
  local rest
  [[ $input == *"\"$1\""* ]] || return
  rest=${input#*"\"$1\""}
  if [[ $rest =~ \"$2\"[[:space:]]*:[[:space:]]*(-?[0-9]+(\.[0-9]+)?) ]]; then
    printf '%s' "${BASH_REMATCH[1]}"
  fi
}

# The token count Claude Code compacts at, from the user's settings; empty when not set there
compaction_window() {
  [[ -r "$HOME/.claude/settings.json" ]] || return
  if [[ $(<"$HOME/.claude/settings.json") =~ \"autoCompactWindow\"[[:space:]]*:[[:space:]]*([0-9]+) ]]; then
    printf '%s' "${BASH_REMATCH[1]}"
  fi
}

human_tokens() {
  if [ "$1" -ge 1000000 ] && [ $(( $1 % 1000000 )) -eq 0 ]; then
    printf '%dM' $(( $1 / 1000000 ))
  elif [ "$1" -lt 10000 ]; then
    printf '%d.%dk' $(( $1 / 1000 )) $(( ($1 % 1000) / 100 ))
  else
    printf '%dk' $(( ($1 + 500) / 1000 ))
  fi
}

dim=$'\033[2m'
reset=$'\033[0m'
red=$'\033[31m'
yellow=$'\033[33m'
green=$'\033[32m'

model="Claude"
if [[ $input =~ \"display_name\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]]; then
  model=${BASH_REMATCH[1]}
fi

# ── Context window bar ────────────────────────────────────────────────────────
# One scale, the model's whole window, with the compaction window drawn into it as a band, so the fill reads
# against both: how much of the window is used, and how close that is to the compaction edge. Greens only:
# the fill bright, the band dim, the rest grey. The fill meeting the end of the band is the warning.

context_bar() {
  local total=$1 compaction=$2 window=$3
  local cells=20 fill=$green band=$'\033[2;32m' beyond=$'\033[38;5;236m'
  local used_cells=$(( (total * cells + window / 2) / window ))
  local compaction_cells=$(( (compaction * cells + window / 2) / window ))
  [ "$used_cells" -le "$cells" ] || used_cells=$cells

  local bar="" i
  for (( i = 0; i < cells; i++ )); do
    if [ "$i" -lt "$used_cells" ]; then
      bar+="${fill}█"
    elif [ "$i" -lt "$compaction_cells" ]; then
      bar+="${band}█"
    else
      bar+="${beyond}█"
    fi
  done
  printf '%s%s' "$bar" "$reset"
}

total=$(extract_num context_window total_input_tokens)
window=$(extract_num context_window context_window_size)
compaction=$(compaction_window)

context_segment="$dim$model$reset"
if [ -n "$total" ] && [ -n "$window" ] && [ "$window" -gt 0 ]; then
  [ -n "$compaction" ] && [ "$compaction" -le "$window" ] || compaction=$window
  context_segment+="  $(context_bar "$total" "$compaction" "$window")"
  context_segment+="  $dim$(human_tokens "$total") / $(human_tokens "$compaction") / $(human_tokens "$window")$reset"
fi

# ── Memory ────────────────────────────────────────────────────────────────────
# The project's memory index is part of every prompt, so its size is paid on every turn. The count is its
# entries, one per memory; the tokens are an estimate from its bytes. Read live, so a memory written by any
# session on the project shows on the next refresh.

memory_segment() {
  local index entries=0 line
  [[ $input =~ \"transcript_path\"[[:space:]]*:[[:space:]]*\"([^\"]*)\" ]] || return
  index="${BASH_REMATCH[1]%/*}/memory/MEMORY.md"
  [ -r "$index" ] || return
  while IFS= read -r line; do
    [[ $line == "- "* ]] && entries=$(( entries + 1 ))
  done <"$index"
  printf '%sMemory %d (%s)%s' "$dim" "$entries" "$(human_tokens $(( $(wc -c <"$index") / 3 )))" "$reset"
}

memory=$(memory_segment)
[ -n "$memory" ] && context_segment+=" ${dim}·${reset} $memory"

# ── Rate-limit quotas ─────────────────────────────────────────────────────────
# Both windows come from the payload with their reset times, so the reset is Anthropic's, not an estimate.

quota_percent() {
  local percent
  percent=$(printf '%.0f' "$1")
  if [ "$percent" -ge 90 ]; then
    printf '%s%d%%%s' "$red" "$percent" "$reset"
  elif [ "$percent" -ge 70 ]; then
    printf '%s%d%%%s' "$yellow" "$percent" "$reset"
  else
    printf '%s%d%%%s' "$green" "$percent" "$reset"
  fi
}

# One quota: its label, the percentage, and when it resets, as a clock or a weekday
quota() {
  local label=$1 key=$2 date_format=$3 percent epoch
  percent=$(extract_num "$key" used_percentage)
  [ -n "$percent" ] || return
  printf '%s%s%s %s' "$dim" "$label" "$reset" "$(quota_percent "$percent")"

  epoch=$(extract_num "$key" resets_at)
  [ -n "$epoch" ] || return
  printf ' %s(%s)%s' "$dim" "$(/bin/date -r "$epoch" "+$date_format")" "$reset"
}

five_hour=$(quota 5h five_hour %H:%M)
seven_day=$(quota 7d seven_day %a)
quota_segment="$five_hour"
[ -n "$five_hour" ] && [ -n "$seven_day" ] && quota_segment+="  "
quota_segment+="$seven_day"

# ── Layout: context on the left, quotas against the right edge ───────────────
# Claude Code exports COLUMNS to the hook, which has no terminal of its own; without it the quotas follow
# the context segment.

shopt -s extglob
visible_length() {
  local stripped=${1//$'\033'\[*([0-9;])m/}
  printf '%s' "${#stripped}"
}

margin=4 # columns Claude Code keeps for its own frame around the line
columns="${COLUMNS:-}"
if [ -z "$columns" ] && size=$( { stty size </dev/tty; } 2>/dev/null ); then
  columns=${size##* }
fi

if [ -z "$quota_segment" ]; then
  printf '%s\n' "$context_segment"
elif [ -n "$columns" ]; then
  padding=$(( columns - margin - $(visible_length "$context_segment") - $(visible_length "$quota_segment") ))
  [ "$padding" -ge 2 ] || padding=2
  printf '%s%*s%s\n' "$context_segment" "$padding" "" "$quota_segment"
else
  printf '%s  %s\n' "$context_segment" "$quota_segment"
fi
