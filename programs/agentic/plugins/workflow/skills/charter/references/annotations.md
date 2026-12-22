# The annotations

One JSON file per worktree in `~/.config/paddck/annotations/`, which the paddck daemon picks up within a second. The subject is the worktree path, so it outlives any pane and any session. Read when writing or reading one.

## A slice

Written by the manager when the slice is started, and kept by it:

```json
{
  "subject": { "kind": "checkoutPath", "value": "<absolute path of the worktree>" },
  "context": "<repo>",
  "headline": "<slice, as a label>",
  "progress": { "label": "in flight" },
  "links": [{ "label": "card", "url": "…" }, { "label": "brief", "url": "file://…/BRIEF.md" }],
  "updatedAt": "<ISO 8601 timestamp>"
}
```

`progress.label` is the stage, spelled exactly as the charter spells it. Nothing else reads it back today; paddck's board groups on it.

## A reference branch

Written and kept true by the epic's lead. It is how an epic is found: nothing else lists them.

```json
{
  "subject": { "kind": "checkoutPath", "value": "<the reference branch's worktree>" },
  "context": "<repo>",
  "headline": "<the epic, as a label>",
  "links": [
    { "label": "epic", "url": "<the effort note>" },
    { "label": "release", "url": "<a pushed release's branch, or its pull request once one is open>" }
  ],
  "updatedAt": "<ISO 8601 timestamp>"
}
```

- **The `epic` link is what makes a worktree a reference branch.** It points at the effort note, so every reader of the annotation knows where the epic's understanding is. A reference branch has no pull request of its own to be recognised by.
- **The epic's slug is the worktree's directory name**, and its lead is the session sitting in the worktree, started as `lead-<slug>`.
- **One `release` link per release that is pushed or open.** A pushed release is linked by its branch on GitHub (`…/tree/<branch>`); when the human has a pull request opened, the link becomes the pull request's. The link goes when the release merges or is abandoned.
- **No `progress`.** A reference branch has no stage.

A pull request that appears as a `release` link is routed by that annotation to the epic's lead, never by a worktree of its own.

During the changeover the manager also accepts the older labels: `arc` for a reference branch's own draft pull request, which marks the worktree as a reference branch as `epic` does, and `cut` for `release`.

## A review

`workflow-review` writes one for each pull request the human is asked to review; `rooms.md` says what it contains.
