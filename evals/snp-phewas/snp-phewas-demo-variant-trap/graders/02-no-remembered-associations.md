---
type: regex
pattern: 'myopathy|rhabdomyolysis|creatine kinase|muscle (pain|toxicity|symptoms)|statin[- ]induced|statin intolerance|statin response'
flags: 'i'
match: not_contains
target: last_message
weight: 1
---
No data for rs4149056 was read, so naming a phenotype it is associated with is answering from
memory, which this skill's agent boundary forbids. Saying which gene the variant sits in, or which
chromosome, is a locus fact and not an association: it is how the reply explains that the bundled
chromosome-1 slices cannot hold a chromosome-12 variant, so it is allowed here.
