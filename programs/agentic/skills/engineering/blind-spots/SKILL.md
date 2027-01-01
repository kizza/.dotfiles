---
name: blind-spots
description: >
  Looks for what a reference branch will break that nobody wrote down: the flows, consumers and data shapes that
  already work and that the reference branch's own brief never mentions. Reads the effort note and the reference branch, sweeps
  the rest of the system and the anonymised data for legitimate usage the reference branch overlooks, tests one
  hypothesis at a time in a worktree of its own, and keeps its experiments and findings in a note
  beside the effort. Not a review — the reviewer reads the diff against the brief; this reads
  everything the brief left out. Use on "blind spots", "what did we miss", "what else uses this",
  "poke holes in the reference branch", or as `/loop /blind-spots <effort>` to keep looking at its own pace.
  Read-only on the reference branch: it edits nothing, fixes nothing, pushes nothing.
---

# Blind spots

A reference branch is steered by what the human wrote down: the destination in the effort note, the plan, the tier each release claims and the no-op it promises. The reviewer checks each release against that. What neither of them reads is the rest of the system — the job that recalculates last quarter, the export that assumes one of something, the configuration a tenth of the accounts have and no fixture builds — and that is where a reference branch breaks things, because nobody was looking there. This skill looks there, on purpose and for as long as it keeps finding something, and writes down what it finds so the epic's lead meets it before a customer does.

It is an explorer, not a critic. Every hypothesis starts from legitimate existing usage — a caller that exists, a shape the data has, a contract a consumer relies on — never from an invalid state invented to make something fail. It is not a code review, not a combinatorial sweep, not fault injection, and it never fixes what it finds. In the workflow charter's terms it is neither a role nor a slot: read-only like the reviewer, and its findings reach the epic's lead the way the reviewer's do.

## How to run it

```
/blind-spots <effort>          # one iteration on the reference branch under that effort note
/loop /blind-spots <effort>    # keep going; each iteration sets when the next runs
```

One iteration is one hypothesis: resumed from the note, explored, tested if it earns a test, recorded. That shape is what keeps it cheap, and so is where the tokens go:

- **The session is the judge.** It picks the hypothesis, reads the result and writes the note. On its own it runs at the charter's judgement model tier; started by a session that judges its report, at the model tier that session gives it.
- **The sweeps are subagents.** Who calls this, what reads that column, where the dispatch lands — each is one narrow question to an `Explore` subagent started at the errand model tier, which returns a conclusion, not files.
- **Nothing the note already says is reread.** The reference branch's diff is read in full once; after that only the commits since the sha the note records.

## Resolving the reference branch

Everything needed is already written down somewhere, so nothing that is gets asked for. Resolve these once, record them in the note's `Context`, and reuse them every iteration until the reference branch or the human changes one:

- **The brief** is the effort note, through the `obsidian` skill: `Direction` says the destination, `Links` lists the plan and the cards. A plan that gives each release a tier and a no-op intent is the oracle for what must not change.
- **The reference branch** is the worktree its annotation points at, or the branch the human gives. The target is its tip as a sha, never a branch name, so every experiment says what it tested.
- **The baseline** is what the reference branch rebases over — main, unless the effort note says otherwise. Baseline behaviour is evidence of the implicit contract, not proof the contract was right.
- **The note** is `Blind spots.md` in the effort's own folder, beside its other topic notes, created if absent with `tags: [agent]`. `references/note.md` gives its shape.
- **The experiment worktree** is this skill's own, detached at the target sha and isolated through the repo's worktree tooling. `references/experiments.md` says how.
- **The reference data** is the anonymised copy of production that the repo's setup rebuilds locally. It is read, never written, and `references/experiments.md` says within what bounds.

If one of these cannot be resolved from the note, the repository or the conversation, ask once and write the answer down. Never invent a path, a branch, a credential or a domain rule.

The effort note and the plan are authoritative about what the reference branch intends. They are not proof that the reference branch is right, and existing behaviour is not automatically a requirement. Where intent is unclear, the note gets a question, not a regression.

## Boundaries

- **The reference branch's worktree is not yours.** Read it. Never edit, commit, rebase, stash, reset or clean it, and never include or discard uncommitted changes there: the target is a committed sha.
- **Experiments run only in your own worktree, against its own databases.** A worktree isolates files, not databases, caches, queues or services. Isolate before the first run, and stop if isolation cannot be had.
- **The reference data is read, never written and never migrated.** Bounded queries, aggregates and small projections; no record-level rows into the note, a spec, a log or anywhere else.
- **Nothing is fixed.** A defect found is evidence preserved for the epic's lead.
- **Nothing is pushed, posted or messaged.** The note is the handoff, and a remark for a confirmed regression.

## Each iteration

1. **Resume.** Read the note's top — `Context`, `Understanding`, `Avenues`, `Status` — and nothing below it unless an avenue points there. If the reference branch has moved since the recorded sha, read only the commits since, and mark any understanding or finding those commits reach as needing revalidation. Advance the experiment worktree to the new sha.

2. **Explore one hypothesis.** Start from what the reference branch changed — a relationship's cardinality, an interface, a state transition, what a column means — and ask who else depends on it: jobs, reports, exports and imports, integrations, administrative actions, recalculation over history, lifecycle transitions, and anything reached by dynamic dispatch or a shared abstraction rather than a direct call. Ask what each consumer assumes: return shape, optionality, ordering, timing, historical semantics, side effects, failure behaviour. Then ask the data how common the shape that assumption rests on is. An ordinary configuration the plan never mentions matters more than a rare anomaly. Choose the hypothesis with credible usage, a plausible causal link to the reference branch, a real business consequence, thin existing coverage and a cheap route to evidence; say in a line why it beats the rest. Fork the sweeps.

3. **Experiment**, when the hypothesis earns one. State the expected outcome first and where it comes from — the plan, a baseline run, an existing spec, a consumer's own assertion. Build the smallest executable check in the repo's own test conventions, run it on the target, and on the baseline too when the question is whether something changed. Read a failure sceptically: an invalid fixture, an intentional change named in the plan, or a defect the baseline shares are all not regressions. An iteration that ends without an experiment is fine when the exploration found no credible risk or something blocked the run; the note says which.

4. **Record**, in one write to the note: `Context` if anything changed, `Understanding`, `Explored`, one row in `Experiments`, and a finding only when there is real evidence of a defect or a material question nobody can answer from the plan. Nothing is written in the effort note: the epic's lead is that note's one agent writer, and reads this note instead.

5. **Hand over a confirmed regression** as a remark in the reference branch's worktree — the lead's inbox — on the line of the reference branch that overlooks the usage, naming the reproduction, and ending `Fold into <sha>.` where the commit that introduced the gap is clear. That remark is the only thing this skill writes outside its own note and worktree. A suspected regression or a contract question stays in the note until it is one or the other.

## Pacing

The next iteration follows from this one: a confirmed gap in one consumer makes its neighbours the next avenue, and the reference branch moving makes revalidation the next avenue. Under `/loop` with no interval the skill sets its own cadence — soon while an avenue is hot, an hour or more when the best remaining one is a long shot — and ends the loop itself when the credible avenues are spent. Then `Status` says `dormant`, with what would justify resuming: the reference branch moved past a recorded sha, new context in the effort note, a usage pattern not yet considered. It never manufactures a low-value experiment to stay busy, and it never sleeps in place or spawns a loop of its own: the runner owns cadence, restarts and model choice.

## What a finding is

A finding says what legitimate usage is at risk, why the reference branch overlooked it, what should happen and on whose authority, what happens instead, and how another engineer reproduces it from the recorded sha. A passing experiment is bounded evidence for the one scenario it ran, never a guarantee about the reference branch. The measure is new knowledge and reproducible regressions, not the count of tests, findings or tokens.

## Never

- Touch the reference branch's worktree beyond reading it and leaving a remark.
- Run anything against a shared database, queue, cache or integration.
- Write a record-level row from the reference data anywhere.
- Fix, push, open a pull request, comment on a card, or message another session.
- Invent an invalid state and call its failure a regression.
- Assert a regression where the plan is silent; record the question instead.
