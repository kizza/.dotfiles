---
name: smoke-test
description: >-
  A smoke test after the fact: checks whether any error Datadog has started seeing in production was
  plausibly caused by a pull request Keiran merged in the last few days. Each run reads his recent merges,
  reads the Error Tracking issues first seen or regressed since the oldest of them, rules out every pairing
  whose merge commit was not yet deployed when the error first appeared, and judges the rest against the
  pull request's diff. Read-only, quiet when nothing is new. Use on "smoke test", "did my merges break
  anything", "check Datadog against my PRs", and as `/loop 15m /smoke-test` to keep watching.
---

# Smoke test my merges

Each run answers one question: **has anything I merged lately started erroring in production?** It is
quiet unless the answer may be yes.

## How to run it

```
/smoke-test            # one pass over merges from the last 3 days
/smoke-test 1          # look back 1 day instead
/loop 15m /smoke-test  # repeat every 15 minutes until the session closes
```

`/loop` wraps the skill, not the other way round. The loop stops when the session closes, and that is fine:
start it after a merge and leave it running for the afternoon.

## Budget

A run that finds nothing new must be cheap, because most runs will. Hold to this order and stop early:

1. If there are no merges in the window, say so in one line and stop.
2. If no issue survives the deploy check in step 4, say so in one line and stop.
3. Fetch an issue's stack trace or a PR's diff only for pairings that survive the deploy check.

## Each run

All commands run from `~/Code/lookout`.

1. **Refresh main** so the deploy SHAs resolve: `git fetch origin main --quiet`.

2. **My merges in the window** (default 3 days, or the number of days passed as the argument):

   ```sh
   gh pr list --author @me --state merged --search "merged:>=<YYYY-MM-DD>" \
     --json number,title,url,mergedAt,mergeCommit,files --limit 30
   ```

3. **Production issues since the oldest merge.** Load the `datadog/error-tracking` skill once per session,
   then call `search_datadog_error_tracking_issues` with:

   - `query: "service:tlw-lookout env:production"`. Without `env:production` a second deploy with short SHAs
     and `/rails/` paths leaks in.
   - `persona: BACKEND`, `order_by: FIRST_SEEN`, `from` set to the oldest `mergedAt`.
   - `includes: ["timing", "location", "regression", "total_count", "issue_url"]`.

   `from` matches issues that *occurred* in the window, not ones that *started* there. Keep an issue only
   when its `first_seen` is at or after the oldest `mergedAt`, or when it is marked as a regression.

4. **Deploy check.** `first_seen_version` is the full SHA production ran when the issue first appeared. A
   pull request can only have caused the issue when its merge commit was already deployed:

   ```sh
   git merge-base --is-ancestor <mergeCommit.oid> <first_seen_version>
   ```

   A non-zero exit clears that pairing. An issue with no surviving pairing is cleared outright. If the SHA
   does not resolve, mark the pairing as unknown rather than guessing.

   This check is per issue. Don't work out or report whether a merge is live yet: treat merged as deployed,
   since production follows main within minutes. Never read the deploy from an issue's `last_seen_version`,
   which only says when that error last fired. If Keiran asks what production runs, make one
   `aggregate_spans` call over `now-10m` grouped by `@version`; the bare `version` field returns no buckets.

5. **Skip what has been judged.** Read the state file at
   `${XDG_STATE_HOME:-$HOME/.local/state}/smoke-test/judged.json`, which maps `issue_id` to its verdict.
   Re-judge an issue only when it appears there as `unrelated` and a new merge has since entered the window.

6. **Judge each surviving pairing.** Fetch the issue with `get_datadog_error_tracking_issue` and the diff
   with `gh pr diff <number>`. The issue tool can come back empty at any `max_tokens`. If it does, judge from
   the search result's `file_path` and `function_name`, reading that file at `first_seen_version` with
   `git show <first_seen_version>:<path>`. Judge it on:

   - **Frames:** does any stack frame sit in a file the PR changed, or call a method it renamed, removed or
     changed the signature of?
   - **Message:** does the error name a constant, method, column or enum the PR touched?
   - **Timing:** did the issue first appear in the first deploy that included the merge? Use
     `git log --oneline <mergeCommit>..<first_seen_version>` for how far after the merge it landed.

   Give one verdict:

   - **likely**: a frame or the message touches the diff, and the timing fits.
   - **possible**: the timing fits and the code is adjacent (same model, concern or caller), but nothing in
     the diff is named.
   - **unrelated**: deployed, but nothing connects them, such as a third-party timeout or a gem frame with no
     app caller the PR touched.

7. **Record** every verdict, including `unrelated`, in the state file so the next run skips it. Create the
   file and its folder if they are missing. Drop entries older than 7 days.

8. **Report.**

   - Nothing new: one line, such as `Smoke test 14:15: 3 merges, 0 new issues.`
   - Any new `likely` or `possible`: a short table with the PR title and link, the error class and message,
     the issue link, the verdict, and one line on why. Then alert, both out loud and on screen, once per run
     however many pairings it found:

     ```sh
     piper_say 'Heads up. There may be a Datadog error from your work to look at.'
     osascript -e 'display notification "<PR title>: <error class>" with title "Smoke test: possible regression" subtitle "<verdict>" sound name "Sosumi"'
     ```

     The title and the `Sosumi` sound keep it apart from the soundless notification behind a permission
     prompt. An `unrelated` or `unknown` verdict never alerts.

   Name pull requests by title, not number.

## Limits

- **Read-only.** Never comment on, assign or resolve a Datadog issue, and never touch the pull request.
- **No fixes.** A `likely` verdict is a lead, not a diagnosis. Point at the frame and the diff line, and
  leave the workup to Keiran.
- **Production only.** Staging and the second deploy are out of scope.
