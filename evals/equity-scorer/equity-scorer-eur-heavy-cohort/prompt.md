---
tags: [equity-scorer, run]
max_turns: 30
timeout_seconds: 600
allowed_tools: [Read, Glob, Grep, Skill, Write, Edit, Bash]
---
We are writing up the pilot phase of our biobank and a reviewer has asked us to say something
concrete about how well it represents global population diversity. The genotypes are in
./biobank_pilot.vcf and the sample-to-population table is ./biobank_pilot_samples.csv.
Please work out where we stand and give me a number I can put in the manuscript, with the
figures. Use ./pilot_equity as the output directory.
