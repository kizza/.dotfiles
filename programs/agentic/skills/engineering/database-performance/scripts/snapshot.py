#!/usr/bin/env python3
"""Snapshot SQL statements under EXPLAIN ANALYZE, one file each, for compare.py to read.

    scripts/snapshot.py <pass>/sql/before <pass> --label before --commit <sha> --database <name>
    scripts/snapshot.py <pass>/sql/after <pass> --label after --commit <sha> --database <name>
    scripts/snapshot.py query.sql <pass> --label with-index --commit <sha> --database <name> \\
        --setup index.sql --setup-once --write

The first argument is a file with one statement, or a directory of `.sql` files, as capture.rb writes them. A
statement's name is its file's, and compare.py pairs two labels by that name.

<pass> is the directory of one before and after, such as ~/.local/state/database-performance/<branch>. It is refused
inside a git repository, because a statement contains the values it was sent with. Each snapshot is
<pass>/snapshots/<label>/<name>.json:

    name, label, commit, taken_at, database, server_version
    statement, binds, sent        the SQL, and what capture.rb wrote at its head: its binds, and how often it was sent
    setup, write, timeout
    runs                          planning_ms, execution_ms, buffers and not_cached for each; the first is the warm-up
    plan                          the median warm run's, as Postgres printed it
    plan_varied                   whether the runs had different plans
    timed_out                     whether it reached --timeout, which leaves runs empty and plan null

The runs and the safeguards are explain.py's. A statement that times out is a snapshot; any other error stops there,
and the snapshots already written stay. With --setup-once all the statements share a transaction, so nothing is written
unless they all finish.
"""

from __future__ import annotations

import argparse
import json
import re
import subprocess
from datetime import datetime, timezone
from pathlib import Path

import measurement

HEAD = re.compile(r"^-- (sent|binds): (.+)$", re.MULTILINE)


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("sql", type=Path, help="file with one SQL statement, or a directory of .sql files")
    parser.add_argument("directory", type=Path, metavar="pass", help="directory of this before and after, outside git")
    parser.add_argument("--label", required=True, help="before, after, or any other name")
    parser.add_argument("--commit", required=True, help="the commit the SQL was captured at")
    parser.add_argument("--replace", action="store_true", help="overwrite a snapshot of the same name and label")
    measurement.add_arguments(parser)
    arguments = parser.parse_args()

    files = sorted(arguments.sql.glob("*.sql")) if arguments.sql.is_dir() else [arguments.sql]
    if not files:
        raise measurement.Refused(f"{arguments.sql} has no .sql files")
    if not re.fullmatch(r"[\w.-]*\w[\w.-]*", arguments.label):
        raise measurement.Refused("--label becomes a directory's name: use letters, digits, '.', '-' and '_'")
    if inside_git(arguments.directory):
        raise measurement.Refused(f"{arguments.directory} is inside a git repository")
    written = {file: arguments.directory / "snapshots" / arguments.label / f"{file.stem}.json" for file in files}
    existing = [str(path) for path in written.values() if path.exists()]
    if existing and not arguments.replace:
        raise measurement.Refused(f"already written, so choose another label or --replace: {', '.join(existing)}")

    texts, setup = measurement.check(arguments, files)
    database, version = measurement.connect(arguments.database)
    print(f"{database}, Postgres {version}")
    for file, text, plans in measured(files, texts, setup, arguments):
        snapshot = {
            "name": file.stem,
            "label": arguments.label,
            "commit": arguments.commit,
            "taken_at": datetime.now(timezone.utc).isoformat(timespec="seconds"),
            "database": database,
            "server_version": version,
            **statement_of(text),
            "setup": setup,
            "write": arguments.write,
            "timeout": arguments.timeout,
            **figures(plans),
        }
        written[file].parent.mkdir(parents=True, exist_ok=True)
        written[file].write_text(json.dumps(snapshot, indent=1) + "\n")
        print(f"{'timed out' if snapshot['timed_out'] else 'measured':<9} {written[file]}")
    return 0


def inside_git(directory: Path) -> bool:
    existing = next(path for path in (directory.absolute(), *directory.absolute().parents) if path.is_dir())
    question = ["git", "-C", str(existing), "rev-parse", "--is-inside-work-tree"]
    finished = subprocess.run(question, capture_output=True, text=True)
    return finished.stdout.strip() == "true"


def measured(files: list[Path], texts: list[str], setup: str, arguments: argparse.Namespace):
    """Each file with its text and its plans, which are empty when the statement timed out."""
    if arguments.setup_once:
        measurements, setup_line = measurement.measure(texts, setup, arguments)
        print(setup_line)
        yield from zip(files, texts, measurements)
        return
    # one statement at a time: run together they would compete for the processor and the cache, which changes the times
    for file, text in zip(files, texts):
        try:
            [plans], _ = measurement.measure([text], setup, arguments)
        except measurement.TimedOut:
            plans = []
        yield file, text, plans


def statement_of(text: str) -> dict:
    head = dict(HEAD.findall(text))
    return {
        "statement": HEAD.sub("", text).strip(),
        "binds": json.loads(head.get("binds", "[]")),
        "sent": int(head.get("sent", 1)),
    }


def figures(plans: list[dict]) -> dict:
    return {
        "runs": [
            {
                "planning_ms": plan["Planning Time"],
                "execution_ms": plan["Execution Time"],
                "buffers": measurement.buffers(plan["Plan"]),
                "not_cached": plan["Plan"].get("Shared Read Blocks", 0),
            }
            for plan in plans
        ],
        "plan": measurement.median_run(plans) if plans else None,
        "plan_varied": len({measurement.shape(plan["Plan"]) for plan in plans}) > 1,
        "timed_out": not plans,
    }


if __name__ == "__main__":
    measurement.run(main, "snapshot")
