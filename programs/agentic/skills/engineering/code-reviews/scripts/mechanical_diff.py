#!/usr/bin/env python3
"""Collapse a pull request's diff to the distinct mechanical changes in it, with counts.

A large pull request that renames one thing is read as one change, not as hundreds of files. This pairs each
removed line with the added line GitHub shows against it, keeps only the words that differ, and counts how
many times each such change appears. It is the same measure as the Files changed tab's word highlights,
which is why a count here can be checked against the browser.

    mechanical_diff.py <pull request number>       # runs `gh pr diff` in the current repository
    mechanical_diff.py --diff <file>               # a unified diff already on disk
    mechanical_diff.py <number> --json             # the same, for a script to read

Only lines GitHub would pair are counted: a run of removed lines followed by an equal run of added lines, one
to one. Pure additions and pure removals are reported as a remainder, since they are what the reviewer still
has to read.
"""

import argparse
import difflib
import json
import re
import subprocess
import sys
from collections import OrderedDict

TOKEN = re.compile(r"\w+|\s+|[^\w\s]")


def main():
    arguments = parse_arguments()
    diff_text = read_diff(arguments)
    pairs, remainder = pair_lines(diff_text)
    changes = collapse(pairs)
    if arguments.json:
        print(json.dumps(report_json(changes, remainder, pairs), indent=2))
    else:
        print(report_text(changes, remainder, pairs))


def parse_arguments():
    parser = argparse.ArgumentParser(description=__doc__.splitlines()[0])
    parser.add_argument("number", nargs="?", help="pull request number, resolved with gh in the current repository")
    parser.add_argument("--diff", help="a unified diff on disk instead of a pull request")
    parser.add_argument("--json", action="store_true", help="machine-readable output")
    arguments = parser.parse_args()
    if not arguments.number and not arguments.diff:
        parser.error("a pull request number or --diff <file> is required")
    return arguments


def read_diff(arguments):
    if arguments.diff:
        with open(arguments.diff, encoding="utf-8", errors="replace") as handle:
            return handle.read()
    completed = subprocess.run(["gh", "pr", "diff", arguments.number], capture_output=True, text=True, check=True)
    return completed.stdout


def pair_lines(diff_text):
    """Walk every hunk, pairing a run of `-` lines with the run of `+` lines that follows it, as GitHub does."""
    pairs = []
    remainder = {"added": 0, "removed": 0, "files": set()}
    path = None
    new_line = 0
    removed = []
    added = []

    def flush():
        paired = min(len(removed), len(added))
        for index in range(paired):
            pairs.append((path, added[index][0], removed[index][1], added[index][1]))
        if len(removed) != len(added):
            remainder["added"] += len(added) - paired
            remainder["removed"] += len(removed) - paired
            remainder["files"].add(path)
        removed.clear()
        added.clear()

    for raw in diff_text.splitlines():
        if raw.startswith("+++ "):
            path = raw[4:].removeprefix("b/")
            continue
        if raw.startswith("--- ") or raw.startswith("diff --git") or raw.startswith("index "):
            continue
        if raw.startswith("@@"):
            flush()
            match = re.search(r"\+(\d+)", raw)
            new_line = int(match.group(1)) if match else 0
            continue
        if raw.startswith("-"):
            removed.append((None, raw[1:]))
            continue
        if raw.startswith("+"):
            added.append((new_line, raw[1:]))
            new_line += 1
            continue
        if raw.startswith("\\"):
            continue
        flush()
        new_line += 1
    flush()
    return pairs, remainder


def collapse(pairs):
    """Group the paired lines by the words that changed, keeping the first place each change appears."""
    changes = OrderedDict()
    for path, line, before, after in pairs:
        fragment_before, fragment_after = changed_words(before, after)
        key = (fragment_before, fragment_after)
        if key not in changes:
            changes[key] = {"before": fragment_before, "after": fragment_after, "count": 0, "files": set(),
                            "first": {"path": path, "line": line, "before": before.strip(), "after": after.strip()}}
        changes[key]["count"] += 1
        changes[key]["files"].add(path)
    return sorted(changes.values(), key=lambda change: (-change["count"], change["after"]))


def changed_words(before, after):
    """The removed words and the added words between a paired line, joined as GitHub's highlights are."""
    before_tokens = TOKEN.findall(before)
    after_tokens = TOKEN.findall(after)
    matcher = difflib.SequenceMatcher(a=before_tokens, b=after_tokens, autojunk=False)
    removed_words = []
    added_words = []
    for operation, before_start, before_end, after_start, after_end in matcher.get_opcodes():
        if operation == "equal":
            continue
        removed_words.append("".join(before_tokens[before_start:before_end]))
        added_words.append("".join(after_tokens[after_start:after_end]))
    return "".join(removed_words).strip(), "".join(added_words).strip()


def report_text(changes, remainder, pairs):
    lines = []
    files = {path for path, _, _, _ in pairs} | remainder["files"]
    lines.append(f"{len(pairs)} paired lines across {len(files)} files collapse to {len(changes)} distinct changes")
    lines.append("")
    width = max((len(str(change['count'])) for change in changes), default=1)
    for change in changes:
        first = change["first"]
        lines.append(f"{change['count']:>{width}} × {change['before'] or '∅'} → {change['after'] or '∅'}"
                     f"   ({len(change['files'])} files; first at {first['path']}:{first['line']})")
    if remainder["added"] or remainder["removed"]:
        lines.append("")
        lines.append(f"remainder, not paired: {remainder['added']} added and {remainder['removed']} removed lines "
                     f"in {len(remainder['files'])} files, to be read as a diff")
    return "\n".join(lines)


def report_json(changes, remainder, pairs):
    files = {path for path, _, _, _ in pairs} | remainder["files"]
    return {
        "paired_lines": len(pairs),
        "files": len(files),
        "changes": [
            {
                "count": change["count"],
                "before": change["before"],
                "after": change["after"],
                "files": sorted(change["files"]),
                "first": change["first"],
            }
            for change in changes
        ],
        "remainder": {
            "added": remainder["added"],
            "removed": remainder["removed"],
            "files": sorted(remainder["files"]),
        },
    }


if __name__ == "__main__":
    try:
        main()
    except subprocess.CalledProcessError as error:
        sys.stderr.write(error.stderr or str(error))
        sys.exit(error.returncode)
