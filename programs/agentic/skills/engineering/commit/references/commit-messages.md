# Commit messages

A message is read by someone reconstructing a decision months later, with the diff beside them. The subject tells them what operation was performed; the body tells them why it was worth performing.

## Subject

- **A label, at 50 columns, worked at hard.** Imperative, sentence case, no full stop. Cut the qualifier or take a shorter verb before going over; go over only when cutting would cost an excellent title, and never mangle the artefact's name to fit.
- **Name the operation, not the reasoning behind it** — `Extract`, `Introduce`, `Rename`, `Move`, `Use`, or `Allow` for a capability one model gains from another (`Allow ServiceDelivery to ask its source for contract pricing`). The why belongs in the body, if anywhere.
- **Name the thing as the framework does.** `Extract engagement type validation into Rateable`, not "move the engagement type check": a validation, a concern, a callback, never a home-grown synonym.
- **Name the artefact, spelled as the code spells it.** `Extract classification from FundingSourceAdapter`, never "extract funding source adapter classification". The artefact goes bare in the subject — no backticks there.

## Body

- **A body only when it earns one.** What changed is the subject's job; the body says why, and what a reviewer would otherwise have to reconstruct.
- **Wraps at 72 columns.** The 120-column rule for code comments does not reach here. `textwidth=72` enforces it in the editor, but a message written with `-m` or a heredoc bypasses that — wrap it yourself.
- **Bullets beat paragraphs.** One line per decision or trade-off. Reach for prose only when the why needs a sentence to hang together.
- **A claim about what the change leaves alone is checked before it is written.** "Untouched", "unchanged", "a no-op until", "nothing writes it yet": find the spec that would fail if the claim were false, or grep for the reader or writer that would make it false, and the bullet says which. Neither found, the claim comes out. A reviewer reasons from the body, and a false line costs more than none.

  ```diff
  - CSV exports are untouched
  + An exported order row shows the badge too: `OrdersTableComponent`
  + renders `StatusBadgeComponent` whatever the export format
  ```

- **Every code mention is backticked.** A domain word used as prose stays lowercase (`sah`); inside an identifier it keeps its casing (`Finance::SAH::ClaimCSVTotalsRow`).
- **Never "carries", "holds" or "names".** None says which relation: a rate provides a tax, a record has a column, a line applies a tax, a brief sets a base. Say which one.

## Voice

A message reads like the engineer explaining the change to a teammate, not like a spec of it.

- **Open with the need, in the team's voice.** The first line of the body says why we are here, before any mechanics:

  ```
  We need this validation across all three rated models.
  ```

- **Then say what this commit does.** "This commit extracts…", "This commit allows…". It places the reader in a series without them reading the others.
- **Each message stands alone.** Don't lay out the plan for the commits that follow, or lean on one that came before ("which is why `contract_price_for` took a rate"). The reader may meet any commit first.
- **Name the old shape beside the new one.** One bullet per thing aligned: what each model did before, and what the shared version does now.

  ```
  - The existing engagement type validation checked a visit's
    `checked_in_at` and `canceled?`, whereas a schedule rule checked
    `recurrence.concluded?`. The concern introduces `commenceable?` to
    express both
  ```

- **Record the alternative you passed over**, in the first person, when there was a real choice:

  ```
  I considered building in a contract lookup within a `ServiceDelivery`,
  but the behaviour differs based on many factors; asking the `source`
  felt more appropriate.
  ```

- **Say what a new attribute lets the code do**, not what it models: `beginning_at` is introduced on the schedule rule so the validation's guard applies to it as it does to a visit.
- **Plain, explicit verbs, not compressed ones.** Say what code does for whom. A method does not "read" a hook, an error does not "sit on" a column, a concern does not "speak of" a rate.

  ```diff
  - `rate_attribute` reads the rate's column for the errors to sit on.
  + `rate_attribute` lets the concern add the error to the right
  + attribute: `product_id` on a visit or rule, `rate_id` on a service
  + delivery.
  ```

- **Leave the specs to the diff.** "Which the rule spec now pins down" tells the reader nothing the file list doesn't.
