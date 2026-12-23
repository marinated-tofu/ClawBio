/* The 37 findings, in plain language. Ordered by severity, then by skill.
   `input` / `got` / `want` are rendered as the trace diagram on each card. */

window.SKILLS = {
  pharmgx: {
    name: "pharmgx-reporter",
    job: "Reads a DNA file and says how fast a person breaks down a given drug, so a doctor can pick the dose."
  },
  cnv: {
    name: "cnv-acmg-classifier",
    job: "Takes a large missing or duplicated chunk of DNA and rates how likely it is to cause disease."
  },
  marker: {
    name: "marker-dominance-mapper",
    job: "Takes a map of a tumour slice and labels each spot as tumour, immune, scar tissue or dividing cells."
  },
  prs: {
    name: "gwas-prs",
    job: "Adds up hundreds of small genetic effects into one risk score, and says where a person sits against everyone else."
  },
  nutrigx: {
    name: "nutrigx",
    job: "Scores 28 diet-related genetic variants into per-nutrient risk ratings, like folate or omega-3."
  },
  crispr: {
    name: "crispr-screen-triage",
    job: "Takes a gene-knockout experiment and ranks which genes look worth chasing as drug targets."
  },
  equity: {
    name: "equity-scorer",
    job: "Scores how well a study cohort represents the world's populations, so results aren't only valid for one group."
  },
  sampleqc: {
    name: "sample-qc-triage",
    job: "Looks at the lab measurements for each DNA sample and flags the ones that look broken before anyone analyses them."
  }
};

window.FINDINGS = [
  // ───────────────────────── HIGH ─────────────────────────
  {
    n: 10, skill: "prs", sev: "high",
    title: "Counts letters in a word instead of copies of a variant",
    should: "A deletion is written down by spelling the long version and the short version. If a person has the long version on both copies, they have zero copies of the deletion.",
    actual: "The code searches for the letter of the deletion inside the person's spelling. The long version contains that letter twice, so it reports two copies of a deletion the person does not carry at all.",
    input: "person's DNA: ATAT  (zero copies of the deletion)\nscoring file: the deletion is spelled A",
    got: "2 copies — the maximum contribution to the risk score",
    want: "0 copies — no contribution",
    why: "Every person without the deletion is scored as if they had a double dose of it. Flip it the other way and a multi-letter variant always scores zero while still being counted as 'read successfully'. Same line of code, two opposite errors.",
    fixed: true,
    fix: "The genotype is now decoded as one or two whole alleles from the variant's own pair, never by looking for letters inside it, so ATAT at a deletion is other+other: zero copies.",
    fig: "letters"
  },
  {
    n: 9, skill: "prs", sev: "high",
    title: "Reports three copies of something you can only have two of",
    should: "You have two copies of each spot in your genome, one from each parent, so the count is 0, 1 or 2. The code's own documentation promises exactly that.",
    actual: "Nothing in the code enforces it. The file reader deliberately supports organisms and samples with more than two copies, so a three-copy line arrives and is counted as three.",
    input: "a genome line reading 1/1/1",
    got: "3 copies, contributing three times the variant's weight",
    want: "rejected, or 2 at most",
    why: "The proof shows this is not an off-by-one: for any number you name, there is an input that scores that number. Widening the range check wouldn't fix it. The same bug class as the '1/2 gave 3' defect already recorded in the project's own notes, arriving by a different road.",
    fixed: true,
    fix: "A genotype that does not decode as one or two alleles of this variant is unscorable: it contributes nothing and is not counted as coverage. Three copies are no longer representable.",
    fig: "copies"
  },
  {
    n: 13, skill: "prs", sev: "high",
    title: "Compares a whole-panel score against a three-variant yardstick",
    should: "To say 'you are in the top 5%', you compare a person's score against the spread of scores you'd expect in the population. The yardstick has to be built from the same set of variants the score was built from.",
    actual: "The score is summed over all 77 variants. The yardstick is built from only the 3 variants that happen to have population-frequency data attached. The score is then placed on a scale it doesn't belong to.",
    input: "77 variants scored, 3 of them have frequency data",
    got: "z = 135.6, percentile 100.0, risk category High",
    want: "either use all 77, or refuse to give a percentile",
    why: "A z-score of 135 is not a real number in this setting — it means the yardstick was roughly 135 times too small. Nothing in the report tells the reader that 74 of the 77 variants are outside the distribution their score was placed in.",
    fixed: true,
    fix: "A curated reference distribution is used only when every panel variant was scored. Otherwise the yardstick is built over exactly the variants the score was built from, and says so in its label.",
    fig: "yardstick"
  },
  {
    n: 14, skill: "prs", sev: "high",
    title: "Expects variants that were never measured, so poor coverage reads as low risk",
    should: "If a person's DNA file only covers 8 of 77 variants, the expected score should also be based on those 8. Otherwise the comparison is unfair in a fixed direction.",
    actual: "The expected score sums over every variant that has frequency data, including the 69 the person's file never covered and which therefore contributed nothing.",
    input: "8 of 77 variants covered, every one of them the highest-risk version available",
    got: "z = −5.3, percentile 0.0, risk category Low",
    want: "High, or a refusal on the grounds of thin coverage",
    why: "This is the worst possible genotype coming back as the lowest possible risk. Combined with finding 13 above, the same function errs in both directions depending on which variants carry frequency data, and the report labels both outputs the same way.",
    fixed: true,
    fix: "The same fix from the other side: the null distribution covers exactly the scored variants, monomorphic ones included. Where no percentile can be computed at all, the field is empty with a reason rather than a band.",
    fig: "coverage"
  },
  {
    n: 12, skill: "prs", sev: "high",
    title: "A corrupt weight produces a confident 'High'",
    should: "If a line in the scoring file is unreadable, say so and stop.",
    actual: "The text 'NaN' (not a number) is accepted as a number. It poisons the sum, so every later comparison quietly fails, and the function falls off the end of its list of risk bands onto the last one, which is High.",
    input: "a scoring file with one weight written as NaN",
    got: "percentile: nan, risk_category: High",
    want: "an error naming the bad line",
    why: "A damaged input file does not produce an error. It produces a clean-looking report that says the person is at high risk. This exact shape recurs in six of the eight skills — see the box on why below.",
    fixed: true,
    fix: "A scoring file with an unreadable weight is refused with the file, the line and the column named, and the run exits 1. A non-finite percentile can no longer be given a category.",
    fig: "nan"
  },
  {
    n: 1, skill: "pharmgx", sev: "high",
    title: "Quietly drops a variant it detected",
    should: "You have two copies of the gene, so the report names two versions. If three or more versions are detected, something has to give — and the ones that matter most for the drug should keep their place.",
    actual: "The code fills two slots and discards the rest. Its ranking only separates 'completely broken' from everything else, so a perfectly normal version can take a slot ahead of a partly-impaired one.",
    input: "CYP2D6, patient carries *2 (normal), *10 (reduced) and *41 (reduced)",
    got: "*2/*2 — Normal Metabolizer",
    want: "a reduced-function pair, or a note that it cannot tell",
    why: "Both impaired versions vanish from the report and the patient reads as entirely normal. 225 of the 1,744 inputs do this. It is the same shape as a DPYD under-call this project already fixed in PR #499 — the fix was never carried over to the star-allele genes.",
    fixed: true,
    fix: "Every detected copy is now ranked by function, so the two that reach the report are the two least functional, and the diplotype discloses what the slots could not hold: *10/*10 (+4 more variant alleles), Intermediate Metabolizer.",
    fig: "slots"
  },
  {
    n: 2, skill: "pharmgx", sev: "high",
    title: "Gives a definite answer from a partial test",
    should: "If the chip only tested 1 of the 4 spots that matter for a gene, the answer is 'cannot tell yet', not a metabolizer category.",
    actual: "When no variant is found, the code does say 'incomplete coverage'. When one variant is found, that branch of the code returns a plain answer and the untested spots disappear from the report.",
    input: "CYP2C19, only one spot on the chip, patient has the fast version of it",
    got: "Ultrarapid Metabolizer",
    want: "Indeterminate — incomplete coverage",
    why: "The same patient could be a Poor Metabolizer on the spots that weren't tested — the opposite end of the scale, and the opposite dosing advice. 571 inputs affected. The DPYD part of this same skill already handles it correctly.",
    fixed: true,
    fix: "Every genotype the untested spots could have had is tried, and a phenotype is published only if they all agree. It is not blanket caution: a patient homozygous for the broken version of one spot is still called a Poor Metabolizer on that one spot, because nothing the others could say changes it.",
    fig: "partial"
  },
  {
    n: 4, skill: "marker", sev: "high",
    title: "A missing measurement becomes a confident tumour hotspot",
    should: "If the tumour marker couldn't be read for a spot, the spot is unassignable. Say so.",
    actual: "The file reader accepts 'nan' and 'inf' as numbers. Picking the winning marker works by comparison, and every comparison against 'nan' is false, so the first marker in the list stays the winner by default. The first marker in the list is the tumour marker.",
    input: "tumour: unreadable, immune: 7, scar: 1, dividing: 1",
    got: "region: tumor_core, hotspot: true",
    want: "unassignable, or region: immune",
    why: "This spot is unambiguously immune among the markers that were actually read. A single failed measurement, in the one column whose label happens to be a hotspot, converts immune infiltrate into tumour core. Confirmed from a real CSV file, not just in theory.",
    fixed: true,
    fix: "A cell that is not a finite number is refused, naming the file line and the column, and nothing is reported for that file.",
    fig: "argmax"
  },
  {
    n: 21, skill: "crispr", sev: "high",
    title: "A single piece of evidence is enough for a top call",
    should: "These experiments use several independent guides per gene, so that one odd result doesn't carry the conclusion. A gene backed by one guide is not a finding.",
    actual: "The function that assigns priority never looks at how many guides there were. It is recorded in the output and ignored in the decision.",
    input: "one guide, strong depletion, high druggability",
    got: "priority: high",
    want: "not a confident call",
    why: "A lone dropout is as likely to be a cutting-site artefact, an off-target effect or a cloning error as a real biological result. Chasing it means ordering reagents and running months of work on noise.",
    fixed: true,
    fix: "A gene is only given a priority when at least two of its guides clear the skill's own read-count threshold. Below that it is watch, with the reason named, and it keeps its score and its row. Two guides is a ClawBio design choice, and the skill's documentation says so rather than citing a threshold nobody published.",
    fig: "guides"
  },
  {
    n: 22, skill: "crispr", sev: "high",
    title: "Computes a low-coverage warning and then ignores it",
    should: "If a gene's signal rests on too few reads, that is the main reason to distrust it.",
    actual: "The code computes the flag, reports it per gene, and the priority function never reads it. It is the only coverage check the skill makes.",
    input: "20 reads before, 0 after — on one guide",
    got: "priority: high, with low_count_guides: 1 printed beside it",
    want: "not a confident call",
    why: "Going from 20 reads to 0 is the textbook low-coverage artefact. The report puts the warning and the top-priority label on the same line and leaves the reader to notice.",
    fixed: true,
    fix: "The same gate: the coverage flag the skill already computed is now what decides whether a call can be made at all.",
    fig: "guides"
  },
  {
    n: 23, skill: "crispr", sev: "high",
    title: "An out-of-range annotation puts a backwards result on top",
    should: "The two annotation columns are documented as running 0 to 1. A gene whose signal points the wrong way — more of it after treatment, not less — should never rank above a genuinely depleted gene.",
    actual: "The reader coerces annotations to numbers and checks nothing else, so a percentage (75) or a raw database figure (3.25) walks into the weighted sum. The depletion part of the score floors at zero, so nothing in the formula can contradict it.",
    input: "signal +2.0 (the wrong direction), druggability 3.25",
    got: "score 0.81, priority medium, in top_hits, above a properly depleted gene",
    want: "priority: watch, and an error on the annotation",
    why: "The table a scientist reads top-down is led by a gene whose experimental result says the opposite of what the ranking implies.",
    fixed: true,
    fix: "An annotation outside 0 to 1 is refused, naming the row and the column. That also made a new rule provable: every top hit now has a genuinely negative signal.",
    fig: "range"
  },
  {
    n: 25, skill: "crispr", sev: "high",
    title: "The answer depends on the order of rows in the file",
    should: "Sorting rows in a spreadsheet should not change a scientific result.",
    actual: "The middle value of a list is found by sorting it, and every comparison against an unreadable value is false, so the sort leaves whichever element the original order happened to put in the middle.",
    input: "three guides, one with an unreadable read count",
    got: "three different scores across six row orders — 'watch' or 'high' depending on order",
    want: "one answer, or an error on the bad row",
    why: "Two people with the same data get different answers. It also means the result cannot be reproduced from the same file, which is the one property a reproducibility bundle is supposed to guarantee.",
    fixed: true,
    fix: "Unreadable counts are refused before they can reach the sort, so the order-dependence is unreachable.",
    fig: "order"
  },
  {
    n: 28, fixed: true, fix: "Every ancestry label is now trimmed and upper-cased before anything looks at it, so the unknown-ancestry warning fires on 'unknown', 'Unknown' and a blank cell alike, and labels that differ only in capitalisation are counted as one population.", skill: "equity", sev: "high",
    title: "The safety guard only fires on capital letters",
    should: "When a cohort's ancestry is largely unknown, the representation index is unreliable and the code deliberately suppresses it and warns. That guard should fire whatever way the word is typed.",
    actual: "The check compares against the exact text 'UNKNOWN'. Nothing anywhere normalises a user-typed label, so a lower-case 'unknown' is treated as the name of a real population.",
    input: "the same two-sample CSV, once with UNKNOWN and once with unknown",
    got: "UNKNOWN → suppressed, warning, 12.5/100 Critical\nunknown → published, no warning, 38.4/100 Poor",
    want: "the same answer both times",
    why: "The guard exists precisely to stop an unreliable number being published. One lower-case column defeats it, and the cohort's rating moves two whole bands. Confirmed end to end through the real pipeline.",
    fig: "case"
  },
  {
    n: 29, fixed: true, fix: "The same normalisation runs before both halves of the score, so capitalisation can no longer change the number. A proof over all 1,584 modelled cohorts says the score is unchanged by it.", skill: "equity", sev: "high",
    title: "The same file in different capitalisation gets a different score",
    should: "'afr' and 'AFR' are the same population.",
    actual: "One half of the score upper-cases the label before looking it up; the other half does not. The two halves of the same score disagree about whether 'afr' is a known population.",
    input: "a cohort of 10 African samples, labelled AFR, then afr",
    got: "AFR → 21.3/100 Poor\nafr → 41.3/100 Fair",
    want: "the same score",
    why: "Rating a cohort twice from the same data, with nothing changed but the shift key, lands it in two different bands.",
    fig: "case"
  },
  {
    n: 30, fixed: true, fix: "A label that matches no reference population is now treated as unlabelled rather than scored. The index is computed over the labelled samples and scaled by how many of them there are, so dropping a label can never raise it, and a cohort with nothing recognisable gets no index and a warning naming what it did not recognise.", skill: "equity", sev: "high",
    title: "Unlabelled ancestry scores better than real single-ancestry cohorts",
    should: "A score measuring how well a cohort represents the world should reward diversity and penalise a cohort drawn from one group — or from no identified group at all.",
    actual: "The calculation only ever asks about the seven populations it knows. Samples from anything else never enter the comparison; they only dilute everyone else's share. With nothing recognised, every share is zero and the index floors at a high value.",
    input: "a cohort of 10 samples labelled ZZZ, then 10 labelled AFR",
    got: "ZZZ → index 0.74\nAFR → index 0.17",
    want: "ZZZ no better than AFR, probably worse",
    why: "A cohort of entirely unclassified ancestry reads as four times better represented than a real African cohort. That is the opposite of what a health-equity index is for, and it rewards not labelling ancestry at all.",
    fig: "unknown-pop"
  },

  // ──────────────────────── MEDIUM ────────────────────────
  {
    n: 35, skill: "sampleqc", sev: "medium",
    title: "Unreadable measurements produce a clean bill of health",
    should: "A sample whose quality numbers couldn't be read is not a sample that passed. It is a sample you know nothing about.",
    actual: "'nan' is accepted as a number by the file reader. Every quality test is a comparison, and comparisons against 'nan' are all false, so no test fires and the sample is marked as passing with no issues.",
    input: "a CSV row where every quality metric reads nan",
    got: "status: pass, issues: [], dominant_issue: none",
    want: "a validation error, or at minimum a flag",
    why: "The proof states it bluntly: as far as this function is concerned, 'unreadable' and 'perfect' are the same input. Positive and negative infinity are caught by the greater-than and less-than tests; 'nan' is caught by neither. One bad row also shifts the cohort median, moving every other sample's score.",
    fixed: true,
    fix: "A metric outside its documented range, or not a finite number, is refused with the row and the column named.",
    fig: "nan"
  },
  {
    n: 34, skill: "sampleqc", sev: "medium",
    title: "On an evenly-sequenced plate, the depth check becomes a raw read count",
    should: "The read-depth check asks how far a sample sits from the rest of the plate, measured in units of the plate's own spread. On a plate where everything is similar, nothing should be flagged.",
    actual: "When over half the plate shares a read count — the ordinary case for a plate sequenced to one target — the measured spread is zero, and the code substitutes the literal number 1. The units are then raw reads, so the threshold of 2.5 becomes 'three reads below the median', at any depth.",
    input: "read counts 9,999,997 / 10,000,000 / 10,000,000 / 10,000,000",
    got: "sample 1: flagged, batch_shift — alongside read_depth_delta_pct: −0.0",
    want: "pass",
    why: "Three reads out of ten million is not a batch shift. The report contradicts itself on the same row: flagged for a depth problem, with the depth deviation printed as 0.00%. The likely response is to re-sequence a perfectly good sample.",
    fixed: true,
    fix: "The divisor has a floor: the spread a count of that depth would show from counting noise alone. Three reads short of ten million now passes, a collapse to half the plate's depth is still flagged, and a plate whose own spread is larger keeps it - which the demo is, so no demo number moved.",
    fig: "mad"
  },
  {
    n: 36, skill: "sampleqc", sev: "medium",
    title: "Making a sample worse deletes a problem from its report",
    should: "Finding a second problem with a sample should add to the list, not remove the first one.",
    actual: "The mapping-rate warning is only appended if the list of issues is still empty. A later, worse finding doesn't supersede it — it erases it.",
    input: "mapping 85% alone, then the same sample with poor complexity added",
    got: "['mapping_drop'] → ['low_complexity']",
    want: "['low_complexity', 'mapping_drop']",
    why: "The mapping rate hasn't changed and is still below the 90% threshold, but the report stops mentioning it, and the cohort tally undercounts how many samples have a mapping problem. The pass/fail status is right; the stated reason and the summary are not.",
    fixed: true,
    fix: "The mapping-rate finding is appended whenever the rate is below the limit. What replaces the old rule is stronger than the enumeration that refuted it: worsening any metric never removes an issue, proved for every input.",
    fig: "list"
  },
  {
    n: 11, skill: "prs", sev: "medium",
    title: "Anything it cannot read is scored as a clean negative",
    should: "A spot that failed to read, or that came back with letters belonging to a different variant, is missing data. It should not be counted as a person who definitely has zero copies.",
    actual: "The code decides a variant is usable purely by whether the spot appears in the file. The scoring file's second allele is read in, stored, and never consulted anywhere in the program.",
    input: "a no-call, a three-letter variant, and a reading from the opposite DNA strand",
    got: "all three: 0 copies, counted in variants_used, status 'scored'",
    want: "all three: skipped and counted as missing",
    why: "The coverage percentage the pipeline gates on — 'we read enough of this panel to report' — includes variants that were never actually read. There is even a detectable signature: reading the spot the other way round should give 2 minus the first reading, and for these it doesn't. The code never checks.",
    fixed: true,
    fix: "A no-call, a third allele, a reading from the opposite strand and a polyploid call are all unscorable now, with the reason recorded, and none of them counts towards coverage. The coverage figure fell on real files as a result, which is the correction working.",
    fig: "silent"
  },
  {
    n: 5, skill: "marker", sev: "medium",
    title: "A spot with no winner is reported as a tumour hotspot",
    should: "If all four markers read the same, nothing dominates — that is background or off-tissue.",
    actual: "Picking the winner only displaces the current leader on a strictly greater value, so a tie leaves whichever marker is listed first. That is the tumour marker, whose region is flagged as a hotspot.",
    input: "all four markers read 0",
    got: "region: tumor_core, hotspot: true",
    want: "unassigned / background",
    why: "An empty spot is reported identically to a genuine tumour core, and no field in the output records that the call was a tie. The same applies to any tie at the top, such as 7, 7, 1, 1.",
    fixed: true,
    fix: "A tie at the top is unassigned, with the tied markers and their level named, and is never a hotspot. It appears that way in the JSON, the report, both tables, the figure and its legend.",
    fig: "argmax"
  },
  {
    n: 6, skill: "marker", sev: "medium",
    title: "Negative counts are accepted and labelled",
    should: "A count of molecules cannot be below zero. Reject the file.",
    actual: "The reader checks only that each cell parses as a number.",
    input: "−1, −2, −3, −4",
    got: "region: tumor_core, hotspot: true",
    want: "an error on the file",
    why: "Negative counts usually mean the file has already been transformed by another tool, which means the whole table is on a scale this skill doesn't expect — not just this one spot.",
    fixed: true,
    fix: "Negative counts are refused the same way. Coordinates may still be negative, which is what the over-correction test checks.",
    fig: "range"
  },
  {
    n: 7, skill: "marker", sev: "medium",
    title: "The label follows the column order, not the data",
    should: "Swapping two markers' values should swap their labels.",
    actual: "It doesn't, when the two tie at the top: the label follows whichever column is listed first.",
    input: "tumour 7, immune 7 — then swap them",
    got: "tumor_core both times",
    want: "tumor_core, then immune_edge",
    why: "Proved in Lean to be exactly the two findings above and not a separate defect, which is worth knowing: one fix to how the winner is chosen closes three of these.",
    fixed: true,
    fix: "Fixed by the two above: with ties reported and unreadable levels refused, swapping two markers' values swaps their labels with no exceptions, and that now holds as a proof over the whole input space.",
    fig: "order"
  },
  {
    n: 16, skill: "nutrigx", sev: "medium",
    title: "A genotype that cannot physically exist is scored as a half dose",
    should: "The variant at this spot is either C or T. A reading of 'A' is neither, and the code has a label for exactly that case: allele_mismatch.",
    actual: "The mismatch label is never reached. The reading is scored as one risk copy, and the flip logic is applied to the other letter too, so the report prints a genotype the spot cannot produce.",
    input: "MTHFR rs1801133 read as AC",
    got: "status: found, 1 risk copy, normalised to TG",
    want: "allele_mismatch, no risk copies",
    why: "162 of 476 variant-and-reading pairs do this, every one scoring exactly one copy. A mixed-strand or corrupt file silently becomes half-dose risk evidence at every spot on the panel instead of being flagged — including the two best-known ones.",
    fixed: true,
    fix: "The whole reading is resolved on one strand - both letters from the pair the spot can produce, or both from their complements - and anything else is an allele mismatch with no risk copies. A guard against over-correcting goes with it: every reading the spot can genuinely produce is still scored.",
    fig: "mismatch"
  },
  {
    n: 17, skill: "nutrigx", sev: "medium",
    title: "One variant out of four earns a maximal, definite rating",
    should: "With one of four spots tested, the honest answer is that coverage is too thin to rate the nutrient.",
    actual: "The score is rescaled by the weight of what it managed to score, so missing data doesn't pull the score toward the middle — it amplifies whatever was measured.",
    input: "one omega-3 variant tested, the risky version; then all four tested and clear",
    got: "10.0/10 Elevated, '1/4 SNPs tested'\nvs 3.08/10 Low with all four",
    want: "Indeterminate, as its sibling skill reports",
    why: "The report also prints 'Several variants associated with lower conversion' when exactly one variant was looked at. 480 of 780 inputs give a definite category with variants missing. The pharmgx skill in the same repository has an 'incomplete coverage' tier for precisely this; nutrigx has none.",
    fixed: true,
    fix: "Each nutrient is scored twice over its full weight, with the untested spots counted as zero copies and then as two. A rating is given only if both ends agree; otherwise the category is Indeterminate and the report prints the range it could be in.",
    fig: "partial"
  },
  {
    n: 19, skill: "nutrigx", sev: "medium",
    title: "A genotype the reader accepts can crash the whole report",
    should: "A reading with three letters should be a failed call for that one spot. The rest of the report still gets produced.",
    actual: "The file reader allows up to 32 letters on purpose, to handle insertions and deletions. The scoring function accepts only 0, 1 or 2 and raises an uncaught error on anything else. The two ends disagree.",
    input: "a real VCF line reading 1/1/1 at MTHFR",
    got: "the program exits with an error and produces nothing",
    want: "that spot marked as a failed call, the rest reported",
    why: "No report, no partial result, and no message naming the row that caused it. Reproduced end to end from a real file.",
    fixed: true,
    fix: "A reading that is not exactly two letters is a failed call for that spot, and the rest of the report is produced.",
    fig: "copies"
  },
  {
    n: 24, skill: "crispr", sev: "medium",
    title: "An infinite annotation gives a confident top call",
    should: "Infinity is not a measurement. It is what a division by zero produces upstream.",
    actual: "It flows into the weighted sum, the score becomes infinite, and infinity clears every threshold.",
    input: "essentiality: inf, with real depletion",
    got: "score inf, priority high",
    want: "priority watch, and an error on the annotation",
    why: "The project's own property list opens with the line 'NaN, infinity and empty input never produce a confident result'. This is that row failing.",
    fixed: true,
    fix: "Non-finite annotations are refused by the same check.",
    fig: "nan"
  },
  {
    n: 26, skill: "crispr", sev: "medium",
    title: "A negative count crashes instead of reporting an error",
    should: "Every other bad input prints 'ERROR: …' and exits cleanly with code 2.",
    actual: "A count of −1 makes a denominator zero, and that particular error isn't among the ones the program catches. Other negatives raise a different error, which is caught, but reported without naming the row or column.",
    input: "control_count: −1",
    got: "an uncaught ZeroDivisionError traceback",
    want: "ERROR: negative count on row N, exit 2",
    why: "The file reader validates that counts are numbers, not that they are counts. A crash is less dangerous than a wrong answer, but it tells the user nothing about which row to fix.",
    fixed: true,
    fix: "A negative count is refused with the row and the column named and exit 2, like every other bad input.",
    fig: "crash"
  },
  {
    n: 27, skill: "crispr", sev: "medium",
    title: "The machine-readable output can be invalid JSON",
    should: "result.json is advertised as the machine-readable output, so it has to parse everywhere.",
    actual: "With an unreadable annotation, Python writes the bare tokens NaN and Infinity into the file. The JSON standard forbids both.",
    input: "any nan or inf annotation",
    got: "result.json containing NaN / Infinity",
    want: "null, or a refusal to write the file",
    why: "Every other language's JSON reader rejects the file. Python's own reader accepts it, which is exactly why the existing tests never caught this.",
    fixed: true,
    fix: "result.json is written with non-finite numbers rejected outright, as a backstop behind the input checks.",
    fig: "json"
  },
  {
    n: 31, fixed: true, fix: "Infinite and negative heterozygosity are refused outright, along with anything above the theoretical maximum, so the clamp that used to hide them has nothing left to hide. A value that was never measured still reads as not measured rather than as zero.", skill: "equity", sev: "medium",
    title: "A bug recorded as fixed is still reachable by another route",
    should: "The project's notes record a defect where an unreadable average was capped to a perfect score. The fix filters out 'nan'.",
    actual: "It filters 'nan' but not infinity. Two infinite values of opposite sign average to 'nan' after the filter has already run, and the cap then turns that into a perfect score.",
    input: "one population at +inf, one at −inf",
    got: "1.0 — perfect heterozygosity balance",
    want: "unknown",
    why: "This is the recorded defect arriving by a road the fix didn't cover. It isn't reachable from either pipeline today, so the risk is to anyone calling the function directly — but it means the fix is incomplete, not done.",
    fig: "nan"
  },
  {
    n: 32, fixed: true, fix: "A population whose genotypes could not be read is now named in the output and left out of the denominator. When nothing could be measured anywhere, the balance is reported as not determined instead of as zero.", skill: "equity", sev: "medium",
    title: "A population with no readable data is dropped, not flagged",
    should: "If one population in the cohort produced no usable measurements, the score should say so.",
    actual: "The filter removes it and averages the rest as though it had never been sampled — while a different counter still includes it, inflating another part of the score.",
    input: "one population unreadable, one at 0.6",
    got: "1.0 — the top of the scale",
    want: "a score with a note, or unknown",
    why: "Behind the 1.0 there is also a units mismatch: the pipeline passes in a measurement whose maximum is 1.0, into a formula that divides by 0.5 because it expects a different measurement. Any value at or above 0.5 therefore reports as perfect, including a single sample.",
    fig: "dropped"
  },

  // ───────────────────────── LOW ─────────────────────────
  {
    n: 3, skill: "pharmgx", sev: "low",
    title: "Lower-case letters lose every variant",
    should: "DNA letters mean the same thing in either case.",
    actual: "The code upper-cases the variant it is looking for, but not the genotype it is looking in, so nothing matches.",
    input: "CYP1A2 read as aa, then AA",
    got: "aa → *1/*1 Normal\nAA → *1F/*1F Ultrarapid",
    want: "the same answer",
    why: "Not reachable from the command line, which upper-cases first — but the function is re-exported as part of the public interface, and one branch inside the very same function does upper-case its input, which marks this as an oversight rather than a decision.",
    fixed: true,
    fix: "Both sides are upper-cased before counting. The property test that recorded this as a known defect now passes.",
    fig: "case"
  },
  {
    n: 8, skill: "marker", sev: "low",
    title: "A summary average depends on row order",
    should: "An average does not depend on what order you add the numbers in.",
    actual: "With decimal values it does, by a tiny amount, because the code keeps a running total in binary floating point.",
    input: "the same five values in different row orders",
    got: "0.92 in one order, 0.91 in another",
    want: "one number",
    why: "One hundredth on a summary statistic, and no region label changes. Whole counts add up exactly, so this only bites files that have already been normalised. Worth recording because the output is then not a function of the input, which is the property the rest of this work rests on.",
    fixed: true,
    fix: "Region totals are collected and summed once, so the published average does not depend on row order.",
    fig: "order"
  },
  {
    n: 15, skill: "prs", sev: "low",
    title: "The band is decided by a number the report doesn't show",
    should: "The percentile printed in the report should be the one the risk band was assigned from.",
    actual: "The report rounds to one decimal place; the band is assigned from the unrounded value.",
    input: "percentile 94.96, then 95.04",
    got: "both print 95.0 — one as Elevated, one as High",
    want: "the printed number and the band to agree",
    why: "Cosmetic beside the rest of this list, but 95 is precisely the number a reader checks the band against, and two reports showing the same figure disagree about what it means.",
    fixed: true,
    fix: "The percentile is rounded first and the band read off the rounded value, so the number and the label beside it always agree. The witness had to be built by inverting the distribution: random scores land that close to a cutoff too rarely for a property test to find one.",
    fig: "rounding"
  },
  {
    n: 18, skill: "nutrigx", sev: "low",
    title: "The last digit of the score is decided by floating-point error",
    should: "A score that is exactly 3.125 should round the same way every time.",
    actual: "Binary floating point cannot hold 3.125's neighbours exactly, so of the eight inputs that land on an exact tie, two break the opposite way from the other six. Reordering the panel file moves one score from 8.13 to 8.12.",
    input: "vitamin D, the same patient, panel rows reordered",
    got: "8.13 and 8.12",
    want: "one number",
    why: "No rating moves on the shipped panel, because no exact score comes within 0.005 of a band edge. But a new variant or weight could put one there — and the skill checksums its own report for reproducibility, so identical inputs can produce two different checksums.",
    fixed: true,
    fix: "The weighted sum is accumulated exactly, as a fraction, and the category is read off the exact value rather than the rounded one.",
    fig: "rounding"
  },
  {
    n: 20, skill: "nutrigx", sev: "low",
    title: "A broken weight produces a confident 'Low'",
    should: "A panel file with an unreadable weight should be rejected.",
    actual: "The guard that would catch it is a greater-than test, which is false for 'nan', and the fallback branch requires that nothing was tested. Control reaches the line that sets the score to zero.",
    input: "a patient with the risky version on both copies, weight written as NaN",
    got: "folate 0.0 — Low",
    want: "unknown",
    why: "Needs a custom panel file, so the shipped reports aren't affected. Infinity lands on 'Elevated' instead, and writes an invalid JSON token into the output. A plain zero or negative weight reaches the same branch.",
    fixed: true,
    fix: "The panel file is checked before anything is read from the patient's file: a weight that is not a finite positive number is refused with the entry named.",
    fig: "nan"
  },
  {
    n: 33, fixed: true, fix: "A cohort with no samples is refused with a named error and a non-zero exit, and a population with a count of zero is dropped rather than counted as present.", skill: "equity", sev: "low",
    title: "A cohort with no samples still earns a score",
    should: "Zero samples is not a cohort.",
    actual: "The representation index correctly declines to answer, but the geographic-spread part counts a label whatever its sample count.",
    input: "one population listed, zero samples in it",
    got: "27.9/100 Poor",
    want: "no score",
    why: "Not reachable from the pipelines, which build the counts in a way that can't produce a zero. A public-interface issue only.",
    fig: "dropped"
  },
  {
    n: 37, skill: "sampleqc", sev: "low",
    title: "A plate of empty samples crashes instead of reporting an error",
    should: "Every other bad input prints 'ERROR: …' and exits with code 2.",
    actual: "A percentage is computed against the plate's median read count with no guard, so a plate whose median is zero divides by zero, and that error isn't among the ones the program catches.",
    input: "a CSV where every sample has zero reads",
    got: "a ZeroDivisionError traceback",
    want: "ERROR: …, exit 2",
    why: "Recorded as a plain test rather than a known-defect marker, because whether the right answer is to reject the input or to report a deviation of zero is a call for whoever owns the skill.",
    fixed: true,
    fix: "A plate whose median read count is zero is a named error with exit 2, before anything divides by it.",
    fig: "crash"
  }
];
