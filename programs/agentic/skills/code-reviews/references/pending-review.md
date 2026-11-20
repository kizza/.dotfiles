---
summary: Leaving findings on a pull request as a pending GitHub review, unpublished, for the human to edit and submit.
read_when:
  - The human asks for draft, pending or unpublished review comments on a pull request
---

# Pending review

Only when asked. A review's findings stay in the conversation and in remarks by default. When the human asks
for them as drafts on the pull request ("draft comments", "a pending review", "leave them unsubmitted"),
this is how. A pending review is visible only to its author, the owner of the `gh` token, until they submit
it from GitHub's Files changed tab.

`gh pr review` cannot do this. Every one of its modes submits. Use `gh api` and nothing that publishes:

- never set `event`, and never call `submitPullRequestReview`;
- never use `gh pr review` or `gh pr comment`.

## Steps

1. **Reuse a pending review if there is one.** GitHub allows one per author per pull request, and creating
   a second fails.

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

   The line must be in the pull request's diff. A finding about a file the pull request does not touch goes
   on the changed line that caused it, and names the other file in its body.

4. **Read it back.** Confirm the review is still `PENDING` and holds the expected number of threads.

## Writing the comments

Write each comment the way the human would write it on GitHub: in their voice, short, the claim and what
it costs, with the fix when it is one line. They edit before they submit, so a comment that says too little
is better than one that says too much.

Link every file, class or method a comment names elsewhere in the repository, so it can be clicked
through: a GitHub URL on `main`, at the line or range, such as
`` [`Foo#bar`](https://github.com/<owner>/<repo>/blob/main/app/models/foo.rb#L21-L25) ``. Take the line numbers
from `origin/main`, not the branch. Never link to the pull request's own branch, which goes stale once it
is rebased or merged. Code that exists only on the branch is named without a link, since the comment
already sits on the diff. Link a card or an issue the same way when the comment mentions one.

Report the pull request URL and the number of draft comments. Submitting is theirs.
