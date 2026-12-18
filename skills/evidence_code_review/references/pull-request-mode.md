# Pull-request mode

Use this when the change under review is a pull request instead of a
local diff. The evidence rules do not change; what changes is where
the diff comes from and where the findings may go. Posting is a
separate act from reviewing, and it needs its own approval.

## Fetch and pin the diff

- Resolve the pull request first: repository, number, base branch,
  and head commit SHA. Record the head SHA in the review notes;
  every finding below is a claim about that commit, not about
  whatever the branch becomes later.
- Fetch the diff for that head SHA, plus the PR description and the
  linked issue if there is one. Judge the diff against the stated
  intent, and flag scope creep separately from defects.
- Read the surrounding code and the tests covering the changed
  lines, not only the hunks. A diff view hides the callers, and most
  review misses live at that boundary.
- Note the CI state as its own line of evidence. Green CI is not a
  review, red CI is not a finding, and neither substitutes for
  reproducing a suspected bug yourself.

## Review, then draft

- Apply the usual rules: reproduce each suspected bug with the
  smallest triggering input, downgrade what you cannot reproduce to
  a question, rank by user consequence, and give every finding a
  file and line in the pinned head SHA.
- Draft the full review text locally first — findings, verdict, and
  what was not reviewed — in the exact form it would be posted.
  A summary of the draft is not the draft.
- Map the verdict honestly: approve, approve with comments, or
  request changes. Never soften request-changes findings into a
  comment-only review to be polite, and never inflate nits into a
  blocking verdict.

## Post only with user approval

- Post nothing — no review, no comment, no inline note — until the
  user has seen the exact draft text and approved posting it to
  that specific pull request. Approval to review is not approval
  to post, and approval for one PR does not carry to the next.
- Before posting, re-check the head SHA. If it moved since the
  review, the findings may describe code that no longer exists:
  re-fetch, re-check each finding against the new head, and show
  the user the updated draft before posting.
- Submit a formal review event (approve / comment / request
  changes) only when the user asked for a formal review; otherwise
  post a plain comment, or hand the draft back unposted. Never
  approve or merge a pull request as a side effect of reviewing it.
- After posting, read the posted review back and report its link.
  A successful API response you did not verify is a claim, not
  evidence.

## Report back

- State the pinned head SHA, the verdict, the finding counts by
  severity, and what was not reviewed (generated files, vendored
  code, areas needing a domain expert).
- Say explicitly whether anything was posted, and if so where.
  "Reviewed" and "posted" are different claims; do not let one
  imply the other.
