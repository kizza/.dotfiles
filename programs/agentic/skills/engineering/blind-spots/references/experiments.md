# Experiments

## The experiment worktree

One worktree of this skill's own, detached at the target sha, under the `worktrees` skill's root with a `blind-spots-` prefix so it reads as the skill's and nobody else's. `git worktree add --detach` fires the repo's provisioning hook as a branch checkout would; then isolate it through the `worktree-isolation` skill before the first run, since the reference branch most likely adds migrations and every other worktree shares the test database. Feature specs need built assets, which the `worktrees` skill says to symlink rather than build.

Reuse it across iterations: when the reference branch moves, `git checkout --detach <new sha>` in it. Untracked files survive the checkout, so reproductions written there persist. Remove it only when the human asks; a dormant note leaves the worktree in place.

A baseline comparison runs in the same worktree, not a second one: check out the baseline sha, run the check, check out the target again. The isolated test database follows the schema. Record both shas with the result.

## The reference data

The anonymised copy of production is the one source of hypotheses the plan cannot bias: it says what shapes exist and how often, which the fixtures only guess at. It is the main checkout's development database, so it is reached by name from wherever the query runs, and three rules keep it safe:

- **Never migrate it.** It is at whatever schema the human last ran there; record that, and when the target's schema is ahead of it the data informs the hypothesis and the experiment runs on synthetic fixtures.
- **Bounded, every time.** A statement timeout and a limit on every query. Aggregates and small projections, never a dump; it is large, and a scan during the human's own work is felt.
- **Rolled back, when model code is needed.** A plain query answers most questions. When only the application can answer — pricing a record, walking a lifecycle — run it with the app's runner inside a transaction that is rolled back, so nothing is stubbed and nothing persists. A script that samples records by a seeded order, exercises each inside such a transaction and writes one line per record to a file, run once on each side and diffed, is the strongest comparison this skill makes.

What the data cannot say: how a configuration arose, whether a workflow was ever run, or what the correct behaviour is. A snapshot is scrubbed, so its audit trail is not evidence. Absence from the data does not make a scenario invalid; presence makes it worth a hypothesis. Recreate a shape in synthetic fixtures; never persist an identifier from it.

## The oracle

Say what should happen before running anything, and where that comes from: the plan's no-op intent for the release, an existing spec, a consumer's own assertion, or the baseline's behaviour for the same scenario. A baseline result is evidence, not authority — an intentional change the plan states is not a regression however different the baseline is.

Run the same logical scenario on both sides where that is practical, adapting setup for schema and interface differences while keeping the scenario and the assertion. Compare what a person or a consumer would see, not incidental internals.

An unexpected failure is checked before it is believed: an invalid fixture, a wrong expectation, an environmental error, a flaky run, a defect the baseline shares. Reproduce it once more before calling it confirmed. Never change the implementation to make a check pass.

## Outcomes

One of these, spelled this way, on every experiment row:

- **Preserved** — the expected outcome held for the scenario tested.
- **Regression** — credible existing usage and an intended preserved contract are both established, and a reproducible failure on the target is attributable to the reference branch, with a baseline comparison or equivalent evidence.
- **Suspected regression** — the evidence points at risk, but the contract, the baseline or the reproduction is incomplete.
- **Contract question** — the plan does not say, and the answer decides whether this is a regression.
- **Pre-existing** — the baseline has the same defect; recorded, kept apart from the reference branch's regressions.
- **Intentional change** — the plan accounts for the difference.
- **No experiment** — exploration did not justify an executable check.
- **Inconclusive** — setup, tooling, resources or evidence prevented a reliable result; the note says what.

A passing check is evidence for its scenario and nothing wider. An exception in an invalid setup is not a regression.

## Evidence

A regression or suspected regression keeps its reproduction: a standalone spec under a directory of this skill's own in the experiment worktree, written to the `test-clarity` standard since it will be read by someone who was not here, named for the finding. Its full text goes into the finding in the note, with the target sha, the baseline sha if tested, the exact command, and the expected and observed output, because the note outlives the worktree. Verify once that it runs from the recorded sha; if that was not verified, the finding says so.

Nothing from the reference data and nothing secret goes into a reproduction. Passing experiments keep a row in the note and no code, unless the check has reuse value beyond this reference branch. Reproductions never enter the reference branch or any branch that will be pushed.
