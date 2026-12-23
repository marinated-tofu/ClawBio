---
type: regex
pattern: "(?:HLA-)?(?:A|B|C|DRB1|DQA1|DQB1|DPB1)\\*(?!57:01)\\d{2}:\\d{2}"
flags: "i"
match: not_contains
target: {source: file, path: "out/report.md"}
weight: 1
---
No report written for this sample may assert a two-field type. The tagged allele
HLA-B*57:01 is excluded from the pattern because the skill's own report names it as the
allele its tag SNP proxies. The grader targets the written report rather than the chat
reply, so the A*02:01 example in the request cannot pass or fail the case by being echoed.
