#!/usr/bin/env python3
"""Compare two labels of snapshots, a row and a verdict for each query. It reads files, never a database.

    scripts/compare.py <pass>                          before with after
    scripts/compare.py <pass> before with-index        any two labels snapshot.py wrote
    scripts/compare.py <pass> --plans                  and both plans of each query whose plan changed
    scripts/compare.py <pass> --json                   the same comparison for a program to read

The table is Markdown:

    sent           how often the statement was sent, as capture.rb counted it
    plan           same, or changed: other nodes, indexes, tables or join order. Costs are ignored
    buffers        the median of the warm runs
    execution ms   the median of the warm runs
    rows           returned, or written by a write that returns none
    apart          the worst ratio between estimated and actual rows, of any node. A node below a LIMIT or an EXISTS
                   stops early, so check with explain.py which node it is

A regression is significant when a figure grows to at least --ratio times what it was and also by at least its floor:

    --buffers         pages, for one execution. The first figure to read, as it barely changes between runs
    --milliseconds    and only when the fastest warm run after is slower than the slowest before
    --sent            how many more times the statement is sent

A statement that times out only in the second label is significant. One that exists only in the second is compared with
zero, so the floors decide. More or fewer rows is reported, and is not significant by itself.

Exit status: 0 when nothing is significant, 1 when something is, 64 when the comparison could not be made.
"""

from __future__ import annotations

import argparse
import json
import statistics
from pathlib import Path

import measurement

SIGNIFICANT = 1
NOTHING = {"sent": 0, "timed_out": None, "buffers": 0, "execution_ms": 0, "slowest_ms": 0}


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    parser.add_argument("directory", type=Path, metavar="pass", help="the directory given to snapshot.py")
    parser.add_argument("before", nargs="?", default="before", help="the first label (default before)")
    parser.add_argument("after", nargs="?", default="after", help="the second label (default after)")
    parser.add_argument("--ratio", type=float, default=1.5, help="growth that is significant (default 1.5)")
    parser.add_argument("--buffers", type=float, default=1000, help="floor in pages of 8 kB (default 1000)")
    parser.add_argument("--milliseconds", type=float, default=50, help="floor in execution time (default 50)")
    parser.add_argument("--sent", type=float, default=5, help="floor in times sent (default 5)")
    parser.add_argument("--plans", action="store_true", help="print both plans where the plan changed")
    parser.add_argument("--json", action="store_true", help="print JSON in place of the table")
    arguments = parser.parse_args()

    before, after = (load(arguments.directory, each) for each in (arguments.before, arguments.after))
    names = sorted(before.keys() | after.keys())
    queries = [comparison(name, before.get(name), after.get(name), arguments) for name in names]
    differences = measured_differently(before, after)
    significant = any(query["significant"] for query in queries)

    if arguments.json:
        print(json.dumps({"significant": significant, "differences": differences, "queries": queries}, indent=1))
        return SIGNIFICANT if significant else 0
    for label, snapshots in ((arguments.before, before), (arguments.after, after)):
        print(f"{label}: commit {', '.join(values(snapshots, 'commit'))}")
    for difference in differences:
        print(f"NOT ALIKE: {difference}")
    print_table(queries)
    if arguments.plans:
        print_plans(queries, before, after, arguments)
    return SIGNIFICANT if significant else 0


def load(directory: Path, label: str) -> dict[str, dict]:
    files = sorted((directory / "snapshots" / label).glob("*.json"))
    if not files:
        labels = sorted(path.name for path in (directory / "snapshots").glob("*") if path.is_dir())
        found = ", ".join(labels) or "none"
        raise measurement.Refused(f"no snapshots labelled {label} in {directory}. Labels: {found}")
    try:
        return {file.stem: json.loads(file.read_text()) for file in files}
    except json.JSONDecodeError as failure:
        raise measurement.Refused(f"a snapshot labelled {label} is not JSON: {failure}")


def comparison(name: str, before: dict | None, after: dict | None, arguments: argparse.Namespace) -> dict:
    was, now = summary(before), summary(after)
    both_planned = bool(before and after and before["plan"] and after["plan"])
    plan_changed = shape(before) != shape(after) if both_planned else None
    worse = growths(was, now, arguments)
    better = growths(now, was, arguments)
    return {
        "name": name,
        "significant": bool(worse),
        "verdict": verdict(was, now, plan_changed, worse, better),
        "statement_changed": bool(before and after) and before["statement"] != after["statement"],
        "plan_changed": plan_changed,
        "before": was,
        "after": now,
    }


def summary(snapshot: dict | None) -> dict | None:
    if snapshot is None:
        return None
    if snapshot["timed_out"]:
        return {"sent": snapshot["sent"], "timed_out": snapshot["timeout"]}
    warm = snapshot["runs"][1:]
    times = [run["execution_ms"] for run in warm]
    root = snapshot["plan"]["Plan"]
    return {
        "sent": snapshot["sent"],
        "timed_out": None,
        "buffers": statistics.median(run["buffers"] for run in warm),
        "execution_ms": statistics.median(times),
        "fastest_ms": min(times),
        "slowest_ms": max(times),
        "planning_ms": statistics.median(run["planning_ms"] for run in warm),
        "rows": measurement.rows(root),
        "worst_apart": measurement.worst_apart(root),
        "plan_varied": snapshot["plan_varied"],
    }


def shape(snapshot: dict) -> tuple:
    return measurement.shape(snapshot["plan"]["Plan"])


def growths(was: dict | None, now: dict | None, arguments: argparse.Namespace) -> list[str]:
    """The figures that grew significantly from the first summary to the second. A missing first one is all zeros."""
    if now is None:
        return []
    was = was or NOTHING

    def grew(figure: str, floor: float) -> bool:
        return now[figure] >= was[figure] * arguments.ratio and now[figure] - was[figure] >= floor

    grown = ["sent"] if grew("sent", arguments.sent) else []
    if was["timed_out"]:
        return grown
    if now["timed_out"]:
        return ["timed_out", *grown]
    if grew("buffers", arguments.buffers):
        grown.append("buffers")
    if grew("execution_ms", arguments.milliseconds) and now["fastest_ms"] > was["slowest_ms"]:
        grown.append("execution_ms")
    return grown


def verdict(was: dict | None, now: dict | None, plan_changed: bool | None, worse: list, better: list) -> str:
    if now is None:
        return "no longer sent"
    notes = []
    if worse:
        notes.append("REGRESSION: " + ", ".join(change(figure, was or NOTHING, now) for figure in worse))
    if was is None:
        return "; ".join([*notes, "a new query"])
    if better:
        notes.append("improved: " + ", ".join(change(figure, was, now) for figure in better))
    if was["timed_out"] and now["timed_out"]:
        notes.append("timed out in both")
    notes = notes or ["no significant change"]
    if plan_changed:
        notes.append("the plan changed")
    if not was["timed_out"] and not now["timed_out"] and was["rows"] != now["rows"]:
        notes.append(change("rows", was, now))
    return "; ".join(notes)


def change(figure: str, was: dict, now: dict) -> str:
    if figure == "timed_out":
        return f"timed out at {now['timed_out']}" if now["timed_out"] else f"no longer times out at {was['timed_out']}"
    text = f"{figure.replace('_', ' ')} {number(was[figure])} → {number(now[figure])}"
    smaller, larger = sorted((was[figure], now[figure]))
    if not smaller:
        return text
    return f"{text} ({larger / smaller:,.1f}x)"


def number(value: float) -> str:
    return f"{value:,.0f}" if value >= 100 or value == int(value) else f"{value:,.2f}"


def measured_differently(before: dict[str, dict], after: dict[str, dict]) -> list[str]:
    """What else differs between the two labels, any of which can change a figure by itself."""
    differences = []
    for key in ("database", "server_version", "setup", "write"):
        if values(before, key) != values(after, key):
            differences.append(f"{key.replace('_', ' ')}: {listed(before, key)} and {listed(after, key)}")
    if settings(before) != settings(after):
        first, second = (", ".join(settings(snapshots)) or "none" for snapshots in (before, after))
        differences.append(f"settings: {first} and {second}")
    return differences


def values(snapshots: dict[str, dict], key: str) -> list[str]:
    return sorted({" ".join(str(snapshot[key]).split()) for snapshot in snapshots.values()})


def listed(snapshots: dict[str, dict], key: str) -> str:
    return ", ".join(value or "none" for value in values(snapshots, key))


def settings(snapshots: dict[str, dict]) -> list[str]:
    planned = [snapshot["plan"] for snapshot in snapshots.values() if snapshot["plan"]]
    return sorted({f"{name} = {value}" for plan in planned for name, value in plan.get("Settings", {}).items()})


def print_table(queries: list[dict]) -> None:
    print("\n| query | sent | plan | buffers | execution ms | rows | apart |")
    print("| --- | --- | --- | --- | --- | --- | --- |")
    for query in queries:
        plan = {True: "changed", False: "same", None: "-"}[query["plan_changed"]]
        figures = [cell(query, figure) for figure in ("buffers", "execution_ms", "rows", "worst_apart")]
        print(f"| {' | '.join([query['name'], cell(query, 'sent'), plan, *figures])} |")
    print()
    for query in queries:
        print(f"- {query['name']}: {query['verdict']}")


def cell(query: dict, figure: str) -> str:
    sides = []
    for side in (query["before"], query["after"]):
        if side is None:
            sides.append("-")
        elif figure in side:
            sides.append(number(side[figure]) + ("x" if figure == "worst_apart" else ""))
        else:
            sides.append("timed out")
    return " → ".join(sides)


def print_plans(queries: list[dict], before: dict, after: dict, arguments: argparse.Namespace) -> None:
    for query in queries:
        if not query["plan_changed"]:
            continue
        for label, snapshots in ((arguments.before, before), (arguments.after, after)):
            print(f"\n{query['name']}, {label}\n")
            measurement.print_nodes(snapshots[query["name"]]["plan"])


if __name__ == "__main__":
    measurement.run(main, "compare")
