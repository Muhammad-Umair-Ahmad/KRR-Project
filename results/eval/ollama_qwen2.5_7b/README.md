# Historical extended-question experiment

The flat files in this folder predate repository consolidation and use the former
ten-question set, now preserved as `eval/extended_questions.yaml`. They are historical
evidence, not a fresh run of the current code or ten verbatim original CQs.

The saved summary and raw records contain a known discrepancy: the spray-refusal
answer is marked incorrect, but rerunning the current abstention check on that saved
answer returns correct. The manual-review file mirrors the old automatic verdicts
and does not establish independent human review. Preserve the actual records and
discuss this limitation rather than quoting their score as a reviewed final result.

Current experiments, if present, are in named question-set subdirectories. Final
correctness must be reviewed against the expected source facts and actual answers.
