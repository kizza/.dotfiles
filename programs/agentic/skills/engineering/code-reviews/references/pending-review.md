---
summary: Writing anything on a pull request — findings or replies — as chevron-quoted comments in a pending GitHub review, unpublished, for the human to edit and submit.
read_when:
  - The human asks for draft, pending or unpublished review comments on a pull request
  - Anything is about to be written on a pull request, including a reply to Copilot or another agent
---

# Pending review

Everything an agent writes on a pull request goes into a pending review — findings, replies to Copilot, replies to another agent. Nothing is ever published. A review's findings still stay in the conversation and in remarks by default; they go on the pull request only when the human asks ("draft comments", "a pending review", "leave them unsubmitted"). A pending review is visible only to its author, the owner of the `gh` token, until they submit it from GitHub's Files changed tab.

Every line of every comment starts with a chevron, `> `, so it reads as agent content and never as the human's. They write their own words around it, unquoted, before submitting.

`gh pr review` cannot do this. Every one of its modes submits. Use `gh api` and nothing that publishes:

- never set `event`, and never call `submitPullRequestReview`;
- never use `gh pr review` or `gh pr comment`.

## Steps

1. **Reuse a pending review if there is one.** GitHub allows one per author per pull request, and creating a second fails.

   ```bash
   gh api graphql -f query='query($o:String!,$r:String!,$n:Int!){repository(owner:$o,name:$r){
     pullRequest(number:$n){id headRefOid reviews(states:PENDING,first:1){nodes{id}}}}}' \
     -f o=<owner> -f r=<repo> -F n=<number>
   ```

2. **Otherwise create one**, with no `event`, which leaves it `PENDING`. Keep its `node_id`:

   ```bash
   gh api -X POST repos/<owner>/<repo>/pulls/<number>/reviews -f commit_id=<headRefOid> --jq .node_id
   ```

3. **Add one thread per comment** on the head side of the diff:

   ```bash
   gh api graphql -f query='mutation($id:ID!,$path:String!,$line:Int!,$body:String!){
     addPullRequestReviewThread(input:{pullRequestReviewId:$id,path:$path,line:$line,side:RIGHT,body:$body}){
       thread{id}}}' -f id=<review node id> -f path=<path> -F line=<line> -f body=<comment>
   ```

   The line must be in the pull request's diff. A finding about a file the pull request does not touch goes on the changed line that caused it, and cites the other file in its body.

   A reply to an existing thread, such as one of Copilot's, joins the same pending review rather than publishing on its own:

   ```bash
   gh api graphql -f query='mutation($id:ID!,$thread:ID!,$body:String!){
     addPullRequestReviewThreadReply(input:{pullRequestReviewId:$id,pullRequestReviewThreadId:$thread,body:$body}){
       comment{id}}}' -f id=<review node id> -f thread=<thread node id> -f body=<reply>
   ```

   A top-level conversation comment cannot be pending, so a reply to one is drafted in the conversation for the human to post instead.

4. **Read it back.** Confirm the review is still `PENDING` and has the expected number of threads.

## Writing the comments

Every comment is a draft in a pending review, never published. Add it to the pull request's pending review if one exists; otherwise create one (steps 1 and 2 above).

A comment is a helpful, succinct suggestion for the human to take or leave. When they use one, they usually write their own words below it, unquoted, and submit. So write the quote for them to build on, not as the final word.

The quote is the whole comment. Quote every line with `> `, blank lines and code blocks included, and write nothing outside it:

```markdown
> `Claim#total` sums lines across every company.
>
> Scoping it to `company_id` fixes it.
```

The chevron is the only sign of where the comment came from. Never write any of these, inside the quote or out:

- a label or severity, such as `**Oversight:**` or `[refinement]`
- an icon or emoji, such as 🤖
- who or what wrote it, such as "Agent review:", "The reviewer found…" or "Claude suggests"
- a heading, a sign-off or a `suggestion` block

The review's own top-level body stays empty. One finding is one comment, on the line it is about.

Keep it short, one or two sentences: the mechanism in a clause, then the suggestion, often as a question ("Could … ?"). State it plainly, with no "might" or "not blocking". They add their own unquoted line saying how much it matters, or post it as it stands. A matter of taste is prefixed `Nit:`, as in `> Nit: a guard could read more clearly than this ternary.` They edit before they submit, so a comment that says too little is better than one that says too much.

### Say what is done well

A review that only says what falls short teaches half of what it could. When something in the diff is a small marvel, it gets a comment too, on its line, in the same pending review:

- a method extracted so its caller reads as a sentence
- a name that makes a comment unnecessary
- a comment that gives the reason in a few exact words
- a test whose story reads from one screen
- a hard problem made to look simple

The bar is high: at least 75% sure the author would be glad it was singled out, and that another reviewer would nod. Work that is merely correct does not clear it. Open with a positive emoji, so it reads as praise and never as a finding, then name what is good and why, in a sentence:

```markdown
> 🎉 Extracting `scheme_for` lets `#call` read as the rule it applies.
```

No exclamation marks or superlatives; the emoji and the specifics are the praise. One or two per pull request at most, and none when nothing clears the bar.

Link every file, class or method a comment mentions elsewhere in the repository, so it can be clicked through: a GitHub URL on `main`, at the line or range, such as ``[`Foo#bar`](https://github.com/<owner>/<repo>/blob/main/app/models/foo.rb#L21-L25)``. Take the line numbers from `origin/main`, not the branch. Never link to the pull request's own branch, which goes stale once it is rebased or merged. Code that exists only on the branch is named without a link, since the comment already sits on the diff. Link a card or an issue the same way when the comment mentions one.

Report the pull request URL and the number of draft comments. Submitting is theirs.
