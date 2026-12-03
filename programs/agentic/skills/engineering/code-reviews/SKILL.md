---
name: code-reviews
description: >
  How code is reviewed here — the posture, the lenses to read it through, the bar a finding has to clear, and
  where findings go. Load whenever review is in the air: "review this", "review my branch", "review this PR",
  "look over these changes", a pull request handed over to read, or before calling a change finished.
  Read-only: findings become remarks, and nothing is edited, committed or posted.
---

# Code reviews

**This is context, not a pipeline.** It does not run a review — it tells you how to do one, and hands you the lens to read the change through. Load it, take what the change warrants, and then review in this conversation. Reach for agents only for the correctness pass, the deflation and the rebuttal, which are always forked, and where a change is genuinely too big for one context.

Read `README.md` first for the intent: why review is split into lenses, why the reviewer never edits, and how findings reach `.remarks/`.

## Posture

**Come to approve.** The author has done the work; the review's job is to find what they would want to know before it merges, and to say the rest is sound. Every finding is one of three things, and says which:

- **an oversight** — the outcome needs it, and the code does not do it;
- **a risk** — the change exposes it, and the author has not named it;
- **a refinement** — "have you considered": a decision that could be made better, offered, not required.

What the author has named as known, deferred or temporary is a decision, not a finding. A step towards a larger outcome is judged as a step. CI status, commit granularity that is already reviewable, and tidy-up are not risks, and a review that presents them as risks is read as pedantry and then not read at all.

## Reference files

| File | Read when |
| --- | --- |
| `README.md` | Always, first — the design and the protocol |
| `lenses/intent.md` | Always, second — what the author is going for, written down before any lens |
| `lenses/expression.md` | Reading for how it reads: naming, comments, simplicity, tests |
| `lenses/alignment.md` | Reading for whether new concepts, types and assumptions line up with their neighbours |
| `lenses/guarantees.md` | Reading for what a primitive promises and where the code over-trusts it |
| `lenses/adversarial.md` | Reading for what the change displaces: shadowing, types, side effects, untested outcomes |
| `lenses/counterexample.md` | Reading for the input that breaks what the change adds: write paths, transitions, failure part way |
| `lenses/spec.md` | Reading for whether it builds what was asked |
| `lenses/history.md` | Reading a multi-commit branch as a series, commit by commit |
| `references/pull-request.md` | The target is a pull request, or a branch that is not yours |
| `references/pending-review.md` | Anything is written on a pull request: findings asked for as drafts, or a reply to a comment |
| `references/mechanical-diff.md` | More than about 20 files, or a diff that reads as one change repeated: collapse it to counts first |
| `references/confidence.md` | Deciding whether a finding is worth a remark |

## Reviewing

**1. Establish the target.** Default to the branch's commits ahead of its upstream plus the working tree. A pull request, a ref range, a path or a directory if one is named. Do not guess — if it is ambiguous, ask. If it is a pull request or someone else's branch, read `references/pull-request.md` now. More than about 20 files, or a first screen that reads as the same change again: `references/mechanical-diff.md` collapses it to counts before anything is read.

**2. Read `REVIEW.md`** at the repository root if it exists, and the `CLAUDE.md` files covering the changed paths. `REVIEW.md` outranks everything here on severity, skips and repo-specific checks.

**3. Read for intent, and write the reading.** `lenses/intent.md`, always, before the diff is judged: the outcome, where the change sits, the decisions it makes, the concepts it introduces, the assumptions it rests on. Say what you read it from. The reading opens the report, and every lens below reads through it.

**4. Fork the correctness pass now**, so it runs while you read. Correctness belongs to the built-in `/code-review`, which hunts bugs in its own context. It runs as a background task and its findings arrive late, which is why it gets skipped when it is left to the end: fork it first, with the `Agent` tool, and collect it in step 7. The brief, with the effort and the target filled in:

> Invoke the `code-review` skill through the Skill tool with the arguments `<effort> <target>` — nothing else, no review of your own. The tree under review is `<absolute worktree path>`: run git there with `git -C`, read files under it, and never review the directory you were started in. Wait for its findings, then return them verbatim: every finding as `file:line`, the claim, and the verification it gave. Return "no findings" if it found none. Do not invoke any other review skill and do not spawn agents.

Effort is `high` for anything with behaviour in it, `medium` for a rename or a copy change. The fork does not inherit a worktree: without the path it reviews whatever checkout its cwd lands in. The verbatim no-invoke line in step 6 is for lens agents; this fork is the one agent that is meant to invoke it.

**5. Choose the remaining lenses, and say which and why** in one line before starting. Choose by what the change is, not by habit — an unwanted lens costs attention and returns noise:

- **Expression** — almost always. Cheap, and it is the house standard.
- **Counterexample** — any change with behaviour in it. It builds the record and call sequence that break the new code, following callers and callees out of the diff.
- **Alignment** — whenever the intent reading lists a concept introduced or an assumption made, which is nearly every change that is not a pure fix. It is the lens that finds the neighbour the diff cannot show.
- **Guarantees** — new or changed models, migrations, queries, collections, times, money, background jobs, serialisation, anything concurrent. Skip it for a pure rename or a copy change.
- **Adversarial** — anything that declares into an existing class, such as a `delegate`, a `def`, an association, a concern, a callback or a changed return, or that changes what an existing caller gets. Skip it for a change that only adds new, self-contained files.
- **Spec** — whenever the intent is written down: a Basecamp card, an issue, a commit body, a wireframe. Skip it and say so when there is nothing to check against.
- **History** — a branch of more than one commit that will be read commit by commit. Skip it for a single commit or a branch that will be squashed.
- **Security** — run `/security-review` when the change touches authentication, authorisation, user input, file handling, or anything reaching a log or an external service.

**6. Read the chosen lens files and review here, inline.** One lens at a time, finishing each before the next, so the categories do not compete for attention. Say which lens you are on as you go.

Spawn lens agents only when the change will not fit one context — many files, or a diff long enough that keeping it alongside the lenses would crowd out the reading. Then it is **one agent per lens, one pass, no loop and no fixer**, each handed the diff, the changed-file list, the intent reading, the relevant `CLAUDE.md` and `REVIEW.md`, and its own lens file. Give each brief this line verbatim:

> Perform this review directly. Do not invoke `/code-review`, `/security-review`, the `code-reviews` skill or any other review skill, and do not spawn agents.

**7. Collect the correctness findings** when the fork returns, and judge every finding against the bar. Apply `references/confidence.md` to the fork's findings exactly as to your own: verified against the code, not inferred from naming, and discarded below 70. Two lenses flagging one line from different angles are two findings; two flagging the same thing are one. If the fork did not return, say so in the report; a review without a correctness pass is reported as one.

**8. Deflate before anything is written.** A first read finds more than is worth the author's time. Fork an **adversarial** subagent (`Agent`, fresh context) whose job is to disprove each finding: state it as a failure, the input and the wrong result, then read the code that would stop that failure. A pass with no findings above the bar skips this.

Hand it the diff, the worktree and the findings: each one's `file:line`, claim and the example that ran under `tmp/review/`, never the reasoning behind it, so it does not inherit the case for it. Give its brief the verbatim line from step 6 as well; findings are made of the words a review skill triggers on. A finding is kept only when all of these are true:

- **Concrete.** An oversight has run: the example under `tmp/review/` and the wrong result it produced (`references/confidence.md`). A risk or a refinement is the promise the code lacks, or an insight that changes how this or later work is built. A finding that is none of these drops here.
- **Disproved by reading, not argued.** It looked in the worktree for the guard, the scope or the spec that would stop the failure, and did not find one. An example that ran leaves one question: whether the state it builds is one the product reaches, through the public interface. An example that writes around the guard has proved nothing.
- **This change's.** Introduced here, and not already answered by the diff, the author's own description or a neighbouring change in the series.
- **Worth the round trip.** Not style, naming or a "could also" that `references/confidence.md` already excludes, or that the author's own standard lets pass.
- **Untested is not wrong.** A spec that stays green when a line is mutated is not a finding by itself; specs are written to the threshold the change needs. It is kept only when the description or a commit body claims the behaviour that line provides, and the comment quotes that claim.

Two reasons are never enough to drop a defect in a method or path this change adds:

- **Nothing reaches it yet.** The next slice is its caller. A new public method that raises on a nil it accepts, or a validation that writes, is this change's defect today.
- **Something repairs it later.** A sweep, a nightly job or a later statement that eventually corrects the state does not excuse the step this change meant to take and skips. Keep it, and name the repair in the remark.

What does drop: a race between two processes the code gives no reason to expect, an input no caller can send, a state no flag exposes and no row in the anonymised data has, a deploy window, and a shape a consumer outside the diff might want. Those are the findings the author declines. In doubt between those and a defect in the change's own lines, it keeps. It returns each finding as _keep_, _for later_ or _drop_, with one line of why. _For later_ is for insight about code the change does not own, never a defect in its own lines. Only _keep_ goes on to the next step; _for later_ and _drop_ go in the report, one line each, so a reader can pull one back.

**9. Rebut before anything is written.** The deflation attacks a finding from the code; the rebuttal attacks the reviewer's conviction, from the author's chair. A finding can survive the deflation and still be one its reviewer would not defend when asked what it meant, and today the author finds that out after a round trip. So, for each finding the deflation kept:

1. **Write it as the reply to a sceptical author**, here, where the reasoning lives: the example that ran, the wrong result, the line that lets it through, and what it costs. A finding that cannot be written that way is withdrawn now, by the reviewer that found it. A refinement or a `Nit:` is written as what to change and why.
2. **Fork an author.** One fresh subagent (`Agent`), handed the diff, the worktree and every remark as written in 1 — never the lenses or the reasoning — with the verbatim line from step 6. It answers each remark as the author would, with the code open and the example the remark names run: _fair_, or _I don't see it_ with the reason: the guard it found, the call that never happens, the claim it cannot follow from the remark alone. It is not the deflation again. It is not asked to disprove anything, only to say whether a reasonable author would act on this remark without a second conversation. A `Nit:` passes on sight.
3. **Stand by it or withdraw it.** Each _I don't see it_ comes back here once: the remark is restated with the evidence the author missed, or it is withdrawn. Never a third turn — a remark that needs one is a question for the author, and goes in the report as that.

The text that survives is the remark. Withdrawn findings go in the report beside the dropped ones, one line each with the author's reason, so a reader can pull one back, and the tally says how many the rebuttal took. A pass with nothing kept skips this.

**10. Write each surviving finding as a remark** against the file and line it concerns:

```bash
remarks add path/to/file.rb:42 <<'EOF'
One or two sentences: what is wrong, and what it costs. Concrete, not a category.
EOF
```

An oversight ends with its example: the path under `tmp/review/` and the result it printed, so the engineer runs it and lifts it in as the regression example. Open a refinement with `Consider:` so the author knows it is offered, and a remark closed with a reason is a fine outcome for it. A matter of style or taste opens with `Nit:`. On a branch of more than one commit, end the remark with the commit that introduced the line — `Fold into <sha>.` — so the fix lands in that commit rather than on the end.

**11. Report**, in this order:

1. **The reading** — the outcome, where it sits, the decisions and the concepts introduced, from step 3. Short; it is the frame, not the review.
2. **The verdict** — ready to approve; ready once the oversights are addressed; or not yet, with the one reason. Lead with it.
3. **Oversights**, then **risks**, then **refinements** — each as `file:line` and one line, the lens that found it in brackets.
4. **For later**, then **dropped**, then **withdrawn** — one line each, with the deflation's or the author's reason, so a reader can pull one back.
5. **The lenses run and skipped**, including whether `/code-review` ran and at what effort, kept against found from the deflation, withdrawn under rebuttal, and the count of remarks written. `remarks list` now shows them.

A clean pass is reported as a clean pass: the reading, the verdict, and what was checked. Nothing to say is the good outcome, not a review that found nothing to say.

## Never

- **Never edit, commit, push or post.** Not on your own branch, not on anyone's. An example under `tmp/review/` is not an edit: `tmp/` is ignored and the branch is untouched. Findings go to remarks; applying them is a separate turn through the `remarks` skill. The exceptions are a pending review the human asks for, and a mechanical count left as one unasked (`references/mechanical-diff.md`); neither publishes anything (`references/pending-review.md`).
- **Never loop.** One pass per lens. Re-reviewing after fixes is a new review, asked for by a human.
- **Never fan out by default.** The correctness fork, the deflation and the rebuttal are the three standing exceptions. Beyond them, the expense of a review is agents re-reading the same diff: one context reading carefully beats four contexts reading the same thing shallowly, and it is the common case.
- **Never let a brief spawn a reviewer.** Review skills trigger on the words a review brief is made of, so a lens that re-invokes one cascades. That is what the verbatim line in step 6 is for.
- **Never skip the correctness pass silently.** If `/code-review` could not run, the report says so.
- **Never flag what CI already catches**, or CI's own status. Formatting, imports, type errors, lint, and a red or pending check are the author's to see on the pull request. A round trip for nothing.
- **Never flag what the author has named.** A known consideration, a deferred step, a temporary measure with its replacement written down. The reading records it; the review does not re-raise it.
- **Never review unchanged lines.** Pre-existing problems are out of scope unless the change is what made them load-bearing — and then the finding is about the change.
