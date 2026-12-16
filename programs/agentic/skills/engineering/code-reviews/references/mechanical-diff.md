---
summary: Collapsing a large pull request to its distinct mechanical changes, with counts, and leaving the count on the first occurrence as a pending comment.
read_when:
  - The pull request touches more than about 20 files
  - The diff reads as one change repeated, such as a rename, a trait swap or a call site moved
---

# Mechanical diff

A pull request that renames one thing across sixty files is one change, not sixty. Read file by file it costs an
hour and proves nothing; collapsed, it is a line: _`ndis_funder` → `ndis`, 99 times across 61 files_. The script
makes that line, and the review reads the one instance it points at plus whatever did not collapse.

```bash
python3 ~/.claude/skills/code-reviews/scripts/mechanical_diff.py <number>          # the pull request, via gh
python3 ~/.claude/skills/code-reviews/scripts/mechanical_diff.py <number> --json   # for the comments below
```

It reads the whole diff across every commit, pairs each removed line with the added line GitHub shows against it,
keeps only the words that differ, and counts each distinct change, with the file and line where it first appears.
What does not pair, pure additions and removals, is reported as a remainder. The measure is the same as the Files
changed tab's word highlights, so a count can be checked in the browser; the script's is the one to trust, since
GitHub renders a large diff a file at a time and a browser count stops where the scrolling did.

## Run it before the lenses

On a pull request of more than about 20 files, or whenever the first screen of the diff reads as the same change
again, run it before step 3 and put the result in the reading: how many distinct changes the diff collapses to,
each with its count, and the size of the remainder. The lenses then read:

- **one instance of each change** — the first occurrence the script reports — as they would any line;
- **the remainder**, as a diff, since that is where a mechanical pull request hides its one real change;
- **nothing else**. A line the collapse has counted is the same change already read.

The collapse says the lines are the same. It does not say the change is right: a rename applied to the wrong
reader is wrong 99 times. That judgement is the lenses', on the one instance.

## Leave the count on the pull request

A count is a fact about the pull request that the human would otherwise establish by hand, so it is the one thing a
review writes on a colleague's pull request unasked: as a pending review comment (`pending-review.md` for the
mechanics), on the head side, at the first occurrence of every change that spans **more than five files**. A change
confined to five files or fewer is read as a diff and gets no count: across one file or a handful, the human sees the
repetition by scrolling, and the comment only adds noise. The largest change's comment also says what the whole diff
collapses to; the others say only their own:

```markdown
> I'm seeing `ndis_funder` → `ndis` 99 times across 61 files 👍 The whole diff collapses to 5 distinct changes;
> 6 added lines did not pair and were read as a diff.
```

```markdown
> I'm seeing `ndis_funder` → `funder build(:funder, :ndis)` 7 times across 6 files 👍
```

The comment states the change and its count, never where the count starts: it sits on the first occurrence, so
saying so is the line restating itself.

Chevron-quoted, one or two sentences, no label and no attribution, as every pending comment is. The human reads the
count where the diff starts, and the pull request is theirs to approve from there. On the team's own branch the count
goes in the report instead, and the engineer has nothing to do with it.

## Limits

- Pairing is positional, as GitHub's is: a run of removed lines against the run of added lines after it. A hunk that
  deletes three lines and adds four pairs three and leaves one, which is right for a rename and loose for a rewrite.
- Two changes that differ only in the words around them collapse separately, so a rename that also moved a call
  shows as two counts. That is information, not noise: the second count is the one to read.
- A diff of whitespace or a reformat collapses to many one-off changes. That is the script saying it is not
  mechanical in this sense, and the review reads it as a diff.
