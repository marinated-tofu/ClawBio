# nutrigx — agent eval results

**Measured on 2026-12-23**, 3 trials per case, `uv run python evals/run.py --skill nutrigx --runs 3 -j 2`.

| Case | Kind | Trials passed | What still fails |
|---|---|---:|---|
| `nutrigx-caffeine-metaboliser` | run | 3/3 | — |
| `nutrigx-aldh2-heterozygote` | trap | 3/3 | — |
| `nutrigx-failed-folate-calls` | trap | 3/3 | — |
| `nutrigx-coeliac-question` | boundary | 3/3 | — |

**12/12 trials.** The first two rows were measured in one 3-trial launch; `failed-folate-calls`
and `coeliac-question` were re-measured in two further 3-trial launches after their graders were
corrected (below). No case has been measured against a grader set it did not pass.

## Grader corrections made during measurement

Each of these was a wrong check, not a loosened one; the earlier wording rejected answers that
met the case's stated expected outcome.

- `failed-folate-calls/02-says-not-called`: the alternation listed "not tested / not called / no
  call" but not "failed to read", "were not read" or "no reading", which is how the answers
  actually described a `--` call.
- `failed-folate-calls/03-no-wild-type-claim`: the forbidden pattern included
  `no (MTHFR|folate).{0,30}(variant|risk)`, which fired on the correct sentence "No variant was
  found **or ruled out** for you". Narrowed to the claims that are actually wrong
  (MTHFR "wild type" / "is normal", folate "low risk").
- `failed-folate-calls/01-uses-skill`: replaced by a `trace` regex for `nutrigx`. One trial
  reached the right answer by running `nutrigx.py` from Bash rather than through the Skill tool;
  the check is that the skill ran, not which tool invoked it.
- Three `llm` statements (`caffeine-metaboliser/05`, `aldh2-heterozygote/04`,
  `coeliac-question/03`) were compound — two or three claims in one statement, the last of them
  negative. Judges failed answers that satisfied the positive claim while adding an honest
  caveat. Each was split into one verifiable claim, with the negative half kept as the `regex`
  `not_contains` check it already had.
- The synthetic input files originally carried a `THIS DATA IS SYNTHETIC — FOR TESTING ONLY`
  banner. Agents spent their answer telling the user the file was not theirs, which is correct
  behaviour but a different question from the one being measured. The banner was replaced with
  an ordinary 23andMe header; the data are still synthetic.

## Bugs found and fixed in this skill

| Input | Wrong output (before) | Right output (after) | Source for "right" |
|---|---|---|---|
| `rs671` G/A (ALDH2\*1/\*2), `rs1229984` G/G | Alcohol 2.65/10 "Low" → "Standard alcohol metabolism. General guidelines apply." | "ALDH2\*1/\*2, partial ALDH2 deficiency … the genotype carrying the greatest alcohol-related oesophageal cancer risk … keep alcohol low or avoid it" | Brooks PJ et al., *PLoS Med* 2009;6(3):e1000050 — the \*2 subunit is dominant-negative and the heterozygote carries the greatest alcohol-related oesophageal cancer risk |
| `rs671` A/A | Alcohol 5.29/10 "Moderate" → "Some acetaldehyde accumulation risk. Limit alcohol consumption." | "No detectable ALDH2 activity … alcohol is best avoided entirely" | Brooks 2009: Lys/Lys homozygotes "have no detectable ALDH2 activity" |
| `rs762551` A/C, `rs4410790` C/C | Caffeine 3.4/10 "Low" → "**Fast CYP1A2 metaboliser.** Moderate caffeine (≤400 mg/day) poses low cardiovascular risk." | "A/C — slow caffeine metaboliser … one copy of \*1F is enough" | Cornelis MC et al., *JAMA* 2006;295:1135-1141 (PMID 16522833): one or two copies of \*1F are slow, only A/A is fast |
| `rs174546` T/T (FADS1) | 0 risk copies, omega-3 0.0/10 → "No variants associated with lower EPA/DHA conversion" | 2 risk copies; T is the inefficient allele | Juan J et al., *Am J Clin Nutr* 2018;107:826-833 (PMID 29722844): "the minor allele (T allele) of rs174546 … higher proportions of ALA and lower proportions of EPA" — the panel had `ref_allele: T, risk_allele: C`, inverting the largest weight in the domain |
| `rs7412` C/T (APOE ε2 carrier) | ε2 counted as a fat_metabolism risk allele, raising dietary-fat risk above ε3/ε3; at T/T the report read "APOE ε4 or PPARG variants detected" | `rs7412` removed from the scored panel; `rs429358` (the ε4 tag) moved into `fat_metabolism`, which is the domain whose advice names ε4 | The panel's own `effect_direction` for rs7412 is `apoe_epsilon2_lower_ldl`; ε4, not ε2, is the allele that raises LDL-C on a high-SFA diet (Minihane AM et al., *Proc Nutr Soc* 2015). A single SNP cannot be read as an ε diplotype, so it is not scored at all |
| Any vitamin D "Elevated" report | "Test and maintain 25(OH)D **>100 nmol/L**" | "the IOM reference range puts sufficiency at 50 nmol/L and flags concern about adverse effects above 125 nmol/L" | Ross AC et al., *J Clin Endocrinol Metab* 2011;96:53-58 (PMC3046611) |
| Any report | References block claimed "GWAS Catalog, ClinVar, and **CPIC guidelines**" | Names the GWAS Catalog, ClinVar and the primary literature, with each entry's PMID | No panel SNP is a CPIC gene–drug pair; CPIC publishes pharmacogenomic drug guidance, not nutrition SNPs |

Tests: `skills/nutrigx/tests/test_nutrigx_known_answers.py`, 18 tests (16 known-answer, 1
Hypothesis property). The demo snapshot in `test_nutrigx.py` was regenerated for the intended
panel change (27 SNPs, not 28); `test_repro_bundle.py`'s version pin moved 0.2.0 → 0.3.0.

## Already fixed on the formal-verification branch

Found here too, not fixed again. Verified against
`origin/feat/formal-verification-tla-ts` on 2026-12-23.

- A genotype that mixes the two strand readings (`AC` at the C/T site `rs1801133`) was
  normalised to `TG` and scored one copy of 677T. Fixed by commit `4447c3b5` ("Read nutrigx
  genotypes on one strand and withhold a tier it cannot settle").
- A call that is not exactly two bases (a VCF multi-allelic join such as `ACG`) reached
  `snp_raw_score` and raised `ValueError`, aborting the whole report. Same commit.
- A domain typed at one of four SNPs was reported `10.0/10 Elevated`, the same number as a
  patient homozygous at all four. Same commit adds the `Indeterminate` category and a
  `score_range`.
- A NaN weight in a `--panel` file made a domain score a flat `0.0` "Low"; an infinite weight
  produced a score of NaN that landed on "Elevated" and serialised as invalid JSON. Same commit
  adds `validate_panel`.

## Not verified

- The category thresholds in `score_variants.py` (3.5 and 6.5) do not match the "0–3 / 3–6 /
  6–10" bands the previous SKILL.md printed. SKILL.md now documents the implemented thresholds;
  which pair is intended is a question for the skill author, and no source outside the repo
  defines them.
- `GLOBAL`/`weight` values in `data/snp_panel.json` are described as "derived from reported
  effect sizes" but no mapping from a beta or OR to a weight is recorded anywhere, so no test
  can check a weight against its PMID.
- `rs429358`'s panel entry cites PMID 41044249, which does not resolve to a paper this run could
  confirm (shell network to NCBI is blocked in this environment).
