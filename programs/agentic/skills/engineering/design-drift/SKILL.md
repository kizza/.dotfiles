---
name: design-drift
description: >
  Find one small, obvious place where the app has drifted from its own style guide — a date format, a casing rule,
  a confirmation's wording — and fix it at its seam as one draft pull request, in its own worktree, shaped so a
  reviewer approves it in a minute: the change as a diff, the guide's rule quoted, before and after screenshots, and
  where it shows and where it doesn't. Use on "design drift", "find the next drift", "another style guide PR", or
  when handed a style guide and asked to bring the code into line with it. One run, one pull request. It asks rather
  than decides whenever the guide or the code leaves room for argument. In the workflow charter's terms it is a
  ratchet: work drawn from a rule and the code, not from a card.
---

# Design drift

Most drift from a style guide was never a decision. A format was written before the guide existed, or copied from a neighbour, and nobody looked again. Each fix is too small to schedule, so none of them get done. This skill fixes them one at a time: each pull request is small enough that the reviewer's only response is "yes, obviously", and enough of them add up to an app that reads as if one person wrote it.

## The style guide

The guide comes from the conversation: a link, a pasted page, a document named in passing. If its location can be worked out from the context or from the effort note (below), use that. If it can't, ask; don't guess at a guide. Read the whole guide before surveying any code, including its open comment threads, which mark rules still in dispute.

## What makes a slice

All five, or it isn't a slice:

- **One rule, one seam.** A single rule from the guide, broken at a single shared definition: a named format, a translation key, a component's default. Change the seam rather than each call site, so every screen moves together and the diff stays small.
- **No design call.** The guide already gives the answer. If the fix needs a conversation, it isn't a slice yet.
- **Sized.** Count the call sites before choosing. A few dozen screens is fine when only punctuation moves.
- **Display only.** Every caller renders something a person reads. Nothing exported, serialised, mailed, queued or used in a filename.
- **Seen.** One real screen shows it, so before and after screenshots can be taken.

Prefer the candidate that breaks the most rules for the fewest call sites. That ratio is what makes approval easy.

## Ask, don't decide

Stop and ask, giving the evidence and a recommendation, when any of these apply:

- **The guide is ambiguous.** The rule is unclear, marked as undecided, or has an open comment thread against it.
- **A caller is data-facing.** An export, API, serialiser, mailer, job or filename reaches the seam. Offer to split the display callers from the data ones.
- **The blast radius is large.** More than about 50 call sites. Offer to split it by area of the app.
- **The app disagrees with the guide.** The non-conforming style is the majority in the code, so following the guide will feel like churn. The guide may be the thing that's wrong; quote the rule and let the human decide.

Everything else is decided by the guide, so continue without asking.

## Steps

1. **Read the effort note**, `Design drift.md`, if it exists (see below). Its backlog may already name the next slice.
2. **Survey.** Read the seam before the call sites. Shared format definitions usually show their output in a comment, so the whole surface reads in minutes. Specs are the cheapest place to find drift: an exact rendered string in an assertion is drift written down.
3. **Choose one slice** and say in a line why it beats the others. Count its call sites, and sort every caller into display and data.
4. **Make a worktree** off the main branch through the `worktrees` skill. Never build in the human's checkout.
5. **Change the seam** and every spec that pins its old output. Specs pin it in two ways, and each needs its own grep:
   - **The old output as a literal**, found by a pattern for the old shape
   - **The old format rebuilt by hand**, found by its format string Run every spec file both greps find before the first push. CI is where you learn you missed one, and it's slow.
6. **Screenshot one real screen**, before and after. Use the repo's browser test harness in a throwaway spec outside the repo, run once with the change stashed and once with it applied, so neither needs seed data or a login:
   - Pin every clock and time zone: the record's timestamp to a literal, and the viewer's zone, since pages often render in the viewer's zone and factories may pick one at random. Otherwise before and after show different values
   - Before the capture, wrap the changed text in a highlight with an outline. Match it by pattern rather than exact string, so one script serves both runs
   - Crop to the component that changed
   - A fresh worktree may lack built assets. Check the repo's notes for how to provide them rather than building from scratch
7. **Commit** through the `commit` skill: one commit, the seam and its specs together.
8. **Open a draft pull request** through the `pr` skill, in the shape below, with the screenshots uploaded.
9. **Update the effort note**, then hand over: the pull request's title and link, the worktree's path, and anything that was asked or left open.

## The pull request

````markdown
## Highlights
Brings `<seam>` into line with the [style guide](<link>)'s <rule area>
```diff
- <old rendered output>
+ <new rendered output>
```

## What the style guide says
<the guide's own rule, quoted or as its table rows, with its examples>

## What the current format breaks
| Rule | Before | After |
|---|---|---|
| <one row per rule broken> | | |

## Where it shows up
<which callers reach the seam, and when, e.g. "any timestamp older than 24 hours">
- **<kind of place>:** <what the reader sees there>

## Where it doesn't
- **<exports / APIs / mailers / jobs / filenames>:** <why each is untouched>

## Discussion
- <one or two bullets at most: what this is the first of, or what was deliberately left out>

## Screenshots & GIFs
| Before | After |
|---|---|
| <img …> | <img …> |
````

- **Group "Where it shows up" by kind of place, not by file.** It answers the reviewer's real worry, whether this reaches data, at a glance.
- **Quote the guide; don't paraphrase it.** The reviewer is approving alignment with the rule as written.
- **Keep the before and after in the `diff` block.** No separate Before and After bullets.

## The effort note

The pile lives in the effort note `Design drift.md` in the work vault, through the `obsidian` skill: the guide's link, a backlog of found drift with call-site counts, open questions, and lessons. Each run:

- Strike the shipped slice from the backlog and link its pull request
- Add any new drift found while surveying
- Move anything that needed a human decision to Open questions
- Add a lesson only when this run taught something the skill and note don't already say

If no effort note exists yet, ask before creating one.
