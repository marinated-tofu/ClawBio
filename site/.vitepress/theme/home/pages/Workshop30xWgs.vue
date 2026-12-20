<script setup lang="ts">
import GuideEnd from '../components/guide/GuideEnd.vue'
import GuideFooter from '../components/guide/GuideFooter.vue'
import GuideHead from '../components/guide/GuideHead.vue'
import GuideNav from '../components/guide/GuideNav.vue'
import GuideStats from '../components/guide/GuideStats.vue'
import GuidePractical from '../components/guide/GuidePractical.vue'
import GuideTakeaways from '../components/guide/GuideTakeaways.vue'
import type { GuideCard, GuideIntro, GuideLink, GuideMaterialsData, GuideSetup } from '../guide.ts'
import { url } from '../url.ts'
import '../styles/guide.css'

/** The genome's variant counts; `sv` names the structural variants. */
const genomeStats = (sv: string): [string, string][] => [
  ['3.7M', 'SNPs'],
  ['912K', 'Indels'],
  ['8,925', sv],
  ['1,387', 'CNVs'],
]
const QC_STATS: [string, string][] = [
  ['2.03', 'Ti/Tv'],
  ['1.63', 'Het/Hom'],
]
const COLAB = 'https://colab.research.google.com/github/ClawBio/ClawBio/blob/main/docs/workshop-30x-wgs.ipynb'
const NAV: [string, string][] = [
  ['about', 'About'],
  ['background', 'Background'],
  ['materials', 'Materials'],
  ['walkthrough', 'Walkthrough'],
  ['results', 'Results'],
  ['takeaways', 'Takeaways'],
]
const TOC: [string, string][] = [
  ['about', 'What is this dataset?'],
  ['background', 'Background: WGS Quality and Structural Variants'],
  ['materials', 'Workshop Materials and Links'],
  ['walkthrough', 'Step-by-Step Walkthrough'],
  ['results', 'Understanding Your Results'],
  ['takeaways', 'Take-Home Messages'],
]
const LEAD =
  'Go beyond SNP chips. Explore 3.7 million SNPs, 912,000 indels, and 8,925 structural variants from a real human genome. Everything runs in Google Colab. No installation, no API keys, no cost.'
const LINKS: GuideLink[] = [
  {
    name: 'Google Colab notebook',
    href: 'https://colab.research.google.com/github/ClawBio/ClawBio/blob/main/docs/workshop-30x-wgs.ipynb',
    text: 'Open in Colab',
    notes: 'Main practical. Runs in browser, free tier.',
  },
  {
    name: 'Zenodo dataset',
    href: 'https://doi.org/10.5281/zenodo.19297389',
    text: 'doi:10.5281/zenodo.19297389',
    notes: 'Full 30x WGS VCF (CC0 licence)',
  },
  {
    name: 'ClawBio GitHub',
    href: 'https://github.com/ClawBio/ClawBio',
    text: 'github.com/ClawBio/ClawBio',
    notes: 'Source code, skills, documentation',
  },
  {
    name: 'Variant interpretation workshop',
    href: '/workshop-variant-interpretation.html',
    text: 'Previous workshop',
    notes: 'SNP chip analysis with 23andMe data',
    onSite: true,
  },
  {
    name: 'Ensembl VEP',
    href: 'https://www.ensembl.org/info/docs/tools/vep/index.html',
    text: 'ensembl.org/vep',
    notes: 'Variant Effect Predictor (public REST API)',
  },
  {
    name: 'ClinVar',
    href: 'https://www.ncbi.nlm.nih.gov/clinvar/',
    text: 'ncbi.nlm.nih.gov/clinvar',
    notes: 'Variant-disease associations database',
  },
  {
    name: 'gnomAD',
    href: 'https://gnomad.broadinstitute.org/',
    text: 'gnomad.broadinstitute.org',
    notes: 'Population allele frequency data',
  },
]
const SKILLS: GuideCard[] = [
  {
    title: 'variant-annotation',
    text: 'Annotates VCF variants via Ensembl VEP REST API. Extracts ClinVar significance, gnomAD frequencies, and assigns Tier 1-4 priority. Outputs report, TSV, and JSON.',
  },
  {
    title: 'pharmgx-reporter',
    text: 'Pharmacogenomic report from genotype data. 12 genes, 31 SNPs, 51 drugs. CPIC-grounded, zero external dependencies, runs offline. Now compatible with WGS VCF input.',
  },
  {
    title: 'bio-orchestrator',
    text: 'Routes queries to the right skill automatically. Handles multi-step analyses that span variant annotation, pharmacogenomics, and structural variant exploration.',
  },
]
const OUTPUTS = [
  'ClawBio loaded successfully',
  'Skills available: 39',
  'WGS subsets found: chr20, pgx_loci, nutrigx_loci, sv_calls, cnv_calls',
]
const TAKEAWAYS: GuideCard[] = [
  {
    title: 'WGS is the gold standard for variant discovery',
    text: 'Whole-genome sequencing captures SNPs, indels, structural variants, and CNVs in a single assay. No pre-selection bias. No missing positions. If a variant exists in the genome, WGS can find it. SNP arrays, by contrast, only interrogate a fixed set of known positions.',
  },
  {
    title: 'Structural variants are clinically significant but underexplored',
    text: 'SVs account for an estimated 20% of rare disease diagnoses, yet they are routinely overlooked in standard analysis pipelines. Deletions can remove entire genes. Duplications can double gene dosage. Inversions can disrupt regulatory elements. This genome alone carries 8,925 SVs, most of which have never been individually characterised.',
  },
  {
    title: 'QC metrics are your first line of defence',
    text: 'Before interpreting a single variant, check Ti/Tv, Het/Hom, and total variant counts. These three numbers catch contamination, pipeline errors, and sample mix-ups faster than any downstream analysis. If the QC is wrong, everything built on top of it is unreliable.',
  },
  {
    title: 'The same genome tells different stories at different resolution',
    text: 'A 23andMe chip sees 600,000 SNPs and reports carrier status for a handful of conditions. A 30x WGS of the same person reveals 3.7 million SNPs, 912,000 indels, and thousands of structural variants. The biology did not change. The resolution did. Clinical interpretation depends entirely on what you measure.',
  },
  {
    title: 'Open data accelerates science',
    text: 'This genome was published under CC0 in 2013 (23andMe) and again in 2026 (30x WGS). Both datasets are freely available for anyone to download, analyse, and build upon. Open data enables reproducible science, independent validation, and educational use at no cost. This entire workshop exists because one person chose to share their genome.',
  },
  {
    title: 'Agent-driven analysis makes WGS accessible',
    text: 'WGS data is large and complex. Analysing it traditionally requires bioinformatics expertise, command-line tools, and significant compute. Agent-driven skills reduce this barrier. The AI routes to the right tool, the tool runs the grounded analysis, and the user reviews structured output. WGS interpretation is no longer limited to specialist bioinformaticians.',
  },
]
const INTRO: GuideIntro = {
  toc: TOC,
  badge: 'Whole-Genome Sequencing Workshop',
  lead: LEAD,
  meta: 'Dr Manuel Corpas · University of Westminster · 2026',
  colab: COLAB,
}
const MATERIALS: GuideMaterialsData = { links: LINKS, skills: SKILLS, minutes: 40 }
const SETUP: GuideSetup = { colab: COLAB, outputs: OUTPUTS }
</script>

<template>
  <div class="cb-guide">
    <GuideNav :links="NAV" />

    <main>
      <GuideHead :intro="INTRO"> Exploring a <em>Personal Genome</em> at 30x Depth </GuideHead>

      <section id="about">
        <div class="section-inner">
          <p class="section-label">The dataset</p>
          <h2 class="section-title">What is this dataset?</h2>
          <p class="section-sub">
            A complete human genome, sequenced at 30x depth, published under open access. What SNP arrays miss, WGS
            captures.
          </p>

          <GuideStats :stats="genomeStats('Structural Variants')" />

          <div class="slide-deck">
            <div class="slide" data-num="1">
              <h3>A real genome, fully open</h3>
              <p>
                Manuel Corpas published his 30x whole-genome sequence under CC0 (public domain) on Zenodo (DOI:
                <a href="https://doi.org/10.5281/zenodo.19297389" class="u-c-accent2">10.5281/zenodo.19297389</a>). The
                genome was sequenced by Dante Labs on an Illumina platform and aligned to the GRCh37 reference.
              </p>
              <p class="u-mt-0p6rem">
                The dataset contains SNPs, indels, and structural variants (DEL, DUP, INV, BND, INS), plus copy number
                variant calls. This is a complete picture of one human genome, not a sparse sampling of pre-selected
                positions.
              </p>
              <div class="callout u-mt-1rem">
                <strong>Research and educational use</strong>
                <p>
                  This dataset is provided for research and educational purposes only. It is not intended for clinical
                  decision-making.
                </p>
              </div>
            </div>

            <div class="slide" data-num="2">
              <h3>What WGS captures that SNP arrays miss</h3>
              <p>
                SNP chips test approximately 600,000 pre-selected positions. WGS sequences every base pair across the
                entire genome. The difference is not incremental; it is a different category of data.
              </p>
              <table class="data-table u-mt-0p8rem">
                <thead>
                  <tr>
                    <th>Metric</th>
                    <th>SNP Array</th>
                    <th>30x WGS</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>SNPs</strong></td>
                    <td>~600,000</td>
                    <td>~3,716,648</td>
                  </tr>
                  <tr>
                    <td><strong>Indels</strong></td>
                    <td>0</td>
                    <td>~912,009</td>
                  </tr>
                  <tr>
                    <td><strong>Structural variants</strong></td>
                    <td>0</td>
                    <td>8,925</td>
                  </tr>
                  <tr>
                    <td><strong>CNVs</strong></td>
                    <td>0</td>
                    <td>1,387</td>
                  </tr>
                  <tr>
                    <td><strong>Gene coverage</strong></td>
                    <td>Sparse (pre-selected)</td>
                    <td>Complete</td>
                  </tr>
                  <tr>
                    <td><strong>Ti/Tv ratio</strong></td>
                    <td>N/A</td>
                    <td>2.03</td>
                  </tr>
                  <tr>
                    <td><strong>Het/Hom ratio</strong></td>
                    <td>N/A</td>
                    <td>1.63</td>
                  </tr>
                </tbody>
              </table>
              <p class="u-mt-0p8rem">
                SNP arrays are useful for population-scale screening, but they are blind to insertions, deletions,
                inversions, duplications, and novel variants not on the chip. WGS sees all of these.
              </p>
            </div>

            <div class="slide" data-num="3">
              <h3>Pre-built subsets for instant analysis</h3>
              <p>
                The full genome VCF is large. For this workshop, we provide pre-extracted subsets committed to the
                repository. No bulk download needed for the tutorial.
              </p>
              <table class="data-table u-mt-0p8rem">
                <thead>
                  <tr>
                    <th>Subset</th>
                    <th>Contents</th>
                    <th>File</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>chr20</strong></td>
                    <td>SNPs + indels from chromosome 20 (tutorial focus)</td>
                    <td><code>corpas-30x/subsets/chr20_snps_indels.vcf.gz</code></td>
                  </tr>
                  <tr>
                    <td><strong>PGx loci</strong></td>
                    <td>5 pharmacogenomic variants</td>
                    <td><code>corpas-30x/subsets/pgx_loci.vcf.gz</code></td>
                  </tr>
                  <tr>
                    <td><strong>NutriGx loci</strong></td>
                    <td>11 nutrigenomic variants</td>
                    <td><code>corpas-30x/subsets/nutrigx_loci.vcf.gz</code></td>
                  </tr>
                  <tr>
                    <td><strong>SV calls</strong></td>
                    <td>8,925 structural variant calls</td>
                    <td><code>corpas-30x/subsets/sv_calls.vcf.gz</code></td>
                  </tr>
                  <tr>
                    <td><strong>CNV calls</strong></td>
                    <td>1,387 copy number variant calls</td>
                    <td><code>corpas-30x/subsets/cnv_calls.vcf.gz</code></td>
                  </tr>
                </tbody>
              </table>
            </div>
          </div>
        </div>
      </section>

      <section id="background" class="alt-bg">
        <div class="section-inner">
          <p class="section-label">Background</p>
          <h2 class="section-title">WGS quality, structural variants, and clinical context</h2>
          <p class="section-sub">The concepts you need before running the practical.</p>

          <div class="slide-deck">
            <div class="slide" data-num="4">
              <h3>QC metrics: how to tell if a genome is good</h3>
              <p>Three numbers tell you most of what you need to know about a WGS callset:</p>
              <ul>
                <li>
                  <span class="highlight">Ti/Tv ratio</span>: transitions vs transversions. Expected value for WGS is
                  ~2.0. A ratio well below 2.0 suggests contamination, alignment artefacts, or low-quality variant
                  calls.
                </li>
                <li>
                  <span class="highlight">Het/Hom ratio</span>: heterozygous vs homozygous variant calls. Expected range
                  for a single individual is 1.5 to 1.7. Values outside this range may indicate sample contamination
                  (too high) or consanguinity (too low).
                </li>
                <li>
                  <span class="highlight">Total variant count</span>: a European genome typically carries 3.5 to 4.5
                  million SNPs relative to GRCh37. Counts far outside this range warrant investigation.
                </li>
              </ul>
              <p class="u-mt-0p6rem">
                This genome: Ti/Tv = <span class="highlight">2.03</span>, Het/Hom = <span class="highlight">1.63</span>,
                total SNPs = <span class="highlight">3,716,648</span>. All within expected ranges.
              </p>
            </div>

            <div class="slide" data-num="5">
              <h3>Structural variants: the hidden layer</h3>
              <p>
                Structural variants (SVs) are genomic rearrangements of 50 bp or larger. They are harder to detect than
                SNPs and indels, require specialised callers, and are frequently missed by standard short-read
                pipelines. Yet SVs contribute disproportionately to rare disease.
              </p>
              <table class="data-table u-mt-0p8rem">
                <thead>
                  <tr>
                    <th>SV Type</th>
                    <th>Description</th>
                    <th>Count in this genome</th>
                  </tr>
                </thead>
                <tbody>
                  <tr>
                    <td><strong>DEL</strong></td>
                    <td>Deletion: segment of DNA removed</td>
                    <td>5,854</td>
                  </tr>
                  <tr>
                    <td><strong>BND</strong></td>
                    <td>Breakend / translocation: rearrangement across chromosomes</td>
                    <td>1,413</td>
                  </tr>
                  <tr>
                    <td><strong>DUP</strong></td>
                    <td>Duplication: segment of DNA copied</td>
                    <td>778</td>
                  </tr>
                  <tr>
                    <td><strong>INV</strong></td>
                    <td>Inversion: segment flipped in orientation</td>
                    <td>673</td>
                  </tr>
                  <tr>
                    <td><strong>INS</strong></td>
                    <td>Insertion: new segment of DNA added</td>
                    <td>207</td>
                  </tr>
                </tbody>
              </table>
              <p class="u-mt-0p8rem">
                SVs range in size from 50 bp to megabases. An estimated 20% of rare disease cases involve structural
                variants, but most clinical pipelines still focus primarily on SNPs and small indels.
              </p>
            </div>

            <div class="slide" data-num="6">
              <h3>From SNP chip to WGS: what changes clinically</h3>
              <p>
                Moving from a genotyping array to whole-genome sequencing does not just increase the variant count. It
                opens entire categories of analysis that are impossible with arrays:
              </p>
              <ul>
                <li>
                  <strong>Full CYP2D6 haplotyping</strong>: gene deletions and duplications that change metaboliser
                  status are invisible to SNP chips. WGS detects the structural rearrangements directly.
                </li>
                <li>
                  <strong>HLA typing</strong>: the HLA region is too polymorphic and structurally complex for
                  array-based genotyping. WGS reads through the full region.
                </li>
                <li>
                  <strong>Novel variant discovery</strong>: arrays only test known positions. WGS finds variants that
                  have never been catalogued before.
                </li>
                <li>
                  <strong>Coding indels</strong>: frameshift insertions and deletions in protein-coding genes are a
                  major source of loss-of-function. Arrays do not detect them.
                </li>
                <li>
                  <strong>SVs disrupting gene function</strong>: large deletions or inversions that break genes are only
                  visible with sequencing data.
                </li>
              </ul>
            </div>

            <div class="slide" data-num="7">
              <h3>The Corpasome: 13 years of open genomics</h3>
              <p>The Corpasome is one of the longest-running open personal genome projects:</p>
              <ul>
                <li>
                  <span class="highlight">2013</span>: Manuel Corpas published his 23andMe genotype data under CC0
                  (public domain). One of the first fully open personal genomes. Used in dozens of studies and teaching
                  exercises worldwide.
                </li>
                <li>
                  <span class="highlight">2026</span>: The same individual, now sequenced at 30x depth by Dante Labs.
                  Full WGS data released under CC0 on Zenodo.
                </li>
              </ul>
              <p class="u-mt-0p6rem">
                Two datasets, same genome, 13 years apart. The 23andMe file has ~600,000 SNPs. The WGS file has 3.7
                million SNPs, 912,000 indels, and 8,925 structural variants. Same person, radically different
                resolution.
              </p>
              <p class="u-mt-0p6rem">
                Citations:<br />
                Corpas, M. (2013). Crowdsourcing the Corpasome. <em>Source Code for Biology and Medicine</em>, 8, 13.
                <a href="https://doi.org/10.1186/1751-0473-8-13" class="u-c-accent2">doi:10.1186/1751-0473-8-13</a
                ><br />
                Corpas, M. (2026). 30x WGS of the Corpasome. Zenodo.
                <a href="https://doi.org/10.5281/zenodo.19297389" class="u-c-accent2">doi:10.5281/zenodo.19297389</a>
              </p>
            </div>
          </div>
        </div>
      </section>

      <GuidePractical :practical="{ materials: MATERIALS, setup: SETUP }">
        <div class="slide" data-num="Step 1">
          <h3>Load and explore the chr20 subset (5 minutes)</h3>
          <p>
            The notebook loads the chromosome 20 VCF subset. This is a manageable slice of the full genome, small enough
            to process quickly but large enough to demonstrate real WGS data. You will see:
          </p>
          <ul>
            <li>Total variant count on chr20 (SNPs + indels)</li>
            <li>Breakdown by variant type: SNPs vs insertions vs deletions</li>
            <li>Ti/Tv ratio for chr20 (should be close to 2.0)</li>
            <li>Het/Hom ratio for chr20 (should be close to 1.6)</li>
          </ul>
          <div class="code-block">
            <span class="comment"># Example output</span><br />
            <span class="cmd">chr20 variants loaded: 98,412</span><br />
            <span class="cmd">SNPs: 84,291 | Insertions: 6,832 | Deletions: 7,289</span><br />
            <span class="cmd">Ti/Tv: 2.05 | Het/Hom: 1.61</span>
          </div>
          <p class="u-mt-0p6rem">
            <strong>Discussion point:</strong> Why is the Ti/Tv ratio a useful QC metric? (Transitions are biochemically
            more likely than transversions. A ratio near 2.0 indicates clean, unbiased variant calls.)
          </p>
        </div>

        <div class="slide" data-num="Step 2">
          <h3>Explore structural variants (8 minutes)</h3>
          <p>
            Load the SV VCF and examine the types, sizes, and chromosomal distribution of structural variants across the
            genome.
          </p>
          <ul>
            <li>Count variants by type: DEL, DUP, INV, BND, INS</li>
            <li>Plot size distribution of deletions and duplications</li>
            <li>Identify the largest deletion and the largest duplication</li>
            <li>Check which genes overlap with large SVs</li>
          </ul>
          <div class="code-block">
            <span class="comment"># SV type counts</span><br />
            <span class="cmd">DEL: 5,854</span><br />
            <span class="cmd">BND: 1,413</span><br />
            <span class="cmd">DUP: 778</span><br />
            <span class="cmd">INV: 673</span><br />
            <span class="cmd">INS: 207</span><br />
            <span class="cmd">Total: 8,925</span>
          </div>
          <p class="u-mt-0p6rem">
            <strong>Discussion point:</strong> Why are deletions the most common SV type? (Deletions are easier to
            detect from short reads than insertions or complex rearrangements. This is partly biological and partly a
            detection bias.)
          </p>
        </div>

        <div class="slide" data-num="Step 3">
          <h3>Extract pharmacogenomic variants from WGS (5 minutes)</h3>
          <p>
            Load the PGx loci subset extracted from the WGS data. Compare what the whole-genome sequence found at
            pharmacogenomic loci with what the original 23andMe chip reported.
          </p>
          <ul>
            <li>Load the 5 PGx variants from the WGS subset</li>
            <li>
              Cross-reference with the 23andMe findings from the
              <a :href="url('/workshop-variant-interpretation.html')" class="u-c-accent2">previous workshop</a>
            </li>
            <li>Identify any variants that WGS captured but the SNP chip missed</li>
            <li>Note differences in genotype calling between platforms</li>
          </ul>
          <div class="callout">
            <strong>Why this matters</strong>
            <p>
              SNP arrays can only report on positions that are physically printed on the chip. If a pharmacogenomic
              variant is not on the chip design, it will never appear in results, regardless of whether the patient
              carries it. WGS has no such blind spots.
            </p>
          </div>
        </div>

        <div class="slide" data-num="Step 4">
          <h3>Annotate chr20 variants (5 minutes)</h3>
          <p>
            Run the <code>variant-annotation</code> skill on a selection of chr20 variants. The Ensembl VEP REST API has
            a limit of 200 variants per batch, so the notebook selects a clinically relevant subset.
          </p>
          <ul>
            <li>Select variants in coding regions on chr20</li>
            <li>Submit to VEP for functional annotation</li>
            <li>Retrieve ClinVar significance and gnomAD frequencies</li>
            <li>Review the prioritised output: Tier 1 through Tier 4</li>
          </ul>
          <div class="code-block">
            <span class="comment"># Run annotation on chr20 coding variants</span><br />
            <span class="cmd">python clawbio.py run variant-annotation --input chr20_coding.vcf --output report/</span
            ><br />
            <span class="out"
              >Annotated 87 variants. 1 Tier 1 (pathogenic). 4 Tier 2 (drug response). Report saved.</span
            >
          </div>
        </div>

        <div class="slide" data-num="Step 5">
          <h3>Exercises (15 minutes, independent work)</h3>
          <p>Three exercises for students:</p>
          <table class="data-table u-mt-0p8rem">
            <thead>
              <tr>
                <th>Exercise</th>
                <th>Task</th>
                <th>Status</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>5a</strong></td>
                <td>
                  Compare WGS PGx findings with the 23andMe PGx results from the previous workshop. Which variants are
                  shared? Which are unique to WGS?
                </td>
                <td>Required</td>
              </tr>
              <tr>
                <td><strong>5b</strong></td>
                <td>
                  Pick the largest structural variant (by size) from the SV callset. What genes does it overlap? What is
                  the likely functional impact? Search ClinVar and gnomAD for supporting evidence.
                </td>
                <td>Required</td>
              </tr>
              <tr>
                <td><strong>5c</strong></td>
                <td>
                  From the chr20 annotation results, identify any variants not present in ClinVar. These are novel or
                  unclassified. Would you report them? What additional evidence would you need?
                </td>
                <td>Optional</td>
              </tr>
            </tbody>
          </table>
        </div>
      </GuidePractical>

      <section id="results">
        <div class="section-inner">
          <p class="section-label">Results guide</p>
          <h2 class="section-title">Understanding your results</h2>
          <p class="section-sub">
            How to interpret QC metrics, structural variant types, and the key findings from this genome.
          </p>

          <h3 class="u-mb-1rem">QC interpretation guide</h3>
          <table class="data-table">
            <thead>
              <tr>
                <th>Metric</th>
                <th>Expected range</th>
                <th>This genome</th>
                <th>What abnormal values mean</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>Ti/Tv ratio</strong></td>
                <td>~2.0 for WGS</td>
                <td><span class="highlight">2.03</span></td>
                <td>Below 1.5: possible contamination or alignment errors. Above 2.5: possible reference bias.</td>
              </tr>
              <tr>
                <td><strong>Het/Hom ratio</strong></td>
                <td>1.5 to 1.7</td>
                <td><span class="highlight">1.63</span></td>
                <td>Above 2.0: possible sample contamination. Below 1.2: possible consanguinity or inbreeding.</td>
              </tr>
              <tr>
                <td><strong>Total SNPs</strong></td>
                <td>3.5M to 4.5M (European)</td>
                <td><span class="highlight">3,716,648</span></td>
                <td>Counts far outside range: possible ancestry mismatch, contamination, or pipeline error.</td>
              </tr>
              <tr>
                <td><strong>Total indels</strong></td>
                <td>700K to 1.2M</td>
                <td><span class="highlight">912,009</span></td>
                <td>Very low counts may indicate caller sensitivity issues.</td>
              </tr>
            </tbody>
          </table>

          <h3 class="u-mt-2p5rem-mb-1rem">Structural variant type guide</h3>
          <table class="data-table">
            <thead>
              <tr>
                <th>Type</th>
                <th>What it means</th>
                <th>Biological significance</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="badge badge-path">DEL</span></td>
                <td>A segment of DNA is missing compared to the reference</td>
                <td>
                  Can remove entire exons or genes. Common cause of loss-of-function. Relevant to carrier screening and
                  rare disease.
                </td>
              </tr>
              <tr>
                <td><span class="badge badge-drug">DUP</span></td>
                <td>A segment of DNA is duplicated (extra copy)</td>
                <td>
                  Gene duplications can increase gene dosage. In CYP2D6, extra copies create ultra-rapid metabolisers
                  who burn through drugs too fast.
                </td>
              </tr>
              <tr>
                <td><span class="badge badge-risk">INV</span></td>
                <td>A segment is flipped in orientation (reversed)</td>
                <td>
                  Can disrupt genes at breakpoints or alter regulatory elements. Some inversions are polymorphic and
                  benign.
                </td>
              </tr>
              <tr>
                <td><span class="badge badge-risk">BND</span></td>
                <td>A breakend: one side of a rearrangement, often a translocation</td>
                <td>
                  Suggests complex rearrangement across chromosomes. Can create fusion genes (relevant in cancer).
                </td>
              </tr>
              <tr>
                <td><span class="badge badge-benign">INS</span></td>
                <td>New DNA inserted relative to the reference</td>
                <td>
                  Can be mobile element insertions (Alu, LINE) or novel sequence. Hardest SV type to detect from short
                  reads.
                </td>
              </tr>
            </tbody>
          </table>

          <h3 class="u-mt-2p5rem-mb-1rem">Key statistics from this genome</h3>
          <GuideStats :stats="[...genomeStats('SVs'), ...QC_STATS]" />

          <div class="callout u-mt-1p5rem">
            <strong>What WGS found that the SNP chip missed</strong>
            <p>
              The 23andMe chip reported ~600,000 SNPs from this individual. The 30x WGS found over 3.7 million SNPs (6x
              more), plus 912,000 indels and 8,925 structural variants that were completely invisible to the array. The
              indels alone include frameshift variants in coding genes, and the structural variants include deletions
              spanning multiple exons. None of this information exists in a SNP chip report.
            </p>
          </div>

          <div class="callout warn u-mt-1rem">
            <strong>Important limitations</strong>
            <p>
              Short-read WGS (like this Illumina dataset) still has blind spots. Highly repetitive regions, segmental
              duplications, and some complex SVs are better resolved by long-read sequencing (PacBio, Oxford Nanopore).
              The SV callset here is conservative; the true number of structural variants is likely higher.
            </p>
          </div>
        </div>
      </section>

      <GuideTakeaways :items="TAKEAWAYS" />

      <GuideEnd :colab="COLAB" />
    </main>

    <GuideFooter />
  </div>
</template>
