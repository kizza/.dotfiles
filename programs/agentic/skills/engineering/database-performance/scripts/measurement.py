"""What `explain.py`, `snapshot.py` and `compare.py` share: the safeguards, the runs and the arithmetic of a plan.

Not run by itself. The connection is `DATABASE_URL`, else the `PG*` variables, through psql.
"""

from __future__ import annotations

import argparse
import json
import os
import re
import subprocess
import sys
from pathlib import Path

USAGE = 64  # EX_USAGE
PLAN_MARKER = "-- plan --"
SETUP_MARKER = "-- setup --"
CONDITIONS = ("Index Cond", "Recheck Cond", "Hash Cond", "Merge Cond", "Join Filter", "Filter", "Sort Key", "Group Key")
ENDS_TRANSACTION = re.compile(r"\s*(begin|start|commit|end|rollback|abort|prepare\s+transaction)\b", re.IGNORECASE)
QUOTED = re.compile(
    r"""--[^\n]*|/\*.*?\*/|\$([A-Za-z_]\w*|)\$.*?\$\1\$|\b[eE]'(?:[^'\\]|\\.|'')*'|'(?:[^']|'')*'|"(?:[^"]|"")*\"""",
    re.DOTALL,
)
INDEXES_BUILT = """
SELECT relname || ' ' || pg_size_pretty(pg_relation_size(oid))
FROM pg_class WHERE relkind = 'i' AND relname NOT LIKE 'pg_toast%' AND xmin = pg_current_xact_id()::xid ORDER BY relname
"""


class Refused(Exception):
    """What was asked for is unsafe or cannot be measured."""


class Failed(Exception):
    """psql or Postgres reported an error."""


class TimedOut(Failed):
    """The statement reached its statement_timeout."""


def add_arguments(parser: argparse.ArgumentParser) -> None:
    parser.add_argument("--database", required=True, help="the database this is meant to run in; any other is refused")
    parser.add_argument("--runs", type=int, default=5, help="runs, the warm-up included (default 5, at least 2)")
    parser.add_argument("--timeout", default="10s", help="statement_timeout for each statement (default 10s)")
    parser.add_argument("--setup", type=Path, help="file of SQL to run before the statement in each transaction")
    parser.add_argument(
        "--setup-once",
        action="store_true",
        help="run the setup once, and every run after it in the same transaction: for an index, which each run would "
        "otherwise build again. Its locks last until the rollback at the end",
    )
    parser.add_argument("--write", action="store_true", help="allow writes; they are still rolled back")


def check(arguments: argparse.Namespace, statement_files: list[Path]) -> tuple[list[str], str]:
    """The text of each statement file and of the setup, once both are known to be safe to run."""
    if arguments.runs < 2:
        raise Refused("--runs must be at least 2: the first is the warm-up")
    if arguments.setup_once and not arguments.setup:
        raise Refused("--setup-once needs a --setup")
    setup = arguments.setup.read_text() if arguments.setup else ""
    texts = [file.read_text() for file in statement_files]
    for file, text in zip(statement_files, texts):
        if len(statements(text)) != 1:
            raise Refused(f"{file} must have exactly one statement")
    if any(ENDS_TRANSACTION.match(each) for text in [setup, *texts] for each in statements(text)):
        raise Refused("the script opens the transaction and rolls it back: leave transaction statements out")
    return texts, setup


def statements(sql: str) -> list[str]:
    """The statements in the text, comments and quoted text blanked so that a semicolon inside one does not count."""
    return [each for each in QUOTED.sub(" ? ", without_comments(sql)).split(";") if each.strip()]


def without_comments(sql: str) -> str:
    return QUOTED.sub(lambda match: " " if match.group().startswith(("--", "/*")) else match.group(), sql)


def connect(expected: str) -> tuple[str, str]:
    """The database and the server's version, refusing any database but the expected one."""
    database, version = psql("SELECT current_database() || ' ' || current_setting('server_version')").split()[:2]
    if database != expected:
        raise Refused(f"connected to {database}, not {expected}")
    return database, version


def psql(*commands: str) -> str:
    # each command is an argument of its own, which psql sends as it is: no backslash commands, no variables
    invocation = ["psql", "-X", "-q", "-A", "-t", "-v", "ON_ERROR_STOP=1"]
    if os.environ.get("DATABASE_URL"):
        invocation += ["-d", os.environ["DATABASE_URL"]]
    for command in commands:
        invocation += ["-c", command]
    try:
        finished = subprocess.run(invocation, capture_output=True, text=True)
    except OSError as failure:  # psql missing, or a statement longer than an argument may be
        raise Failed(f"psql did not start: {failure.strerror}. A statement with a long list of ids needs a shorter one")
    if finished.returncode != 0:
        message = finished.stderr.strip()
        raise TimedOut(message) if "due to statement timeout" in message else Failed(message)
    return finished.stdout


def measure(texts: list[str], setup: str, arguments: argparse.Namespace) -> tuple[list[list[dict]], str]:
    """The plans of each statement, a plan for each run, and a line on the setup when it ran once."""
    timeout = f"SET LOCAL statement_timeout = '{quoted(arguments.timeout)}'"
    begin = "BEGIN" if arguments.write else "BEGIN READ ONLY"
    prepare = ["\n" + setup] if statements(setup) else []
    if not arguments.setup_once:
        runs = [[begin, timeout, *prepare, *explain(text, arguments.write), "ROLLBACK"] for text in texts]
        printed = psql(*(command for run in runs for command in run * arguments.runs))
        return by_statement(printed, arguments.runs), ""

    clock = f"SELECT '{SETUP_MARKER}' || extract(epoch FROM clock_timestamp())"
    commands = [begin, "SET LOCAL lock_timeout = '2s'", timeout, clock, *prepare, clock, INDEXES_BUILT]
    for text in texts:
        run = ["SAVEPOINT before_run", timeout, *explain(text, arguments.write), "ROLLBACK TO before_run"]
        commands += run * arguments.runs
    printed = psql(*commands, "ROLLBACK")
    return by_statement(printed, arguments.runs), setup_line(printed)


def quoted(value: str) -> str:
    return value.replace("'", "''")


def explain(text: str, write: bool) -> list[str]:
    options = "ANALYZE, BUFFERS, SETTINGS, FORMAT JSON" + (", WAL" if write else "")
    return [f"SELECT '{PLAN_MARKER}'", f"EXPLAIN ({options})\n{text}"]


def by_statement(printed: str, runs: int) -> list[list[dict]]:
    outputs = printed.split(PLAN_MARKER)[1:]
    plans = [json.JSONDecoder().raw_decode(output.lstrip())[0][0] for output in outputs]
    return [plans[start : start + runs] for start in range(0, len(plans), runs)]


def setup_line(printed: str) -> str:
    _, started, after = printed.split(PLAN_MARKER)[0].split(SETUP_MARKER)
    finished, *indexes = after.strip().splitlines()
    line = f"setup: {(float(finished) - float(started.split()[0])) * 1000:,.0f} ms"
    return line + "".join(f", {index}" for index in indexes)


def median_run(plans: list[dict]) -> dict:
    """The warm run with the median execution time."""
    warm = sorted(plans[1:], key=lambda plan: plan["Execution Time"])
    return warm[len(warm) // 2]


def print_nodes(plan: dict) -> None:
    print(f"{'self ms':>10} {'loops':>9} {'estimated':>11} {'actual':>11} {'apart':>7} {'buffers':>9}  node")
    rows = list(nodes(plan["Plan"]))
    for row in rows:
        print(row)
    if any(row.split()[0].endswith("*") for row in rows):
        print("\n* below a Gather: time added up across processes, so it can exceed the execution time")
    for trigger in plan.get("Triggers", []):
        name = trigger.get("Constraint Name") or trigger["Trigger Name"]
        print(f"\ntrigger {name}: {trigger['Time']:.3f} ms, {trigger['Calls']} calls")
    if "WAL Bytes" in plan["Plan"]:
        print(f"\nWAL: {plan['Plan']['WAL Records']:,} records, {plan['Plan']['WAL Bytes']:,} bytes")
    if plan.get("Settings"):
        print("\nsettings: " + ", ".join(f"{name} = {value}" for name, value in plan["Settings"].items()))


def nodes(node: dict, depth: int = 0, parallel: bool = False):
    """A line for each node, parents first, each followed by its conditions."""
    children = node.get("Plans", [])
    gathers = node["Node Type"].startswith("Gather")
    loops = node["Actual Loops"]
    processes = node.get("Workers Launched", 0) + 1 if gathers else 1
    # clamped: an InitPlan is listed under one node and can be run by another, whose time then includes it
    self_ms = max(spent(node) - sum(spent(child) for child in children) / processes, 0)
    self_buffers = max(buffers(node) - sum(buffers(child) for child in children), 0)
    estimated, actual = node["Plan Rows"] * loops, node["Actual Rows"] * loops

    figures = f"{self_ms:.3f}{'*' if parallel else ''}"
    margin = "  " * depth
    if loops == 0:
        yield f"{'-':>10} {0:>9} {'-':>11} {'-':>11} {'-':>7} {'-':>9}  {margin}{label(node)}, never executed"
    else:
        yield (
            f"{figures:>10} {loops:>9,} {estimated:>11,.0f} {actual:>11,.0f} {apart(estimated, actual):>6.0f}x "
            f"{self_buffers:>9,}  {margin}{label(node)}"
        )
    for detail in details(node):
        yield f"{'':>63}{margin}  {detail}"
    for child in children:
        yield from nodes(child, depth + 1, parallel or gathers)


def spent(node: dict) -> float:
    return node["Actual Total Time"] * node["Actual Loops"]


def buffers(node: dict) -> int:
    return sum(node.get(f"{kind} Blocks", 0) for kind in ("Shared Hit", "Shared Read", "Local Hit", "Local Read"))


def apart(estimated: float, actual: float) -> float:
    larger, smaller = max(estimated, actual, 1), max(min(estimated, actual), 1)
    return larger / smaller


def label(node: dict) -> str:
    text = node["Node Type"]
    if node.get("Join Type", "Inner") != "Inner":
        text += f" ({node['Join Type']})"
    if node["Node Type"] == "ModifyTable":
        text = node["Operation"]
    if "Index Name" in node:
        text += f" using {node['Index Name']}"
    if "Relation Name" in node:
        text += f" on {node['Relation Name']}"
    if "CTE Name" in node:
        text += f" on {node['CTE Name']}"
    if "Subplan Name" in node:
        text = f"{node['Subplan Name']}: {text}"
    return text


def details(node: dict):
    for condition in CONDITIONS:
        if condition in node:
            value = node[condition]
            yield f"{condition}: {', '.join(value) if isinstance(value, list) else value}"
    removed = node.get("Rows Removed by Filter", 0) + node.get("Rows Removed by Join Filter", 0)
    if removed:
        yield f"Rows removed: {removed * node['Actual Loops']:,.0f}"
    if node.get("Heap Fetches"):
        yield f"Heap fetches: {node['Heap Fetches']:,}"
    if node.get("Sort Space Type") == "Disk" or node.get("Hash Batches", 1) > 1 or node.get("Disk Usage"):
        yield f"Spilled to disk: {node.get('Temp Written Blocks', 0):,} temporary pages written, children included"


def shape(node: dict) -> tuple:
    """The nodes, their indexes and tables, in join order. Costs, times and rows are left out."""
    return (label(node), *(shape(child) for child in node.get("Plans", [])))


def worst_apart(node: dict) -> float:
    loops = node["Actual Loops"]
    here = apart(node["Plan Rows"] * loops, node["Actual Rows"] * loops) if loops else 1
    return max([here, *(worst_apart(child) for child in node.get("Plans", []))])


def rows(node: dict) -> float:
    """The rows returned, or for a write that returns none, the rows it wrote."""
    if node["Node Type"] == "ModifyTable" and not node["Actual Rows"] and node.get("Plans"):
        return rows(node["Plans"][0])
    return node["Actual Rows"] * node["Actual Loops"]


def run(main, name: str) -> None:
    """Exit with the script's own status, or say why it could not run."""
    try:
        sys.exit(main())
    except (Refused, OSError) as refusal:
        print(f"{name}: {refusal}", file=sys.stderr)
        sys.exit(USAGE)
    except Failed as failure:
        sys.exit(f"{name}: {failure}")
