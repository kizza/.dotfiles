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
- Create the pull request as a DRAFT ONLY
- **Read the live description before replacing it.** Once the draft is open, the author may have edited it on GitHub. Fetch it with `gh pr view <n> --json body -q .body`, make your change on that text rather than a local copy, and check it hasn't moved again before `gh pr edit --body-file`. If an edit was overwritten, the pull request's `userContentEdits` (GraphQL) lists every past version

## Description

A colleague reads it in a minute, before the diff. Three parts, in this order, and nothing else:

- **The goal, one plain sentence.** What this pull request does, said as its title would be with room to breathe: "Invoice each service delivery separately", "Add the pluralised rates to the export".
- **Highlights: what changed and why, two or three bullets of one line each.** The first is the change itself in plain words. No per-file or per-caller list, no commit list, no test or query-count evidence: the diff shows what changed, CI shows it passes, and the specs in the commits are the documentation.
- **Discussion: only what a reviewer cannot get from the diff**, one bullet each, with a link: a decision and the alternative it beat, what is left out and where it goes, anything that touches records that exist today. Omit the section when it is empty. More than five bullets is a smell.

The test, before it is posted: delete every sentence whose fact the diff, the commits or CI already states. What survives is the description.

- **It describes this change alone.** No "part 2 of 4", no links to sibling pull requests, the arc or the plan, unless a reviewer can't judge the change without one. A pull request in a stack reads as if it were the only one; when the human asks for a small set to be linked, one line at the top lists them as pull request links, and the rest reads as if alone.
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

Required whenever the change alters anything a person sees: a view, a component, a stylesheet, an icon, copy on a
screen, a document or export. Before and after, every screen or state that changed, as the `screenshots` skill
makes them: the same crop box both times, the changed element outlined with the rest dimmed, uploaded by the agent
and laid out as a Before | After table under a `## Screenshots` heading. A pull request that changes a screen and
shows no picture of it is not ready to show the author.

Upload them yourself; never leave them for Keiran to drag in. The `screenshots` skill's `scripts/upload` posts
them to GitHub's attachment store and prints the `<img>` tags; its alt names the screen and the state. If the
store ever refuses, commit the images to the PR branch and link them with `?raw=true` rather than falling back
to Finder.
