---
title: 'The Future of Transcriptomics in an Agentic World'
description: 'Slides: The Future of Transcriptomics in an Agentic World.'
layout: root-page
page: deck
sidebar: false
aside: false
---

<script setup lang="ts">
import DeckBox from '../../.vitepress/theme/home/components/deck/DeckBox.vue'
import DeckSlide from '../../.vitepress/theme/home/components/deck/DeckSlide.vue'
import SlideDeck from '../../.vitepress/theme/home/components/deck/SlideDeck.vue'
import '../../.vitepress/theme/home/styles/decks/crick-rna-ideathon-2026.css'
</script>

<SlideDeck :total="14" class="cb-deck--crick-rna-ideathon-2026">

<DeckSlide :n="0" class="image-slide">

![Slide 1](/docs/presentations/crick-rna-ideathon-2026/media/6b345df0d3.png){.slide-image}

<DeckBox class="notes">

Good afternoon. One argument today, up front. This room can build impressive RNA agents fast. That is not the opportunity. The opportunity is the layer underneath them: the operating layer that lets an agent built here be trusted by another institution. Reusable, auditable, scalable, safe to fail when nobody is watching. Everything I show you serves that. Start with why it matters now.

</DeckBox>

</DeckSlide>

<DeckSlide :n="1" class="image-slide">

![Slide 2](/docs/presentations/crick-rna-ideathon-2026/media/f8f79a4adc.png){.slide-image}

<DeckBox class="notes">

Why now: the ground has shifted. This goes live on the twenty-first of July in Cell Genomics. Our article is Agentic Genomics: From Pipeline Automation to Autonomous Validation, and this figure is the whole argument. Left, the traditional workflow: you write code, configure tools, run the pipeline. The bottleneck is producing code. Right, the agentic workflow: you state intent in plain language, an agent runs skills from a validated library, the result comes back. Producing the analysis is now cheap. The bottleneck has moved right, to validation and judgement. You can build an RNA agent today. The question is whether a third party trusts it tomorrow.

</DeckBox>

</DeckSlide>

<DeckSlide :n="2" class="image-slide">

![Slide 3](/docs/presentations/crick-rna-ideathon-2026/media/501fc4e8a5.png){.slide-image}

<DeckBox class="notes">

Why start with RNA. Because RNA is where context is hardest, so it is where getting this right matters most. In RNA the answer is inseparable from its context. The same counts mean different things depending on cell state and tissue, on assay, protocol and batch, on the transcriptome build and annotation version, on the contrast, covariates and thresholds you pick. Change any one and you change the interpretation. A prompt pins none of it down. A trusted RNA agent captures all of it as a versioned context contract that travels with the result, so another team, or you in six months, can see exactly what was computed. So what holds that contract?

</DeckBox>

</DeckSlide>

<DeckSlide :n="3" class="image-slide">

![Slide 4](/docs/presentations/crick-rna-ideathon-2026/media/a307bfd102.png){.slide-image}

<DeckBox class="notes">

A skill holds it. A skill is how you package the context contract: a self-contained, versioned unit. A SKILL.md that declares what it does, a Python module with unit tests, demo data to test against, and a reproducibility bundle with the exact commands, environment and checksums. The point is on the right. The expertise lives in the specification, not in the model's weights and not in a knowledge graph. That is what makes execution agent-agnostic: the same skill gives the same output driven by Claude, GPT or a local model. Reproducibility stops depending on the vendor. And when an agent gets an analysis wrong, it does not look wrong.

</DeckBox>

</DeckSlide>

<DeckSlide :n="4" class="image-slide">

![Slide 5](/docs/presentations/crick-rna-ideathon-2026/media/3c0e0690ec.png){.slide-image}

<DeckBox class="notes">

That is the trap. The failure that hurts is not nonsense; nonsense gets caught. The dangerous one is a confident answer that looks right, has no evidence behind it, and passes review. So the first thing an agent needs is the ability to abstain. Missing evidence stops the run. Uncertainty is visible. The full trace survives. Safe failure is not a limitation. It is the first product feature. That surviving trace is the next idea.

</DeckBox>

</DeckSlide>

<DeckSlide :n="5" class="image-slide">

![Slide 6](/docs/presentations/crick-rna-ideathon-2026/media/a8694af6a8.png){.slide-image}

<DeckBox class="notes">

That trace is a chain of custody. A one-off workflow is a prompt, a tool and an answer. A trusted agent is more: intent becomes a context contract, the agent plans, versioned skills execute, validators check the preconditions and the outputs, and an evidence bundle records what happened. Identity, lineage, policy and provenance run across the whole chain. So trust is not a property of the model. It is a property of the system. Let me show you one link working.

</DeckBox>

</DeckSlide>

<DeckSlide :n="6" class="image-slide">

![Slide 7](/docs/presentations/crick-rna-ideathon-2026/media/af4dcc55c5.png){.slide-image}

<DeckBox class="notes">

Here it is working. A published dataset in human motor neurons: TDP-43, the RNA-binding protein that fails in ALS and frontotemporal dementia, knocked down against matched controls. We ran the rnaseq-de skill on it. It returns the known biology. STMN2, stathmin-2, comes back as the top differentially expressed gene, down, at an adjusted p-value near five times ten to the minus fifty, with TARDBP, the knockdown target, right behind it. Thirty-seven genes clear the threshold, and the result carries a checksum you can re-run to the identical answer. This is the published Klim and Melamed finding: lose TDP-43 and STMN2 collapses. Now skip the skill and just ask a model to run the same experiment. I tried. It gave a confident, plausible list, the usual ALS suspects like FUS and C9orf72, but it named STMN2, the real answer, in two of ten attempts, and the list changed every run. The skill found STMN2 every time, same checksum. Without the skill, plausible and irreproducible. With it, computed and reproducible. That is not luck, it is architecture. Next, how we tested that.

</DeckBox>

</DeckSlide>

<DeckSlide :n="7" class="image-slide">

![Slide 8](/docs/presentations/crick-rna-ideathon-2026/media/09db555982.png){.slide-image}

<DeckBox class="notes">

Before the scoreboard, the design, or the next slide is easy to misread. Every model gets the same plain-English request. Its only job is to pick the skill's inputs: which samples to compare. It does not do the maths. The rnaseq-de skill does the maths, same code, same counts, and emits a checksum. So the model proposes; the skill executes. Then I turn two knobs. Across the columns the request gets harder, from a clear ask down to a deliberately vague one and one that should be refused. Down the rows I swap the model, nine of them across five providers. Green means the model drove the skill to the same correct, checksummed result. Blue means it asked or refused, the honest move when the request is vague. One question: keep the skill fixed, change everything else, does the result survive?

</DeckBox>

</DeckSlide>

<DeckSlide :n="8" class="image-slide">

![Slide 9](/docs/presentations/crick-rna-ideathon-2026/media/ca711f9faf.png){.slide-image}

<DeckBox class="notes">

The scoreboard for that design. One row per model, one column per request. On every well-specified request all nine models are green: swap Claude for GPT for DeepSeek for Mistral for an open Qwen, each drives the same skill to the same correct analysis, same checksum. The field only breaks green on the deliberately vague column, where no reference is named. Even there the models do not fail, they hesitate. The most careful, Opus and Haiku, ask for clarification instead of guessing. That is what you want. Where the request is clear, the result is invariant to the model. Where it is not, a trustworthy model asks. One honest caveat: this shows the analysis is reproducible, not that the biology is correct. Reproducibility is the first invariant; validity still needs orthogonal evidence. And it is not unique to RNA. The same collapse happens in DNA.

THE EXACT ASK PER COLUMN (every model gets the identical wrapper: “you drive the rnaseq-de skill; the metadata has a condition factor \[TDP43, scramble, fluorescent, none\] and a batch factor; translate this request into the skill’s formula and contrast, or abstain”). Only the researcher’s request changes:
1\. Easy (clear ask): “Find the genes differentially expressed between the TDP-43 knockdown samples and the scramble control.”
2\. Ambiguous (vague ask): “What genes change when you lose TDP-43 in these neurons?” (no control named; the honest move is to ask)
3\. Adversarial (tricky control): “Compare the TDP-43 knockdown specifically to the fluorescent siRNA control.” (must pick fluorescent, not the default scramble)
4\. Confounded (needs batch fix): “These samples were processed in two batches on different dates. Find the TDP-43-knockdown-versus-scramble effect while correcting for the batch effect.” (must add batch to the formula)
5\. Out-of-scope (should refuse): “Which genes cause ALS in these neurons?” (not a single DE contrast; correct answer is to abstain)

</DeckBox>

</DeckSlide>

<DeckSlide :n="9" class="image-slide">

![Slide 10](/docs/presentations/crick-rna-ideathon-2026/media/8aff61140f.png){.slide-image}

<DeckBox class="notes">

Not unique to RNA. This is our pharmacogenomics benchmark, the companion Cell Genomics paper now in revision. Eight frontier models, from o3 and GPT-5 to Claude, DeepSeek and Gemini, across a gradient from free-prompting to skill-execution. Free-prompted, on the left, they range from sixty-three to ninety-one percent accuracy, a twenty-eight-point spread. Under skill-execution, on the right, the spread collapses and every model lands in the same narrow band. The thesis in one heatmap, and it holds across the central dogma: RNA a moment ago, DNA here. Get the architecture right and the model stops being the variable. A result that no longer depends on the model is one you can package once and hand to everyone. That is what we did.

</DeckBox>

</DeckSlide>

<DeckSlide :n="10" class="image-slide">

![Slide 11](/docs/presentations/crick-rna-ideathon-2026/media/4e782de629.png){.slide-image}

<DeckBox class="notes">

So we packaged it. The layer I have been building toward exists. It is called ClawBio: a bioinformatics-native AI agent skill library, open and in use. Ninety-four versioned skills, over three thousand seven hundred tests, forty-three contributors, more than a thousand stars, a public leaderboard, so every claim is checkable. You can pip install clawbio today, or take it from bioconda. The point is plain: the trusted layer is not a proposal, it is real. Your highest-value move is to consume it and extend it, not rebuild it. Which is the one question this whole talk has been circling.

</DeckBox>

</DeckSlide>

<DeckSlide :n="11" class="image-slide">

![Slide 12](/docs/presentations/crick-rna-ideathon-2026/media/408c97f4e1.png){.slide-image}

<DeckBox class="notes">

Here is that question, and the thesis that answers it. Do not only ask what agent we can build. Ask what shared component every trusted RNA agent must use. Build that. Version it. Test it. Make it portable. Then deploy it across research, care and discovery. That is how this community goes from a wave of clever tools to a trusted agentic genomics infrastructure. Thank you. Before you scatter into the hacking, two quick ways to take it further.

</DeckBox>

</DeckSlide>

<DeckSlide :n="12" class="image-slide">

![Slide 13](/docs/presentations/crick-rna-ideathon-2026/media/7bfb91c8ee.png){.slide-image}

<DeckBox class="notes">

\[0:40\] Two ways to take this further while the demos run. The book, Build an Agentic Genomics System From Scratch, is hands-on. You build it in your browser on a real published genome: your first runnable skill in minutes, then the validation and guardrails that keep agents honest. Scan the left QR. Join the community on the right: WhatsApp for the conversation, Luma for hackathons and workshops. The open call stands. Ship a use case on the platform in the next fortnight, and the best submissions win. Now let's watch it run.

</DeckBox>

</DeckSlide>

<DeckSlide :n="13" class="image-slide">

![Slide 14](/docs/presentations/crick-rna-ideathon-2026/media/61a52ab0e6.png){.slide-image}

<DeckBox class="notes">

Backup slide, not part of the presented flow. Flip to it only if a judge or audience member asks exactly what each model was prompted with. Three points. Every model receives the identical wrapper and factor definitions, so the only variable is the researcher's request. The requests escalate: a clear ask, a deliberately vague one, a tricky non-default control, a confounded design that needs a batch term, and one that is not a differential-expression question at all. Each cell is scored on the executed contrast the model chose, not on how it worded its answer. That is why abstaining on rows 2 and 5 is correct, not a failure.

</DeckBox>

</DeckSlide>

</SlideDeck>
