---
name: pr
description: >
  Push a branch and create a pull request for the finalised work.
---

Push the branch (--force-with-lease only!) and create a pull request for the finalised work.

# Guidelines:

- Read and use a .github/PULL_REQUEST_TEMPLATE.md if available
  - This template can have sections removed or skipped that are not relevant
  - Delete checklist items that do not apply rather than leaving them unticked. "Tested on staging" goes by default — keep it only when the change genuinely needs a staging run before merge
- The "Discussion" context should be a series of bullet points that explain the rationale behind the work, and any noteworthy decisions or trade-offs that were made during development.
  - Less is more! Heavily summarise details to succinct high level details, or specific critical callouts
  - Terse, one or two sentences per bullet point are best
  - More than a dozen bullet points is a smell
- Create the pull request as a DRAFT ONLY
- **Read the live description before replacing it.** Once the draft is open, the author may have edited it on GitHub. Fetch it with `gh pr view <n> --json body -q .body`, make your change on that text rather than a local copy, and check it hasn't moved again before `gh pr edit --body-file`. If an edit was overwritten, the pull request's `userContentEdits` (GraphQL) lists every past version

## Description

- **It describes this change alone.** No "part 2 of 4", no links to sibling pull requests, the arc or the plan, unless a reviewer can't judge the change without one. A pull request in a stack reads as if it were the only one.
- **A before and after goes in a `diff` block**, whether it's rendered text or code. It scans far faster than Before and After bullets:

  ```diff
  - Sun, 25 Oct 2026 2:30 PM
  + Sun 25 Oct 2026, 2:30 pm
  ```

- **Every code mention is backticked**, as `commit/references/commit-messages.md` has it for a commit body: classes, methods, files, flags, spelled as the code spells them.
- **A claim about behaviour links to where it happens.** The link sits under the words that make the claim — the specific behaviour, not the subject or the verb — and points at the declaration that makes it true, not a call site. A permalink with the lines selected, so the click lands on the evidence:

  ```markdown
  `SyncClaimJob` resolves invoices [by their identifier alone](https://github.com/<org>/<repo>/blob/<full sha>/app/jobs/sync_claim_job.rb#L41-L47).
  ```

  Keep the link to the fewest words that name the behaviour, usually a short noun phrase and rarely a whole clause. When a link spans the sentence, the description reads as a wall of URLs:

  ```markdown
  A line is found by the [reference the client sent](…).     <!-- not: A line is [found by the reference the client sent](…). -->
  ```

  Use the full SHA of the pushed branch head (`git rev-parse HEAD`, after the push), never a branch name, so the link survives later commits. Where the reader should see the lines without clicking, put the bare permalink on a line of its own beneath the sentence as well — GitHub renders that as an inline snippet, and does not for a link under text.

  While the draft sits in a stack that is still being rebased, name new code by file and method and link only code on `main`; pin head-SHA links once, when it is marked ready. Every force-push otherwise means rewriting the description.

## Output

Open the new draft pull request via the default browser when complete

## Screenshots

Upload them yourself; never leave them for Keiran to drag in. GitHub's attachment store takes a bearer token (`gh` 2.99+ has `gh pr edit --attach`; this one is older), and the URL it returns embeds in the body like any pasted image:

```bash
REPO_ID=$(gh api repos/<org>/<repo> --jq .id)
curl -s -X POST "https://uploads.github.com/user-attachments/assets?name=before.png&content_type=image/png&repository_id=$REPO_ID" \
  -H "Authorization: Bearer $(gh auth token)" -H "Content-Type: image/png" --data-binary @before.png
# => {"url":"https://github.com/user-attachments/assets/<uuid>"}
```

Embed with `<img alt="…" src="<url>" width="240">` so a small element shot is not stretched, and say in the alt what the reader is looking at. The endpoint is undocumented, so if it ever refuses, commit the images to the PR branch and link them with `?raw=true` rather than falling back to Finder.
