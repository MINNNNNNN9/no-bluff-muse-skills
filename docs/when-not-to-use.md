# When not to use these skills

Evidence costs time. These skills earn it back on work where a false
"done" is expensive — and waste it where it is not.

## Skip proof_of_work when

- The change is a throwaway experiment you will delete either way.
  Verifying a spike to production standard slows the learning it was
  for. Say "unverified spike" and move on; honesty is the point, not
  ceremony.
- You are only reading code and reporting what you found. There is no
  claim of completion to verify — though file and line citations still
  apply, because "I read it" is also a claim.

## Skip evidence_code_review when

- The diff is purely mechanical (renames, formatting, generated files)
  and a tool already proved equivalence. Review the generator, not its
  output.
- You wrote the code and already ran proof_of_work on it. Reviewing
  your own fresh work with the same eyes adds little; a second person
  or a night of sleep beats a second pass.

## Skip root_cause_debugging when

- The failure is a typo with the error message pointing at the exact
  line. Fix it, run the test, done. Hypothesis tables are for failures
  whose cause is genuinely unknown.
- Production is down and a known-safe rollback exists. Roll back first,
  debug after. The investigation log can start once users are safe.

## The rule underneath

Never skip the sentence that says what was not checked. Skipping a
skill is a scheduling decision; skipping the disclosure is a bluff.
