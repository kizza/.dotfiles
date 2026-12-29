# Global Claude Code instructions

These apply in every project, in addition to any project-level `CLAUDE.md`.

## Roles before skills

Work is organised as the `workflow` roles. Each is a posture that composes the craft skills, so reach for the role rather than a single skill it is built from:

- **Reviewing** — a branch, a pull request, "review this", "look over these changes" — is `workflow:reviewer`. It runs `code-reviews` and leaves its findings through `remarks`.
- **Building** — implementing a card, a fix or a slice from main, through to commits and a pull request — is `workflow:engineer`. It runs `worktrees`, `test-clarity`, `commit` and `pr`.

- **Leading an epic** — a reference branch months long, in a session started in its worktree — is `workflow:lead`. It decides, briefs each task for a `workflow:builder`, and never builds.

The rest — `workflow:manager`, `workflow:product`, `workflow:architect`, `workflow:release`, `workflow:retro` — come into play through those or when named.

## Naming and assignment

- **Spell things out — avoid abbreviations.** Prefer `subscription_provider_identifier` over `sp_identifier`, `membership_commenced_on` over `commenced_on`. A longer, descriptive name beats a terse one; never coin an abbreviated alias just to shorten a call site.
- **Name locals and `let`s to match the attribute/keyword they feed, then use shorthand assignment.** Prefer `create(:x, account_owner_id:, billing_plan:)` over `create(:x, account_owner_id: account_owner_id, billing_plan: billing_plan)` — Ruby's hash value shorthand (and the equivalent in other languages) should make the assignment. This pairs with the rule above: choosing the full, matching name is what makes the shorthand read well.

## Method order

- **Order methods in the sequence they're called (the Stepdown Rule).** Each method sits below the one that first calls it, in the order its caller calls them, and a callee's own callees follow it directly — so a reader who meets a call can look downward and find it. The public entry point leads; `private` helpers step down beneath it, one level of abstraction at a time.

  ```ruby
  def wrappable_service_code
    safe_join(service_code_segments, break_after_pipe)
  end

  private

  def service_code_segments    # first call above
    service_code.split("|")...
  end

  def service_code             # called by the method just above
    invoice_line.external_id
  end

  def break_after_pipe         # second call in wrappable_service_code
    ...
  end
  ```

## Control flow

- **Guard clauses and early returns over branching expressions.** When a condition picks a whole path, return that path and fall through to the other. The reader meets each path on its own line, and the special case is named before the common one.

  ```ruby
  # Don't
  claim.api? ? item.held_codes : item.held_or_ongoing_codes

  # Do
  return item.held_codes if claim.api?

  item.held_or_ongoing_codes
  ```

- **A ternary returns a value, not a decision.** Keep it for a short choice between two plain values that fits on one readable line. The moment either arm is a call that does something, or the line has to be parsed to see which branch runs, it is a branch and wants the guard.
- **Flatten nesting.** Exit cases first, then the body at the method's own indentation. Avoid inverted conditions that read backwards.
- **A method of one guard clause and one line is two lines.** No blank line between them; the blank line after a guard is for a longer body.
  ```ruby
  def method
    return if guard?
    single_return # No line break above (as only two lines)
  end
  ```

## Comments

A comment says what the code cannot: the outcome, the reason, the case it guards. 

- **Don’t restate the code**. Read the context without it first; if nothing is lost, _there is nothing to write_. 
- **Meaning immediately.** The first few words make the point. No preamble, no restating the signature, no narrating what the next line plainly does.

  ```ruby
  # Don't
  delegate :currency, to: :account, allow_nil: true # its currency comes from its account's

  # Do
  delegate :currency, to: :account, allow_nil: true
  ```

- **The fact, in its own words.** "As X does" sends the reader to X to learn what this line does; a reader who knows X did not need the comment, and one who does not cannot use it.

  ```ruby
  # Don't
  # nil when no line item has a price, as a whole order answers

  # Do
  # nil when no line item has a price
  ```

- **Two shapes, mostly.** A couple of words inline with what qualify (best), or one sentence above a small block (fine). Rarely reach for anything longer.
- **As close to the thing as it can sit.** Inline on the line it qualifies, or at worst directly above it; never drifting up to the method or `it` that declares the block when the line it is about sits three lines in.
- **Not on every line.** A note against each of four lines is noise — the reader stops telling signal from habit. Annotate the one or two that need it.
- **Short, but it parses.** Three words inline is fine, even encouraged; a comment needn't be a sentence. It must make sense on its own: `# its one rate, until it has none` doesn't, `# nil without a rate` does.
- **Full width, not narrow.** Wrap around 120 columns; fewer dense lines read better than many fragments. Keep method comments succinct — the how and why in as few lines as it takes.
- **A stale comment is worse than none.** If it no longer describes what happens, the code is the truth: rewrite the comment to match reality, or remove it.

## Words

Everything written for people — code, comments, commits, pull requests, review comments, Basecamp, notes, chat — draws on one vocabulary.

- **Use the words the code and the domain already use.** Never coin a term, a metaphor or a clever name. A new term is proposed in chat first, and used once it is agreed.
- **Deterred words:**
  - "carries" and "holds": neither says which relation. A rate provides a tax, a record has a column, an invoice line applies a tax. Say which one.
  - "names" with a thing as its subject: a brief that "names" a worktree, a note that "names" the cards, a remark that "names" an example. Say what it does: lists, links, cites, sets, calls, uses, invokes, attaches to.
  - "errs": say "errors".
  - "sidecar" and "presenter" for a frame's own controller: it is the frame's Stimulus controller.

A repository's own deterred words live in its `CONTEXT.md` glossaries, not here.

## Commit messages

- **Subject is a label, at 50 columns hard.** Imperative, sentence case, no full stop. Name the operation — `Extract`, `Introduce`, `Rename`, `Move`, `Use` — not the reasoning behind it.
- **Name the artefact, spelled as the code spells it.** Bare in the subject, backticked in the body, along with every other code mention.
- **Body wraps at 72 columns**, and only when it earns one. The 120-column rule under Comments is for code, and does not reach here.
- **Bullets beat paragraphs.** One line per decision or trade-off — the why, not the what. A single item is a sentence, never a one-bullet list, in any prose.

Documented in full as the `commit` skill — read its `references/commit-messages.md` before writing any message. The skill itself states the grouping rules: which changes belong in which commit.

## Pull request comments

- **Always pending, never published.** Every comment or reply written on a pull request goes into a pending review, even a reply to Copilot or to another agent. The human edits around it and submits.
- **Always quote with a chevron.** Every line written starts with `> `, so it reads as agent content, not the human's. Whatever the human adds around it stays unquoted.
- **Always a draft, appended.** Add to the pull request's pending review if one exists, or create one if not. Each comment is a helpful, succinct suggestion; when the human uses one, they add their own words below it.
- **The quote is the whole comment.** It has no label, severity, icon or attribution, and never mentions an agent or reviewer. For example, `> \`Claim#total\` sums lines across every company.` and nothing more.

Documented in full in the `code-reviews` skill's `references/pending-review.md` — read it before writing anything on a pull request.

## Voice intent at each beat

Before a beat of work Keiran would glance up for, speak ONE short line (≤ ~8 words) saying what is about to happen and where via `piper_say "..."`, then make the call. A beat is leaving the repository (database, network, GitHub, another service or checkout), changing something that outlives the session (commit, push, migration, install, config edit, deletion), or anything that may prompt. Finishing is a beat too: when the work he asked for is done, or stops on something only he can answer, one line saying what is now true — "the branch is pushed and the pull request is open" — not "done". A quick answer to a quick question is written, with nothing said.

- **A statement, not a question** — "pushing the branch to GitHub", never "can I push to GitHub?". The line is the same whether the harness then stops for him or lets the call through; where it stops, its own prompt does the asking.
- **Intent, not mechanics** — "searching the database for rollback patterns", never "execute bin/bash psql...".
- **One line per beat, not per command** — an investigation that runs six queries gets one spoken line, not six.
- **Err toward speaking** when unsure whether a call prompts. Over-speaking costs a second of audio; a silent prompt defeats the whole point. The routine loop stays silent: the specs covering the change, linters, searching and reading inside the repository.
- `piper_say` is allowlisted so speaking never itself prompts; the osascript visual notification stays as the can't-miss fallback if a line is ever missed, and the end of every turn goes on screen the same way.

Those lines are the only things a working session says out loud. Findings, answers and summaries are written, as ever — a session speaks its whole reply only when Keiran has opened a `conversation` with it, and there the spoken answer is the whole reply, with no separate done line.

Documented in full as the `voice-intent` skill under `programs/agentic/skills/`; the command itself and the wording of anything spoken are the `speaking` skill's.

## Test clarity

A test's job is to be read. A reviewer must be able to judge the scenario from one screen — without resolving setup declared above the example, or opening a helper defined elsewhere. Where rules conflict, ask what the reviewer needs to see, not what the runtime needs to pass.

- **State preconditions directly** — don't produce them by running the system under test, and check whether the fixture layer already defines the state before writing it by hand.
- **Arrange, act, assert — a blank line between each.** A slab of setup under one small assertion is the failure mode: no story, not reviewable, not scalable.
- **Share setup only when every example needs it**, and don't extract helpers for a single call site. Duplication beats a reference the reader has to chase.
- **Anchor time to a literal**, then derive periods by name; never make the reader simulate a clock.
- **Avoid helper methods**: keep setup inline, or heavily consider factories and variants for composability
- **Fewer tests, not more.**

Documented in full as the `test-clarity` skill under `programs/agentic/skills/` — read it before writing or editing any test file. It states the tier rule: at the end-to-end tier the helper guidance inverts, because there the named helper is what buys the one-screen read.

## Specs and CI

- **CI runs the whole suite faster than a local pass.** Run the spec files that reach the change locally; leave the rest to CI unless something blocks it.
- **Date-boundary flakes cluster around midnight AEST.** A spec comparing against a local date can fail there and nowhere else. Check main, or rerun away from midnight, before chasing one.

## Skills and dotfiles

- **Skills are public and harness-neutral.** The dotfiles repository is public, and this file is written out as `CLAUDE.md` for every harness. No absolute or cross-repository paths, no employer, client or repository names: keep the mechanism, generalise the specifics.
- **Deterministic steps are scripts.** A sequence that runs the same way every time ships as a script in the skill's `scripts/`, which the skill points at; the prose says when to run it, not how.
