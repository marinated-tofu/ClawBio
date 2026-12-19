<script setup lang="ts">
import { url } from '../url.ts'
import { useSlideDeck } from '../slide-deck.ts'
import '../styles/deck.css'

const deck = useSlideDeck(18)
</script>

<template>
  <div class="cb-deck cb-deck--gwas">
    <svg class="progress" aria-hidden="true"><rect :width="`${deck.progress.value}%`" height="100%" /></svg>
    <div class="counter">{{ deck.counter.value }}</div>

    <div class="deck">
      <div class="slide title-slide center" :class="{ active: deck.current.value === 0 }">
        <div class="slide-inner">
          <div class="title-badge"><img :src="url('/img/clawbio-logo.jpeg')" alt="ClawBio logo" />ClawBio Workshop</div>
          <h1>Agentic <em>GWAS</em></h1>
          <p class="big">From summary statistics to causal variants</p>
          <p>Dr Manuel Corpas &middot; University of Westminster &middot; 2026</p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 1 }">
        <div class="slide-inner">
          <h2>Where we are</h2>
          <p>
            In the previous session you annotated a single genome and found clinically relevant variants using VEP,
            ClinVar, gnomAD, and CPIC.
          </p>
          <p>
            <strong>Now we scale up.</strong> GWAS looks across thousands of genomes to find variants associated with
            disease at the population level.
          </p>
          <div class="callout">
            <p>
              <strong>This session:</strong> ~10 min slides, then ~20 min hands-on in Google Colab. By the end you will
              have queried nine GWAS databases, computed a polygenic risk score, and fine-mapped a locus to identify
              causal variants.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 2 }">
        <div class="slide-inner">
          <h2>Learning objectives</h2>
          <ol>
            <li>Explain what a <strong>GWAS</strong> is and what summary statistics contain</li>
            <li>Query <strong>nine federated databases</strong> for variant associations in seconds</li>
            <li>Calculate <strong>polygenic risk scores</strong> from published PGS Catalog scores</li>
            <li>Apply <strong>SuSiE fine-mapping</strong> to identify credible sets of causal variants</li>
            <li>Recognise <strong>cross-ancestry gaps</strong> in GWAS representation</li>
            <li>Run all three analyses in <strong>Google Colab</strong> with zero infrastructure</li>
          </ol>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 3 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 1</p>
          <h1>What is a <em>GWAS</em>?</h1>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 4 }">
        <div class="slide-inner">
          <h2>GWAS in one slide</h2>
          <p class="big bright">
            Test every variant in the genome for association with a trait across thousands of people.
          </p>
          <div class="stats u-mt-1p5rem">
            <div class="stat"><span class="num">6,000+</span><span class="label">published GWAS</span></div>
            <div class="stat"><span class="num">500M+</span><span class="label">participants (cumulative)</span></div>
            <div class="stat"><span class="num">90,000+</span><span class="label">trait associations</span></div>
            <div class="stat"><span class="num u-c-danger">86%</span><span class="label">European ancestry</span></div>
          </div>
          <p>The last number is the problem. Most GWAS findings may not transfer to non-European populations.</p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 5 }">
        <div class="slide-inner">
          <h2>What are summary statistics?</h2>
          <p>
            Published GWAS release <strong>summary statistics</strong>: per-variant results without individual
            genotypes.
          </p>
          <table>
            <thead>
              <tr>
                <th>Field</th>
                <th>Meaning</th>
                <th>Example</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><code>rsid</code></td>
                <td>Variant identifier</td>
                <td>rs7903146</td>
              </tr>
              <tr>
                <td><code>beta</code></td>
                <td>Effect size (log-odds or per-allele)</td>
                <td>0.31</td>
              </tr>
              <tr>
                <td><code>se</code></td>
                <td>Standard error of beta</td>
                <td>0.02</td>
              </tr>
              <tr>
                <td><code>p</code></td>
                <td>P-value for association</td>
                <td>5.2 x 10<sup>-38</sup></td>
              </tr>
              <tr>
                <td><code>MAF</code></td>
                <td>Minor allele frequency</td>
                <td>0.28</td>
              </tr>
            </tbody>
          </table>
          <div class="callout">
            <p>
              <strong>Key insight:</strong> Summary statistics are public, free, and enough to run PRS, meta-analysis,
              and fine-mapping. No HPC. No data access agreements. No individual-level data.
            </p>
          </div>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 6 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 2</p>
          <h1>Three skills, <em>one pipeline</em></h1>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 7 }">
        <div class="slide-inner">
          <h2>The GWAS pipeline</h2>
          <div class="pipeline">
            <div class="pipeline-step active-step">GWAS Lookup</div>
            <div class="pipeline-arrow">&rarr;</div>
            <div class="pipeline-step active-step">PRS Calculator</div>
            <div class="pipeline-arrow">&rarr;</div>
            <div class="pipeline-step active-step">Fine-Mapping</div>
          </div>
          <div class="card-grid three u-mt-1p5rem">
            <div class="card">
              <h3>GWAS Lookup</h3>
              <p>
                Query 9 databases in parallel for a single variant: GWAS Catalog, Open Targets, UKB, FinnGen, Biobank
                Japan, GTEx, eQTL Catalogue.
              </p>
            </div>
            <div class="card">
              <h3>PRS Calculator</h3>
              <p>
                Compute polygenic risk scores from 23andMe or AncestryDNA data using 3,000+ published scores from the
                PGS Catalog.
              </p>
            </div>
            <div class="card">
              <h3>Fine-Mapping</h3>
              <p>
                Apply SuSiE to identify credible sets of likely causal variants from summary statistics. No
                individual-level data needed.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 8 }">
        <div class="slide-inner">
          <h2>Skill 1: GWAS Lookup</h2>
          <p>Give it an rsID. It queries <strong>nine databases in parallel</strong> and returns a unified report.</p>
          <table>
            <thead>
              <tr>
                <th>Database</th>
                <th>What it returns</th>
                <th>Ancestry</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>GWAS Catalog</strong></td>
                <td>Published trait associations</td>
                <td>Mixed</td>
              </tr>
              <tr>
                <td><strong>Open Targets</strong></td>
                <td>Credible sets, L2G scores</td>
                <td>Mixed</td>
              </tr>
              <tr>
                <td><strong>UKB-TOPMed PheWeb</strong></td>
                <td>PheWAS across 4,500 phenotypes</td>
                <td>Multi-ancestry</td>
              </tr>
              <tr>
                <td><strong>FinnGen r12</strong></td>
                <td>Finnish disease endpoints</td>
                <td>Finnish</td>
              </tr>
              <tr>
                <td><strong>Biobank Japan</strong></td>
                <td>East Asian PheWAS</td>
                <td>Japanese</td>
              </tr>
              <tr>
                <td><strong>GTEx v8</strong></td>
                <td>eQTL tissue expression</td>
                <td>Mostly European</td>
              </tr>
              <tr>
                <td><strong>EBI eQTL Catalogue</strong></td>
                <td>Multi-tissue eQTL associations</td>
                <td>Mixed</td>
              </tr>
            </tbody>
          </table>
          <p>One command: <code>python gwas_lookup.py --rsid rs7903146</code></p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 9 }">
        <div class="slide-inner">
          <h2>Cross-ancestry: why it matters</h2>
          <div class="compare">
            <div class="compare-col old">
              <h3 class="red">The problem</h3>
              <ul>
                <li>86% of GWAS participants are of European ancestry</li>
                <li>Effect sizes and allele frequencies differ between populations</li>
                <li>PRS trained on Europeans perform poorly in African and South Asian populations</li>
                <li>Risk of widening health disparities</li>
              </ul>
            </div>
            <div class="compare-col new">
              <h3 class="green">What ClawBio does</h3>
              <ul>
                <li>Queries UKB, FinnGen, <strong>and Biobank Japan</strong> in one call</li>
                <li>Flags allele frequency differences across populations</li>
                <li>MVP (Million Veteran Program) is the most diverse GWAS cohort: 33% non-European</li>
                <li>Uganda Genome Resource: 6,407 samples, African ancestry GWAS</li>
              </ul>
            </div>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 10 }">
        <div class="slide-inner">
          <h2>Skill 2: Polygenic Risk Scores</h2>
          <p>A PRS sums the effects of many variants into a single risk estimate.</p>
          <div class="callout">
            <p>
              <strong>Formula:</strong> PRS = &sum; (dosage<sub>i</sub> &times; effect_weight<sub>i</sub>) across all
              matched variants
            </p>
          </div>
          <p class="u-mt-1rem">ClawBio ships with <strong>6 curated scores</strong> for instant demos:</p>
          <table>
            <thead>
              <tr>
                <th>Trait</th>
                <th>ClawBio Panel ID</th>
                <th>Variants</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>Type 2 diabetes</td>
                <td>CLAWBIO-T2D-8</td>
                <td>8</td>
              </tr>
              <tr>
                <td>Coronary artery disease</td>
                <td>CLAWBIO-CAD-46</td>
                <td>46</td>
              </tr>
              <tr>
                <td>Breast cancer</td>
                <td>CLAWBIO-BC-77</td>
                <td>77</td>
              </tr>
              <tr>
                <td>Prostate cancer</td>
                <td>CLAWBIO-PC-147</td>
                <td>147</td>
              </tr>
              <tr>
                <td>Atrial fibrillation</td>
                <td>CLAWBIO-AF-12</td>
                <td>12</td>
              </tr>
              <tr>
                <td>BMI</td>
                <td>CLAWBIO-BMI-97</td>
                <td>97</td>
              </tr>
            </tbody>
          </table>
          <p>
            Risk categories: <span class="green">Low (&lt;20th)</span> &middot; Average (20-80th) &middot;
            <span class="yellow">Elevated (80-95th)</span> &middot; <span class="red">High (&gt;95th)</span>
          </p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 11 }">
        <div class="slide-inner">
          <h2>Skill 3: SuSiE Fine-Mapping</h2>
          <p>GWAS finds associated regions. Fine-mapping finds the <strong>causal variants</strong> within them.</p>
          <div class="compare">
            <div class="compare-col old">
              <h3 class="red">Without fine-mapping</h3>
              <ul>
                <li>A GWAS hit spans 10-200 correlated SNPs in LD</li>
                <li>Which one is causal? All look equally significant</li>
                <li>Manual triage: slow, subjective, error-prone</li>
              </ul>
            </div>
            <div class="compare-col new">
              <h3 class="green">With SuSiE</h3>
              <ul>
                <li><strong>Credible sets</strong>: minimal set of SNPs capturing 95% of causal probability</li>
                <li><strong>PIPs</strong>: posterior inclusion probability per variant</li>
                <li>Handles <strong>multiple causal signals</strong> per locus</li>
                <li>Works from summary statistics alone</li>
              </ul>
            </div>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 12 }">
        <div class="slide-inner">
          <h2>Democratising GWAS</h2>
          <p class="big bright">The infrastructure barrier is gone.</p>
          <div class="card-grid">
            <div class="card">
              <h3>No HPC</h3>
              <p>Summary statistics are small. Everything runs in Google Colab on a free tier.</p>
            </div>
            <div class="card">
              <h3>No data access agreements</h3>
              <p>Summary statistics are publicly released. No application, no waiting, no ethics board.</p>
            </div>
            <div class="card">
              <h3>No bioinformatics team</h3>
              <p>ClawBio wraps the full pipeline. One command per analysis.</p>
            </div>
            <div class="card">
              <h3>No cost</h3>
              <p>Google Colab is free. ClawBio is MIT-licensed. PGS Catalog is open. All databases are public APIs.</p>
            </div>
          </div>
          <div class="callout">
            <p>
              <strong>Implication for the Global South:</strong> A researcher in Lima, Kampala, or Dhaka can run the
              same GWAS analyses as one at the Broad Institute. Today.
            </p>
          </div>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 13 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 3</p>
          <h1>Hands-on <em>Practical</em></h1>
          <p class="big">Open Google Colab now</p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 14 }">
        <div class="slide-inner">
          <h2>What you will do</h2>
          <table>
            <thead>
              <tr>
                <th>Step</th>
                <th>Task</th>
                <th>Time</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>1</strong></td>
                <td>Setup: install ClawBio in Colab (same as variant interpretation)</td>
                <td>2 min</td>
              </tr>
              <tr>
                <td><strong>2</strong></td>
                <td>GWAS Lookup: query rs7903146 (type 2 diabetes) across 9 databases</td>
                <td>5 min</td>
              </tr>
              <tr>
                <td><strong>3</strong></td>
                <td>Compare allele frequencies across UKB, FinnGen, and Biobank Japan</td>
                <td>3 min</td>
              </tr>
              <tr>
                <td><strong>4</strong></td>
                <td>PRS: compute polygenic risk scores for 6 traits using the Corpasome</td>
                <td>5 min</td>
              </tr>
              <tr>
                <td><strong>5</strong></td>
                <td>Fine-mapping: run SuSiE on a demo locus with 2 causal signals</td>
                <td>5 min</td>
              </tr>
            </tbody>
          </table>
          <div class="callout">
            <p>
              <strong>Requirements:</strong> Same as before. A Google account and a web browser. Nothing to install.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 15 }">
        <div class="slide-inner">
          <h2>Variants we will explore</h2>
          <table>
            <thead>
              <tr>
                <th>rsID</th>
                <th>Gene / Locus</th>
                <th>Trait</th>
                <th>Why it matters</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>rs7903146</td>
                <td>TCF7L2</td>
                <td>Type 2 diabetes</td>
                <td>Strongest common T2D signal. OR 1.4 per allele.</td>
              </tr>
              <tr>
                <td>rs429358</td>
                <td>APOE</td>
                <td>Alzheimer's</td>
                <td>Already found in variant interpretation. Now see the GWAS context.</td>
              </tr>
              <tr>
                <td>rs3798220</td>
                <td>LPA</td>
                <td>Heart disease</td>
                <td>Lipoprotein(a). Risk factor for coronary events.</td>
              </tr>
              <tr>
                <td>rs1801282</td>
                <td>PPARG</td>
                <td>Type 2 diabetes</td>
                <td>Drug target for thiazolidinediones.</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 16 }">
        <div class="slide-inner">
          <h2>Take-home messages</h2>
          <ol>
            <li>
              <strong>GWAS summary statistics are free and public.</strong> You do not need individual-level data to do
              meaningful research.
            </li>
            <li><strong>Three ClawBio skills cover the full GWAS workflow:</strong> lookup, PRS, and fine-mapping.</li>
            <li>
              <strong>Cross-ancestry analysis is not optional.</strong> Most GWAS are European-biased. Query multiple
              biobanks to check transferability.
            </li>
            <li>
              <strong>Fine-mapping narrows GWAS hits to causal variants.</strong> SuSiE credible sets are the state of
              the art.
            </li>
            <li>
              <strong>Infrastructure is no longer a barrier.</strong> Google Colab + ClawBio = publication-quality GWAS
              analysis for free.
            </li>
          </ol>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 17 }">
        <div class="slide-inner">
          <h2>Resources</h2>
          <table>
            <thead>
              <tr>
                <th>Resource</th>
                <th>Link</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>ClawBio GitHub</td>
                <td><a href="https://github.com/ClawBio/ClawBio" class="u-c-accent2">github.com/ClawBio/ClawBio</a></td>
              </tr>
              <tr>
                <td>Variant Interpretation Workshop</td>
                <td>
                  <a href="https://docs.clawbio.ai/tutorials/variant-interpretation-workshop/" class="u-c-accent2"
                    >Previous workshop</a
                  >
                </td>
              </tr>
              <tr>
                <td>GWAS Catalog</td>
                <td><a href="https://www.ebi.ac.uk/gwas/" class="u-c-accent2">ebi.ac.uk/gwas</a></td>
              </tr>
              <tr>
                <td>PGS Catalog</td>
                <td><a href="https://www.pgscatalog.org" class="u-c-accent2">pgscatalog.org</a></td>
              </tr>
              <tr>
                <td>Open Targets</td>
                <td><a href="https://genetics.opentargets.org" class="u-c-accent2">genetics.opentargets.org</a></td>
              </tr>
              <tr>
                <td>Corpasome (Zenodo)</td>
                <td>
                  <a href="https://doi.org/10.5281/zenodo.19297389" class="u-c-accent2">doi:10.5281/zenodo.19297389</a>
                </td>
              </tr>
              <tr>
                <td>Ensembl VEP</td>
                <td><a href="https://ensembl.org/vep" class="u-c-accent2">ensembl.org/vep</a></td>
              </tr>
              <tr>
                <td>gnomAD</td>
                <td><a href="https://gnomad.broadinstitute.org" class="u-c-accent2">gnomad.broadinstitute.org</a></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>
    </div>

    <div class="controls">
      <button type="button" :disabled="deck.current.value === 0" @click="deck.go(-1)">&larr; Prev</button>
      <button type="button" :disabled="deck.current.value === deck.total - 1" @click="deck.go(1)">Next &rarr;</button>
    </div>
  </div>
</template>
