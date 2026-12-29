---
name: pr-humanity
description: Assess how naturally and clearly a pull request communicates to a reviewer encountering it cold. Review its description, commit messages, commit sequence and diff as a coherent account of a change. Identify unnecessary cognitive effort and recommend the smallest improvements. Not a correctness review.
---

# PR humanity

A pull request is an act of communication with someone who was not there. Its description establishes intent, its commits develop the story, and its diff substantiates it.

A reviewer should spend their mental energy evaluating the solution rather than discovering what the solution is. Distinguish inherent domain complexity from avoidable complexity in how the change is presented.

## Cold reading

Run in a fresh agent without the author's conversation, brief, plan or implementation history. If the current session knows the change, start an independent agent that inherits no conversation:

> Invoke `pr-humanity` on <pull request URL> and return its report. Treat prior knowledge of the change as unknown.

Do not ask the author questions or resolve ambiguities using privileged context. Missing information is a finding. This is not a correctness review; defer defects to `code-reviews`.

## Read progressively

Use `scripts/stage` to reveal the pull request in order:

- `scripts/stage <url> 1` — title and description.
- `scripts/stage <url> 2` — commits, messages and affected files.
- `scripts/stage <url> 3` — diff.
- Stage 4 — repository searches and supporting code, at the PR's head revision.

Before advancing each stage, record:

- What you understand about the change and its purpose.
- What remains unclear and what you would need to find out.
- What this stage corrected about your earlier understanding.

Preserve the initial interpretation. Never revise an earlier reading with knowledge acquired later.

Track the searches, additional files and reinterpretations required to reach understanding. Distinguish stated intent from inferred intent.

## What a reviewer needs to understand

- What problem are we solving, and why?
- What changes in behaviour?
- How does the solution work, and why was it chosen?
- What must remain unchanged?
- What evidence supports the change?
- Where should I begin reviewing?

Record the stage at which each relevant question was sufficiently answered, or whether it remains unanswered.

## Judge the communication

Read the `pr` skill and `commit/references/commit-messages.md` as the house standards. Apply them with judgement, not as a compliance checklist.

### Description

Does it quickly establish the problem, intent and outcome? Does it introduce concepts before relying on them? Are significant decisions, examples and supporting links available where they help understanding?

### Commit messages

Read the commit subjects as an ordered outline of the change. Are they specific, meaningful and distinguishable? Does each message communicate the purpose of its change and any rationale that the diff alone cannot convey?

### Commit sequence

Does each commit establish something intelligible that subsequent commits build upon? Does the sequence progressively reveal the solution, or force the reader to hold unresolved pieces in mind? Look for unnecessary fragmentation, mixed concerns, repetition and fix-up noise.

### Cohesion

Do the description, commits and diff tell the same story at different levels of detail? Does the description orient the reader, the commits explain the progression, and the code confirm the account?

### Language

Prefer natural, direct and concrete writing. Use familiar domain terms, active voice and specific subjects and verbs. Explain unfamiliar concepts before using them. Remove filler, vague abstractions, redundant headings and implementation narration that adds no understanding.

Brevity is valuable only when it preserves meaning. Use examples and visuals where they communicate more effectively than prose.

### Visual evidence

Meaningful visual changes should almost always be accompanied by screenshots. Show before and after where the comparison matters, or individual screens, components and states where these better communicate the outcome.

Judge the need by what visibly changes, not by which files were modified. Not every incidental visual adjustment warrants its own screenshot, but a reviewer should rarely need to run the application to discover how a change looks.

## Recommend improvements

Pair each significant difficulty with the smallest change that would have prevented it.

- Supply the missing or rewritten sentence.
- Rewrite a confusing commit message.
- Show a clearer example, screenshot or before-and-after comparison.
- Propose a more intelligible commit sequence.
- Separate unrelated changes or remove unnecessary churn.

Give concrete replacements rather than generic advice. Do not invent intent or request information that would not have helped your reading.

## Report

Keep the report proportionate to the change.

1. **Verdict:** Ready, needs clarification, or needs restructuring — and why.
2. **Cold understanding:** Your initial summary alongside your final understanding, noting consequential differences.
3. **Reviewer's journey:** Where the important questions were answered and where avoidable effort was required.
4. **Improvements:** The highest-value changes, with concrete examples or replacement wording.

Write as a thoughtful colleague, not a compliance auditor. Format Markdown with one source line per paragraph or list item, without arbitrary hard wrapping.

Report only. Do not modify the PR, rewrite its commits or post comments without permission.

## Principles

- [ISO 24495-1 — Plain language](https://www.iplfederation.org/advancing-standards): Make information relevant, findable, understandable and usable.
- [Google Engineering Practices — Writing good change descriptions](https://google.github.io/eng-practices/review/developer/cl-descriptions.html): Communicate the change, its motivation and the context needed by future readers.
