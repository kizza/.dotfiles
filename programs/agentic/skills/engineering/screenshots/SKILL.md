---
name: screenshots
description: >
  Before and after screenshots of a change a person can see, shaped for a pull request: the same screen
  captured on the base branch and on the change, the changed element outlined with the rest of the
  screen dimmed, cropped to the element and its surroundings, uploaded, and laid out as a Before | After
  table. Use whenever a pull request touches a view, component, stylesheet, icon, copy or export someone
  looks at, when a reviewer asks "what does this look like", and from the `pr` and `design-drift` skills.
---

# Screenshots

A pull request that changes what a person sees is judged by looking, not by reading. A reviewer, human or
agent, should be able to point at the element that changed and see what it was and what it is now, in one
glance, without opening the app. The words in the description say why; the pictures say what.

## When they are required

- **Required** when anything a person sees changes: a view, a component, a stylesheet, an icon, copy on a
  screen, a document or export someone opens. Before and after, of every screen or state that changed.
- **Optional** when such a file is in the diff but nothing rendered changes, such as a refactor with a spec
  proving the output is the same. Say so in the description instead.
- **New UI** with no before gets an After column alone, and the table says the screen is new.
- **A state that moves** (a menu opening, a drag, a transition) is a GIF, taken the same way and at the same
  crop, in place of the still.

## The shot

One screen, one changed element, two captures that differ only in the change:

1. **The same crop box** for Before and After, so the eye compares like with like. The box holds the changed
   element and enough around it to tell where on the screen it sits, about a third of a laptop viewport.
   Never the whole screen: the element becomes a detail the reviewer has to hunt for.
2. **The changed element outlined** in magenta, `#FF00FF`, 3px, a few pixels clear of its edge. Magenta is in
   no app's palette, so it cannot be read as a focus ring or a state.
3. **Everything else dimmed** under a 15% black mask, so the element is lit and the rest is context.
4. **Pinned time and data.** The record's timestamps to literals, the viewer's time zone fixed, factories
   seeded the same both runs. Otherwise the two shots differ in things that are not the change.
5. **Light mode** unless the change is to colours, when both schemes are shot.

## How

Use the repository's own screenshot harness if it has one: a helper under the spec support directory that
captures a page at a fixed viewport and device pixel ratio, with animations stilled. It is deterministic
and needs no login or running server. Capybara's `save_screenshot` is the fallback.

1. **Write a throwaway spec outside the repository**, from `references/throwaway-spec.rb`: set up the
   records, pin the clock, visit the screen, call `highlight` on the element's selector, capture, and write
   the element's rectangle beside the image. Run it against the repository with the spec path given in
   full, so nothing is committed.
2. **Run it twice.** Once at the merge base for Before, once on the branch for After. In a worktree that is
   `git stash` and `git stash pop`, or a second worktree at the base. A fresh worktree may lack built assets;
   see the repository's notes before building them.
3. **Crop both** with the After rectangle, so the boxes match:

   ```bash
   scripts/crop after.rect.json before.png after.png
   ```

4. **Upload** and embed. Never leave the files for the author to drag in:

   ```bash
   scripts/upload <owner/repo> before.png after.png
   ```

   The script prints one `<img>` tag per file, width 420, with the file's stem as its alt. Edit the alt to
   name the screen and state.

## In the pull request

```markdown
## Screenshots

| Before | After |
|---|---|
| <img alt="Punchcard, week view" src="…" width="420"> | <img alt="Punchcard, week view" src="…" width="420"> |
| <img alt="Punchcard, empty week" src="…" width="420"> | <img alt="Punchcard, empty week" src="…" width="420"> |
```

- One row per screen or state that changed. A row's alt names the screen and the state.
- A new screen: the After column only, with the Before cell reading "New screen".
- A rendered text change still gets its `diff` block in the description, as the `pr` skill asks; the
  screenshots sit under their own heading below it.
