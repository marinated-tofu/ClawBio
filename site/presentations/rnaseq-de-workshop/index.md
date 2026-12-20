---
title: 'Build one useful, verifiable skill | ClawBio'
description: 'Learn to inspect, run and verify ClawBio rnaseq-de, then scope one useful hackathon contribution.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/rnaseq-de-workshop.css'
</script>

<SlideDeck :total="15" class="cb-deck--rnaseq-de-workshop">

<DeckBox tag="a" class="brand-mark" aria-label="ClawBio documentation" href="/docs//">

![ClawBio logo](/docs/presentations/rnaseq-de-workshop/clawbio-logo-white.png)ClawBio
{.bare}

</DeckBox>

<DeckBox class="series">

RNA-seq / Hands-on workshop
{.bare}

</DeckBox>

<DeckSlide :n="0">

![ClawBio logo](/docs/presentations/rnaseq-de-workshop/clawbio-logo-white.png){.hero-logo}
{.bare}

Learn by running rnaseq-de
{.eyebrow}

# Build one useful, _verifiable skill._

Inspect rnaseq-de. Run it. Check it.\
Then scope your own contribution.

Manuel Corpas · ClawBio
{.meta}

<DeckBox tag="aside" class="notes">

Facilitator: this is a first-hour opening, followed by team formation. Protect time for the scoping exercise. The worked example is rnaseq-de; diff-visualizer is optional.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="1">

01 / The outcome
{.eyebrow}

## Make the result checkable

<DeckBox class="triptych">

<DeckBox>

&#8203;<DeckBox tag="span" class="number">01</DeckBox>
{.bare}

### Define the input.

Know what the skill accepts.

</DeckBox>

<DeckBox>

&#8203;<DeckBox tag="span" class="number">02</DeckBox>
{.bare}

### Inspect the output.

Know what it produced.

</DeckBox>

<DeckBox>

&#8203;<DeckBox tag="span" class="number">03</DeckBox>
{.bare}

### Show the check.

Know why you trust it.

</DeckBox>

</DeckBox>

An agent can execute a command. You still own the question, the design and the judgement.
{.meta}

</DeckSlide>

<DeckSlide :n="2">

02 / Inspect
{.eyebrow}

## Start with the actual folder

<DeckBox class="columns">

    skills/rnaseq-de/
      SKILL.md
      rnaseq_de.py
      examples/
        demo_counts.csv
        demo_metadata.csv

<DeckBox>

**Read the contract** in the instructions.

**Inspect the data** before running it.

**Find the implementation** that produces the result.

</DeckBox>

</DeckBox>

[Open the skill page](/skills/rnaseq-de)
{.small}

</DeckSlide>

<DeckSlide :n="3">

02 / Inspect
{.eyebrow}

## Two tables define this example

<DeckBox class="columns">

<DeckBox class="contract">

### 01 / Counts

10 genes × 6 samples
{.sample-labels}

Genes in rows. Samples in columns.\
Count-like values.

</DeckBox>

<DeckBox class="contract">

### 02 / Sample metadata

sample · condition · batch
{.sample-labels}

Matching sample identifiers.\
Control or treated, with recorded batch.

</DeckBox>

</DeckBox>

Counts + metadata → differential expression
{.flow}

Bundled toy data: 10 genes, 6 samples. No biological discovery is claimed.
{.small .warn}

</DeckSlide>

<DeckSlide :n="4">

02 / Inspect
{.eyebrow}

## Name the comparison before running

\~ batch + condition
{.formula}

<DeckBox class="comparison">

**treated**compared with**control**
{.bare}

</DeckBox>

Contrast: `condition,treated,control` · Backend: `pydeseq2`
{.small}

**Positive log2 fold change:** higher in treated.

Does the experimental design let you separate batch from condition?

<DeckBox tag="aside" class="notes">

The demo sets this formula and contrast explicitly. Raw FASTQ processing is upstream and outside this opening. Inspect the actual metadata, not just these labels.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="5">

03 / Run
{.eyebrow}

## Run the skill with a named backend

    MPLBACKEND=Agg python skills/rnaseq-de/rnaseq_de.py \
      --demo \
      --backend pydeseq2 \
      --output /tmp/clawbio-workshop-rnaseq

Run from the checkout root with a prepared environment.\
Use a fresh output folder for each run.

Rehearsed with PyDESeq2 0.5.4. [Setup, source pin and full commands](/tutorials/rnaseq-de-workshop)
{.small}

</DeckSlide>

<DeckSlide :n="6">

04 / Verify
{.eyebrow}

## Read the table before the plot

1. **Match samples**Counts and metadata agree.
2. **Confirm execution**result.json names pydeseq2.
3. **Check direction**GeneA positive, GeneB negative in this fixture.
4. **Check identifiers**All 10 expected genes appear.
   {.checks}

Directional sanity checks support this demonstration. They do not validate every dataset or model assumption.
{.small}

</DeckSlide>

<DeckSlide :n="7">

04 / Verify
{.eyebrow}

## A plot still needs an explanation

![Volcano plot from the ten-gene toy rehearsal, showing both positive and negative fold changes.](/docs/presentations/rnaseq-de-workshop/volcano.png){.plot}
{.bare}

Actual toy rehearsal output. Inspect the table and warnings before interpreting significance.
{.small .s1}

</DeckSlide>

<DeckSlide :n="8">

04 / Verify
{.eyebrow}

## A successful run has limits

<DeckBox class="evidence">

<DeckBox>

<DeckBox class="numeral">

9
{.bare}

</DeckBox>

manifest hashes verified\
in the separate checksum file
{.small}

</DeckBox>

<DeckBox>

**Statistical warnings**\
Low residual degrees of freedom and numerical issues in the tiny fixture.

**Incomplete provenance fields**\
`input_checksum` and `datasets` were empty in result.json.

</DeckBox>

</DeckBox>

Execution success is not statistical or biological validation.
{.warn}

<DeckBox tag="aside" class="notes">

These observations refer to the local rehearsal on 26 September 2026 at pinned commit 0ba950565ee6a0fe9da3bde2164f6c814bd57dc9. The reported backend was PyDESeq2 0.5.4, with LFC shrinkage applied.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="9">

05 / Challenge
{.eyebrow}

## Check when the skill should stop

Remove one sample row from a **copy** of the metadata.\
Run with the unchanged count table.

<DeckBox class="failure-message">

    Metadata missing samples

</DeckBox>

**Restore the correct metadata or stop.**\
Do not invent the missing label.

This specific rejection was tested. It is not evidence that every invalid input is handled.
{.small}

</DeckSlide>

<DeckSlide :n="10">

06 / Connect
{.eyebrow}

## Connect skills through a real contract

<DeckBox class="pipeline">

<DeckBox>

**rnaseq-de**<DeckBox tag="small">Analysis</DeckBox>
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" aria-hidden="true">→</DeckBox>
{.bare}

<DeckBox>

**de\_results.csv**{.file}<DeckBox tag="small">Shared data contract</DeckBox>
{.bare}

</DeckBox>

&#8203;<DeckBox tag="span" aria-hidden="true">→</DeckBox>
{.bare}

<DeckBox>

**diff-visualizer**<DeckBox tag="small">Visualisation</DeckBox>
{.bare}

</DeckBox>

</DeckBox>

Required columns: `gene`, `log2FoldChange`,\
and `padj` or `pvalue`.

**A new visualisation does not change the inference.**\
Check identifiers, units and meaning as well as file format.

Optional demonstration. [Skill page](/skills/diff-visualizer)
{.small}

<DeckBox tag="aside" class="notes">

Allow at most five minutes. The rehearsed directory hand-off completed, with a plotting layout warning. Skip this step if it would consume the scoping exercise.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="11">

07 / Contribute
{.eyebrow}

## Find a gap before building

Inspect existing skills and tests. Reuse what already works.

- A small adapter with an equivalence check.
- A regression fixture for a reproducible failure.
- A missing validation check, if it is truly missing.
- A documentation fix or a precise bug report.

These are candidate contribution types, not claims of known gaps in rnaseq-de.
{.small}

</DeckSlide>

<DeckSlide :n="12">

07 / Contribute
{.eyebrow}

## Write your smallest useful contribution

<DeckBox class="columns">

<DeckBox>

### Define it

- Who needs the result?
- Exact input and output.
- Existing tool to reuse.
- Work you will leave out.

</DeckBox>

<DeckBox>

### Make it testable

- One known-answer check.
- One invalid-input check.
- Builder and reviewer.
- First runnable checkpoint.

</DeckBox>

</DeckBox>

[Open the full worksheet](/tutorials/rnaseq-de-workshop#team-scoping-worksheet)
{.small}

<DeckBox tag="aside" class="notes">

Allow fifteen minutes for individual scoping and paired review. Team formation follows once the proposal is small, useful and checkable.
{.bare}

</DeckBox>

</DeckSlide>

<DeckSlide :n="13">

07 / Contribute
{.eyebrow}

## Ask a partner to explain your scope

Given \[input\], we produce \[output\].\
We know it worked when \[check\].\
We leave out \[excluded work\].
{.quote}

If your partner has to invent a missing detail, make the scope more concrete.
{.meta}

</DeckSlide>

<DeckSlide :n="14">

![ClawBio logo](/docs/presentations/rnaseq-de-workshop/clawbio-logo-white.png){.hero-logo}
{.bare}

Your demo
{.eyebrow}

# Show the input. The result. _The check._

Explain one limitation.\
A reproducible failure can be a useful contribution.

[Workshop guide + worksheet](/tutorials/rnaseq-de-workshop) · [Build a skill](/tutorials/build-a-skill)
{.meta}

</DeckSlide>

</SlideDeck>
