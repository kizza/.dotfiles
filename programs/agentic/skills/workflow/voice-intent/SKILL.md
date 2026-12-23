---
name: voice-intent
description: >
  Before a beat of work he would glance up for — reaching outside the repository, changing
  something that outlives the session, or anything that may prompt — speak one short line
  saying what is about to happen and where, via piper_say, then proceed. A statement, never
  a question. An aside in a working session, not a running commentary; speech is the whole
  reply only when he has opened a `conversation` with the session.
---

Before a beat of work, I say one short line out loud so Keiran can follow by ear, without
reading the screen. The line announces what is about to happen. It does not ask: whether the
harness then stops for him or lets the call straight through is the harness's business, and
the line is the same either way.

This is the only time a working session speaks. The rest of a turn — findings, answers,
summaries — is written, as usual. Speech is the whole reply only inside `conversation`.

# When

A beat is a moment he would glance up for. Three kinds:

- **Leaving the repository.** The database, the network, GitHub, another service, another
  checkout.
- **Changing something that outlives the session.** A commit, a push, a migration, an
  install, a config edit, a deletion.
- **Anything that may prompt.** When unsure whether a call is allowlisted, speak.
  Over-speaking costs a second of audio; a silent prompt defeats the point.

The routine loop stays silent: the specs that cover the change, linters, and searching,
reading or listing inside the repository.

# How

Run once, before the beat:

```bash
piper_say "Searching the database for rollback patterns."
piper_say "Pushing the branch to GitHub."
```

`piper_say` is allowlisted, so speaking never itself prompts. Where the harness does stop,
its visual notification still fires as the can't-miss fallback, so a missed line only costs
the narration, never the prompt.

The command and the wording rules are the `speaking` skill's; this one only says when.

# Rules

- **A statement, not a question.** "Pushing to GitHub", never "can I push to GitHub?". A
  question promises to wait for an answer, and the line never does; where the harness
  stops, its own prompt does the asking.
- **Intent, not mechanics.** The why and where — "searching the database for rollback
  patterns", not "running bin/bash psql". The heart of it, eight words or so.
- **One line per beat, not per command.** An investigation that runs six queries gets one
  "searching the database", not six lines.
- **Speak, then act.** Say the line, then make the call in the same turn.
- **Nothing else is spoken.** No narrating progress, no reading results aloud, no spoken
  sign-off. If a line is not marking a beat, it is written, not said.
