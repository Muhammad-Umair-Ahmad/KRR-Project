# Diagnostic run using Qwen 1.5B

This run used the extended question set before the evaluation output layout and
generation counters were repaired. The automatic 10/10 score describes displayed
system answers, not ten successful grounded LLM answers: eight responses fell back
to the explicitly labelled evidence template, one used the LLM and one was a
deterministic refusal. Read each raw answer's `model` and `generation_note` fields.

Do not use this score as a claim of LLM accuracy or as the required original-CQ
experiment. The current default comparison uses ten verbatim original questions
and stores results under `<model>/questions/`, with explicit generation counters.
