---
summary: Whether a finding is worth a remark — the confidence rubric and the exclusions.
read_when:
  - Deciding whether a finding survives into a remark
---

# Confidence

A remark costs the reader a round trip: they stop, read the line, reconstruct the context and decide. A finding that turns out to be nothing spends that for nothing, and spends the credibility of the next one with it. Two false positives and the reader starts skimming; four and they stop reading.

So the bar is deliberately high. **Better to miss a minor finding than to write a remark that does not stand up.** Score every finding before it becomes a remark.

## Rubric

| Score | Meaning | Action |
| --- | --- | --- |
| **0** | Does not survive scrutiny, or the line was not touched by this change. | Discard |
| **25** | Might be real. Read but not run, or could not verify it from the code in front of you. | Discard |
| **50** | Verified, but a nitpick, or unlikely to matter against the rest of the change. | Discard |
| **70** | Verified and real. Has a workaround, needs an edge case to bite, or sits in a method this change adds that no caller reaches yet. | Remark |
| **75** | Double-checked. Likely to be hit. Directly affects behaviour, or a rule in `CLAUDE.md`/`REVIEW.md` covers it. | Remark |
| **100** | Certain, with the evidence to prove it: the example that ran, or the line cited. | Remark |

**Discard below 70.** If a run produces nothing above the bar, say so — "no findings above the bar" is a result, and a real one.

## Verify before you score

What verifies a finding follows from which of the posture's three kinds it is:

- **An oversight is run.** A defect, a wrong result, a requirement with nothing behind it, a spec the branch is missing: the claim is proven by a throwaway example that ran in the worktree, never by reading. Reading suggests it, and until the example has run it is a 25, however plain the code looks. Write it under `tmp/review/`, through the public interface, on a state the product can reach, and run it against the branch as it stands. Reachable is shown, not assumed, before the example is written: the flags that gate the path and whether any company has them on, and a row in the anonymised data with that shape, or the write that would make one. A factory builds states the product never does. A state no flag exposes and no row has is not an oversight; it goes in the report as one dropped line, with the flags and the query, so nobody has to work it out again. It fails: the finding is the defect, at 100. It passes: the behaviour is right and untested, a finding only when the description or a commit body claims it, with the passing example offered as the spec. It cannot run — a migration, a seed, an external service you do not have — then it is not a finding; it goes in the report as a question for the author, with what would prove it.
- **A risk is cited.** A promise the code leans on and has not got — no `ORDER BY`, no unique index, no lock — is a `file:line` and the schema or query where the promise is absent, not an inference from naming. "This looks like it might come back unordered" is a 25. "`visits.order(:starts_at)` at visits_controller.rb:31 has no tiebreak, and the pagination below assumes the order is stable across requests" is a 100.
- **A refinement is read.** Open the caller. Check whether the pattern exists already. Confirm the method does what its name says. It is verified when you have read the code that makes it true, not when the diff suggests it.

Leave the example where it is; the remark cites it.

## Never a finding

Score these 0 whatever they look like:

- **Untouched lines.** If it is not in a `+` hunk, it is out of scope — unless the change is what made it load-bearing, and then write the finding about the change.
- **What CI catches.** Missing imports, type errors, formatting, unused variables, indentation. Flagging them costs a round trip and tells the author nothing they will not learn in ninety seconds.
- **Pedantry.** Subjective naming taste, blank lines, import ordering. Unless `CLAUDE.md` or `REVIEW.md` states it, it is not a finding.
- **Deliberate suppressions.** A `rubocop:disable`, a `# noqa`, an `eslint-disable`. Someone decided that.
- **Intentional behaviour change.** A new parameter, a changed default, a different return value is usually the point of the change, not a regression in it.
- **What the author has named.** A known consideration, a deferred step, a temporary measure with its replacement written down. The intent reading records it; raising it again tells the author nothing.
- **CI's status.** A red, pending or skipped check is on the pull request for the author to see. The review reads the code, not the checks.
- **Tidy-up presented as risk.** A stale step name, a commit that could be split, a comment that could move. Worth a refinement if quick and unambiguous; never a risk.
- **General quality wishes.** "Could use more tests", "consider logging here", "might want error handling." Opinions. If a specific requirement demands it, that is a spec finding with a source behind it. Specs are written to the threshold the change needs, not exhaustively. The exception is a bug fix whose regression example would pass without the fix: name the example, and it scores like any other defect.
- **Spelling is the exception to pedantry.** A misspelt word in a comment, a spec description or copy is a quick fix the author always takes. Batch them in one refinement.
- **The reviewer's own style on someone else's code.** Read the author and the file first: a file written tersely is the standard there. A rule from the reviewer's own instructions (guard over ternary, comment wording, hash shorthand) is not a finding on a short, clear line. Where a line is plainly out of keeping with its own file, it can be a comment prefixed `Nit:`. On the team's own branch the reader is an agent and a style point costs no round trip, so there it is written, prefixed `Nit:`, for the engineer to weigh; the workflow reviewer role says which branches those are.
- **Wording of the pull request itself.** Its title, a commit subject or body, the phrasing of its description. Almost never a finding: only when it would mislead someone reading the history.
- **Line length in code.** A line over 120 columns is not a finding; clarity decides, and spec setup often runs long. The 120 rule is for comments.
- **Behaviour no one can reach yet, in a feature still being built.** A flow nothing links to yet, or what happens once a flag that is on for no company is turned on months from now. That is missing behaviour, not a defect: a defect in the lines the change adds still scores, reachable or not (the 70 row), and a flag the change itself is about to turn on is read in both states.
- **Anything already said.** Check `remarks list` before writing: a remark already standing on that line does not need a second voice.

## Deduplication

Same file, within three lines, same underlying issue — one finding. Keep the highest score; on a tie keep the one whose description is more concrete. Note where two lenses found it independently, which is itself evidence.

Two lenses flagging the _same line_ for _different reasons_ are two findings. A missing tiebreak in an `ORDER BY` and a method name that lies about what it returns are unrelated, and collapsing them helps nobody.

## Severity is not confidence

They are independent, and only one of them filters.

- **Severity** — how bad if it is real. Drives what the author does first.
- **Confidence** — how sure you are that it is real. Drives whether it gets written at all.

A critical-severity finding at 40 confidence is discarded: probably not real, and a wrong critical costs more credibility than any other kind. A minor finding at 100 is written: definitely real, just small.
