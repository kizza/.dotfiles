#!/usr/bin/env python3
"""Digest a Claude Code session transcript (jsonl) into a timeline a retro agent can read in one pass.

Usage: python3 -I digest.py <session.jsonl> [peer_chars=700] > digest.md
Emits, in time order: human turns (full), peer messages (truncated), skill loads, subagent forks,
compactions, pushes / PR creates / PR edits, and per-day active time and output tokens.
"""
import json, sys, re, collections

path = sys.argv[1]
peer_chars = int(sys.argv[2]) if len(sys.argv) > 2 else 700
events, seen = [], set()
day_ms, day_tokens = collections.Counter(), collections.Counter()
GIT = re.compile(r"git push|gh pr create|gh pr edit|gh pr ready|git rebase(?! --abort)")

def text_of(content):
    if isinstance(content, str):
        return content
    return " ".join(b.get("text", "") for b in content if b.get("type") == "text")

for line in open(path):
    d = json.loads(line)
    kind, ts = d.get("type"), (d.get("timestamp") or "")[:16]
    if kind == "system":
        if d.get("subtype") == "turn_duration":
            day_ms[ts[:10]] += d.get("durationMs", 0)
        elif d.get("subtype") == "compact_boundary":
            meta = d.get("compactMetadata") or {}
            events.append((ts, "COMPACT", f"{meta.get('trigger')} at {meta.get('preTokens')} tokens"))
        continue
    if kind == "assistant":
        day_tokens[ts[:10]] += d["message"].get("usage", {}).get("output_tokens", 0)
        for b in d["message"].get("content", []):
            if b.get("type") != "tool_use":
                continue
            name, args = b["name"], b.get("input", {})
            if name == "Skill":
                events.append((ts, "SKILL", f"{args.get('skill')} {str(args.get('args', ''))[:80]}"))
            elif name == "Agent":
                events.append((ts, "FORK", f"{args.get('description')} ({args.get('subagent_type')})"))
            elif name == "SendMessage":
                events.append((ts, "SENT", f"to {args.get('to')}: {str(args.get('message'))[:200]}"))
            elif name == "Bash":
                for m in sorted(set(GIT.findall(args.get("command", "")))):
                    events.append((ts, "GIT", m))
        continue
    raw = None
    if kind == "user" and not d.get("isMeta") and not d.get("isCompactSummary"):
        raw = text_of(d["message"]["content"])
    elif kind == "queue-operation" and d.get("operation") == "enqueue":
        raw = str(d.get("content", ""))
    if not raw or not raw.strip() or raw.lstrip().startswith(("<task-notification", "<command-")):
        continue
    key = raw[:200]
    if key in seen:
        continue
    seen.add(key)
    if "cross-session-message" in raw:
        sender = re.search(r'from-name="([^"]+)"', raw)
        body = re.sub(r"</?cross-session-message[^>]*>", "", raw).strip()
        events.append((ts, f"PEER {sender.group(1) if sender else '?'}", body[:peer_chars]))
    else:
        events.append((ts, "HUMAN", raw.strip()))

print("# Session digest\n\n## Active time and output by day\n")
for day in sorted(day_ms | day_tokens):
    print(f"- {day}: {day_ms[day] / 3.6e6:.2f} h, {day_tokens[day]:,} output tokens")
print("\n## Timeline\n")
for ts, label, body in events:
    print(f"### {ts} {label}\n\n{body}\n")
