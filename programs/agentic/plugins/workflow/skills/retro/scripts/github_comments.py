#!/usr/bin/env python3
"""Comments left on the human's own pull requests since a date, one JSON line each in the shape of a remark.

    python3 -I github_comments.py 2026-12-01 > comments.jsonl

Read from GitHub through `gh` and stored nowhere. A retro reads them beside the remarks archive:

1. every pull request they authored that was updated since the date, in any repository
2. each review thread becomes one record, from its first comment: `about` is the code it was left on
3. each review body and plain comment becomes one record: `about` is the pull request
4. the human's own comments are not records; a reply of theirs is the thread's resolution
"""

import argparse
import json
import subprocess
import sys
from typing import Optional

PULL_REQUEST = """
query($owner: String!, $name: String!, $number: Int!) {
  viewer { login }
  repository(owner: $owner, name: $name) {
    pullRequest(number: $number) {
      reviewThreads(first: 100) {
        nodes {
          isResolved isOutdated path line originalLine
          comments(first: 50) { nodes { author { login } createdAt body diffHunk } }
        }
      }
      reviews(first: 100) { nodes { author { login } submittedAt body } }
      comments(first: 100) { nodes { author { login } createdAt body } }
    }
  }
}
"""
SNAPSHOT_LINES = 3


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("since")
    arguments = parser.parse_args()

    for pull_request in pull_requests(arguments.since):
        for record in records(pull_request):
            if record["created_at"] >= arguments.since:
                print(json.dumps(record))


def pull_requests(since: str) -> list[dict]:
    found = gh("search", "prs", "--author", "@me", "--updated", f">={since}", "--limit", "1000", "--json", "number,repository")
    return [{"repository": item["repository"]["nameWithOwner"], "number": item["number"]} for item in found]


def records(pull_request: dict):
    owner, name = pull_request["repository"].split("/")
    data = gh(
        "api", "graphql", "-f", f"query={PULL_REQUEST}",
        "-f", f"owner={owner}", "-f", f"name={name}", "-F", f"number={pull_request['number']}",
    )["data"]
    human = data["viewer"]["login"]
    found = data["repository"]["pullRequest"]

    for thread in found["reviewThreads"]["nodes"]:
        record = thread_record(thread, human, name)
        if record:
            yield record
    for review in found["reviews"]["nodes"]:
        if review["body"] and login(review) != human:
            yield comment_record(review, review["submittedAt"], name, pull_request["number"])
    for comment in found["comments"]["nodes"]:
        if login(comment) != human:
            yield comment_record(comment, comment["createdAt"], name, pull_request["number"])


def thread_record(thread: dict, human: str, repository: str) -> Optional[dict]:
    comments = thread["comments"]["nodes"]
    if not comments or login(comments[0]) == human:
        return None

    first = comments[0]
    line = thread["line"] or thread["originalLine"]
    record = {
        "author": author(first),
        "created_at": first["createdAt"],
        "comment": first["body"],
        "about": {
            "type": "code",
            "repository": repository,
            "file": thread["path"],
            "line": line,
            "end_line": line,
            "snapshot": first["diffHunk"].splitlines()[-SNAPSHOT_LINES:],
        },
    }
    resolution = thread_resolution(thread, human)
    if resolution:
        record["resolution"] = resolution
    return record


def thread_resolution(thread: dict, human: str) -> Optional[dict]:
    replies = [comment for comment in thread["comments"]["nodes"][1:] if login(comment) == human]
    if replies:
        return {"type": "answered", "message": replies[-1]["body"], "at": replies[-1]["createdAt"]}
    if thread["isResolved"]:
        return {"type": "answered"}
    if thread["isOutdated"]:
        return {"type": "stale"}
    return None


def comment_record(comment: dict, created_at: str, repository: str, number: int) -> dict:
    return {
        "author": author(comment),
        "created_at": created_at,
        "comment": comment["body"],
        "about": {"type": "pull request", "repository": repository, "number": number},
    }


def author(comment: dict) -> str:
    name = login(comment)
    if name.lower().startswith("copilot"):
        return "copilot"
    return name


def login(comment: dict) -> str:
    return (comment["author"] or {}).get("login", "ghost")  # a deleted account has no author


def gh(*arguments: str):
    return json.loads(subprocess.run(["gh", *arguments], check=True, capture_output=True, text=True).stdout)


if __name__ == "__main__":
    sys.exit(main())
