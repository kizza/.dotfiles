#!/usr/bin/env python3
"""Turn a model tier into the model a harness runs it on.

The skills ask for a tier — judgement, craft, coordination, errand — and `models.json` at the plugin's root is
the one place that says which model that is, per harness. It is read from the live checkout on every call, so
moving a tier to another model takes an edit and no rebuild.

    workflow-model craft                    the flags that start a session at that tier
    workflow-model craft --json             the tier's model and effort, for a subagent's call
    workflow-model craft --harness <name>   for a harness other than claude
"""

from __future__ import annotations

import argparse
import json
import os
import sys
from pathlib import Path

MODELS_FILE = Path(os.environ.get("WORKFLOW_MODELS") or Path.home() / ".dotfiles/programs/agentic/plugins/workflow/models.json")
UNKNOWN = 64  # EX_USAGE


def main() -> int:
    parser = argparse.ArgumentParser(description=__doc__.split("\n\n")[0])
    parser.add_argument("tier")
    parser.add_argument("--json", action="store_true")
    parser.add_argument("--harness", default="claude")
    arguments = parser.parse_args()

    harness = harnesses().get(arguments.harness)
    if harness is None:
        return unknown(f"no harness {arguments.harness!r} in {MODELS_FILE}")
    tier = harness["tiers"].get(arguments.tier)
    if tier is None:
        return unknown(f"no model tier {arguments.tier!r} for {arguments.harness}: {', '.join(harness['tiers'])}")

    if arguments.json:
        print(json.dumps(tier))
        return 0
    print(harness["launch"].format(**tier))
    return 0


def harnesses() -> dict:
    try:
        return json.loads(MODELS_FILE.read_text())
    except (OSError, json.JSONDecodeError) as failure:
        sys.exit(f"workflow-model: {MODELS_FILE}: {failure}")


def unknown(message: str) -> int:
    print(f"workflow-model: {message}", file=sys.stderr)
    return UNKNOWN


if __name__ == "__main__":
    sys.exit(main())
