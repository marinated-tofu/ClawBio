<script setup lang="ts">
import { url } from '../url.ts'
import { useSlideDeck } from '../slide-deck.ts'
import '../styles/deck.css'

const deck = useSlideDeck(20)
</script>

<template>
  <div class="cb-deck">
    <svg class="progress" aria-hidden="true"><rect :width="`${deck.progress.value}%`" height="100%" /></svg>
    <div class="counter">{{ deck.counter.value }}</div>

    <div class="deck">
      <div class="slide title-slide center" :class="{ active: deck.current.value === 0 }">
        <div class="slide-inner">
          <div class="title-badge"><img :src="url('/img/clawbio-logo.jpeg')" alt="ClawBio logo" />ClawBio Workshop</div>
          <h1>Variant <em>Interpretation</em></h1>
          <p class="big">From a raw genome file to clinical findings</p>
          <p>Dr Manuel Corpas &middot; University of Westminster &middot; 2026</p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 1 }">
        <div class="slide-inner">
          <h2>Where we are</h2>
          <p>
            You have heard about ClawBio, how skills work, and the databases behind variant annotation. Now you will
            <strong>run the full pipeline yourself</strong> on a real genome.
          </p>
          <p>
            The genome belongs to <strong>Dr Manuel Corpas</strong>, published under CC0 public domain in 2013.
            Everything you find is real.
          </p>
          <div class="callout">
            <p>
              <strong>This session:</strong> ~10 min slides, then ~20 min hands-on in Google Colab. By the end you will
              have annotated 21 clinical variants, identified five actionable findings, and generated a pharmacogenomics
              report.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 2 }">
        <div class="slide-inner">
          <h2>Learning objectives</h2>
          <ol>
            <li>Load and explore a <strong>consumer genotyping file</strong> (~600,000 SNPs)</li>
            <li>Select <strong>clinically relevant variants</strong> from a genome-wide dataset</li>
            <li>Annotate variants using <strong>Ensembl VEP, ClinVar, and gnomAD</strong> in one command</li>
            <li>Generate a <strong>pharmacogenomics report</strong> using CPIC guidelines</li>
            <li>Classify variants into <strong>priority tiers</strong> and explain clinical significance</li>
            <li>Run all analyses in <strong>Google Colab</strong> with zero infrastructure</li>
          </ol>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 3 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 1</p>
          <h1>The <em>data</em></h1>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 4 }">
        <div class="slide-inner">
          <h2>What a genotyping file looks like</h2>
          <p>Consumer tests (23andMe, AncestryDNA) produce a text file with four columns:</p>
          <table>
            <thead>
              <tr>
                <th>rsID</th>
                <th>Chromosome</th>
                <th>Position</th>
                <th>Genotype</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td>rs6025</td>
                <td>1</td>
                <td>169519049</td>
                <td>CT</td>
              </tr>
              <tr>
                <td>rs1800562</td>
                <td>6</td>
                <td>26093141</td>
                <td>GA</td>
              </tr>
              <tr>
                <td>rs113993960</td>
                <td>7</td>
                <td>117559590</td>
                <td>DI</td>
              </tr>
              <tr>
                <td>rs9923231</td>
                <td>16</td>
                <td>31107689</td>
                <td>TT</td>
              </tr>
            </tbody>
          </table>
          <div class="stats u-mt-1rem">
            <div class="stat"><span class="num">~600K</span><span class="label">SNPs per file</span></div>
            <div class="stat"><span class="num">21</span><span class="label">we will annotate</span></div>
            <div class="stat"><span class="num">5</span><span class="label">actionable findings</span></div>
            <div class="stat"><span class="num">0</span><span class="label">API keys needed</span></div>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 5 }">
        <div class="slide-inner">
          <h2>The 21 variants we will annotate</h2>
          <p>From 600,000 positions, ClawBio selects variants in genes with established clinical evidence:</p>
          <div class="card-grid three u-mt-1rem">
            <div class="card">
              <h3>Drug metabolism</h3>
              <p>CYP2C19, CYP2D6, CYP2C9, VKORC1, TPMT, DPYD, MTHFR</p>
            </div>
            <div class="card">
              <h3>Disease risk</h3>
              <p>Factor V (clotting), CFTR (cystic fibrosis), HFE (iron), APOE (Alzheimer's)</p>
            </div>
            <div class="card">
              <h3>Cancer predisposition</h3>
              <p>BRCA1, TP53</p>
            </div>
          </div>
          <p class="u-mt-1rem">
            Each variant is converted to VCF format and sent to the <strong>Ensembl VEP REST API</strong> (free, public,
            no key required).
          </p>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 6 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 2</p>
          <h1>What the pipeline <em>returns</em></h1>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 7 }">
        <div class="slide-inner">
          <h2>Priority tiers</h2>
          <p>ClawBio assigns every annotated variant to a tier based on clinical evidence and frequency:</p>
          <table>
            <thead>
              <tr>
                <th>Tier</th>
                <th>Definition</th>
                <th>Example</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><span class="badge badge-t1">Tier 1</span></td>
                <td>Pathogenic/likely pathogenic, rare (&lt;0.1%), highest clinical relevance</td>
                <td>CFTR deltaF508 (CF carrier)</td>
              </tr>
              <tr>
                <td><span class="badge badge-t2">Tier 2</span></td>
                <td>Drug response or established risk factor, actionable under CPIC</td>
                <td>VKORC1 warfarin sensitivity</td>
              </tr>
              <tr>
                <td><span class="badge badge-t3">Tier 3</span></td>
                <td>VUS: insufficient evidence for classification</td>
                <td>Rare missense without ClinVar entry</td>
              </tr>
              <tr>
                <td><span class="badge u-bg-tint-c-muted">Tier 4</span></td>
                <td>Benign/likely benign, common (&gt;1%)</td>
                <td>MTHFR A1298C</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 8 }">
        <div class="slide-inner">
          <h2>Reading the output table</h2>
          <p>The annotation report includes one row per variant with these columns:</p>
          <table>
            <thead>
              <tr>
                <th>Column</th>
                <th>What it tells you</th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><code>gene</code></td>
                <td>Gene harbouring the variant</td>
              </tr>
              <tr>
                <td><code>consequence</code></td>
                <td>Protein impact: missense, synonymous, frameshift</td>
              </tr>
              <tr>
                <td><code>impact</code></td>
                <td>HIGH (protein disruption), MODERATE, LOW, MODIFIER</td>
              </tr>
              <tr>
                <td><code>clinvar_significance</code></td>
                <td>Pathogenic, Likely pathogenic, VUS, Benign, Drug response</td>
              </tr>
              <tr>
                <td><code>gnomad_af</code></td>
                <td>Global allele frequency. Below 0.001 (0.1%) = rare</td>
              </tr>
              <tr>
                <td><code>priority_tier</code></td>
                <td>ClawBio tier 1-4 (see previous slide)</td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 9 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 3</p>
          <h1>Six key <em>findings</em></h1>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 10 }">
        <div class="slide-inner">
          <h2>Factor V Leiden <span class="badge badge-t1">Tier 1</span></h2>
          <p><strong>rs6025</strong> in gene <strong>F5</strong>. Heterozygous carrier.</p>
          <div class="card-grid u-mt-1rem">
            <div class="card">
              <h3>What it does</h3>
              <p>Makes blood clotting factor V resistant to inactivation. Blood clots more easily than it should.</p>
            </div>
            <div class="card">
              <h3>Risk</h3>
              <p>3-8x increased risk of deep vein thrombosis (DVT). ~5% of Europeans carry this variant.</p>
            </div>
          </div>
          <div class="callout danger u-mt-1rem">
            <p>
              <strong>Clinical actions:</strong> Contraceptive counselling (oestrogen increases clot risk further).
              Perioperative planning. Long-haul flight precautions. Family testing.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 11 }">
        <div class="slide-inner">
          <h2>Warfarin sensitivity <span class="badge badge-t2">Tier 2</span></h2>
          <p>Two genes, one dangerous interaction:</p>
          <div class="compare">
            <div class="compare-col old u-bg-tint-bordercolor-tint">
              <h3 class="blue">VKORC1 (rs9923231)</h3>
              <p>
                <strong>TT homozygous.</strong> Warfarin's target. TT genotype = high sensitivity. The drug works too
                well.
              </p>
            </div>
            <div class="compare-col new u-bg-tint-bordercolor-tint">
              <h3 class="blue">CYP2C9*2 (rs1799853)</h3>
              <p>
                <strong>Heterozygous carrier.</strong> Slows warfarin metabolism. The drug stays in the body longer.
              </p>
            </div>
          </div>
          <div class="callout danger u-mt-1rem">
            <p>
              <strong>Combined effect:</strong> CPIC recommends starting at 50-75% lower dose. Without genetic testing,
              a standard dose could cause a haemorrhage. This is the textbook example of pharmacogenomics saving lives.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 12 }">
        <div class="slide-inner">
          <h2>Carrier findings <span class="badge badge-t1">Tier 1</span></h2>
          <div class="card-grid u-mt-1rem">
            <div class="card">
              <h3>CFTR deltaF508 (rs113993960)</h3>
              <p>
                <strong>Heterozygous carrier.</strong> Cystic fibrosis requires two copies. ~1 in 25 Europeans carry one
                mutation.
              </p>
              <p class="u-mt-0p5rem">
                <strong>Action:</strong> Partner testing recommended. If both parents carry a mutation, 25% chance of
                affected child.
              </p>
            </div>
            <div class="card">
              <h3>HFE C282Y (rs1800562)</h3>
              <p>
                <strong>Heterozygous carrier.</strong> Elevated iron absorption. Homozygotes develop hereditary
                haemochromatosis.
              </p>
              <p class="u-mt-0p5rem">
                <strong>Action:</strong> Serum ferritin monitoring. Carriers virtually never develop disease.
                Homozygotes: blood donation regimen.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 13 }">
        <div class="slide-inner">
          <h2>Risk factors and common variants</h2>
          <div class="card-grid u-mt-1rem">
            <div class="card">
              <h3>APOE e3/e4 (rs429358)</h3>
              <p>
                <strong>~3-fold increased</strong> late-onset Alzheimer's risk vs e3/e3. Two copies (e4/e4) = ~12-fold.
              </p>
              <p class="u-mt-0p5rem">
                Probabilistic risk factor, not a diagnosis. Many carriers remain unaffected. Requires genetic
                counselling due to psychological impact.
              </p>
            </div>
            <div class="card">
              <h3>MTHFR C677T (rs1801133) <span class="badge badge-t2">Tier 2</span></h3>
              <p>Heterozygous. ~65% enzyme activity. <strong>30-40% of Europeans carry this.</strong></p>
              <p class="u-mt-0p5rem">
                One of the most over-interpreted variants in consumer genomics. Heterozygotes typically need no
                intervention. Homozygotes may benefit from methylfolate in pregnancy.
              </p>
            </div>
          </div>
        </div>
      </div>

      <div class="slide section-slide center" :class="{ active: deck.current.value === 14 }">
        <div class="slide-inner">
          <p class="big u-c-accent2">Part 4</p>
          <h1>Hands-on <em>Practical</em></h1>
          <p class="big">Open Google Colab now</p>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 15 }">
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
                <td><strong>0</strong></td>
                <td>Setup: install ClawBio in Colab (two cells, ~15 seconds)</td>
                <td>2 min</td>
              </tr>
              <tr>
                <td><strong>1</strong></td>
                <td>Explore the Corpasome: load 600K SNPs, inspect chromosome distribution</td>
                <td>5 min</td>
              </tr>
              <tr>
                <td><strong>2</strong></td>
                <td>Select 21 clinically relevant variants and convert to VCF</td>
                <td>3 min</td>
              </tr>
              <tr>
                <td><strong>3</strong></td>
                <td>Annotate with VEP, ClinVar, gnomAD: one command, full results table</td>
                <td>5 min</td>
              </tr>
              <tr>
                <td><strong>4</strong></td>
                <td>Pharmacogenomics: CPIC drug-gene mapping and dosing recommendations</td>
                <td>5 min</td>
              </tr>
              <tr>
                <td><strong>5</strong></td>
                <td>Exercises: demo data, personal upload (optional), variant research</td>
                <td>10 min</td>
              </tr>
            </tbody>
          </table>
          <div class="callout">
            <p>
              <strong>Requirements:</strong> A Google account and a web browser. Nothing to install. No API keys. No
              payment.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 16 }">
        <div class="slide-inner">
          <h2>Exercises</h2>
          <table>
            <thead>
              <tr>
                <th>Exercise</th>
                <th>Task</th>
                <th></th>
              </tr>
            </thead>
            <tbody>
              <tr>
                <td><strong>5a</strong></td>
                <td>
                  Rerun the pipeline on 20 synthetic variants using the <code>--demo</code> flag. Compare your output to
                  the expected results.
                </td>
                <td><span class="green">Required</span></td>
              </tr>
              <tr>
                <td><strong>5b</strong></td>
                <td>
                  Upload your own 23andMe or AncestryDNA file (if you have one) and run the pipeline on your data.
                </td>
                <td><span class="yellow">Optional</span></td>
              </tr>
              <tr>
                <td><strong>5c</strong></td>
                <td>
                  Pick one gene from the output. Research: what is its ACMG classification? How common is it? Would you
                  report it?
                </td>
                <td><span class="green">Required</span></td>
              </tr>
            </tbody>
          </table>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 17 }">
        <div class="slide-inner">
          <h2>What SNP arrays miss</h2>
          <p>Consumer genotyping arrays test ~600,000 positions out of 3 billion in the genome.</p>
          <div class="compare">
            <div class="compare-col old">
              <h3 class="red">Not detected</h3>
              <ul>
                <li>Structural variants (deletions, duplications, inversions)</li>
                <li>Most rare variants (private to individual or family)</li>
                <li>Copy number changes</li>
                <li>Short insertions/deletions in most regions</li>
              </ul>
            </div>
            <div class="compare-col new">
              <h3 class="green">Detected</h3>
              <ul>
                <li>Common SNPs at pre-selected positions</li>
                <li>Well-studied pharmacogenomic variants</li>
                <li>Established disease-risk variants</li>
                <li>Ancestry-informative markers</li>
              </ul>
            </div>
          </div>
          <div class="callout warn">
            <p>
              <strong>A "clear" result does not mean the genome is free of pathogenic variants.</strong> It means the
              array did not test the position where a pathogenic variant might exist.
            </p>
          </div>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 18 }">
        <div class="slide-inner">
          <h2>Take-home messages</h2>
          <ol>
            <li>
              <strong>21 variants, five actionable findings.</strong> A real genome with real clinical implications,
              analysed in minutes.
            </li>
            <li>
              <strong>Pharmacogenomics prevents harm today.</strong> The warfarin double-hit in this genome would change
              a prescription right now.
            </li>
            <li>
              <strong>Carrier status matters for family planning.</strong> CFTR and HFE findings are not about the
              individual alone.
            </li>
            <li>
              <strong>"We don't know yet" is honest.</strong> Over half of all variants are VUS. Resist the pressure to
              over-interpret.
            </li>
            <li>
              <strong>SNP arrays have blind spots.</strong> A negative result is not a clean bill of health. 30x WGS
              sees far more.
            </li>
          </ol>
        </div>
      </div>

      <div class="slide" :class="{ active: deck.current.value === 19 }">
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
                <td>Tutorial page</td>
                <td>
                  <a href="https://docs.clawbio.ai/tutorials/variant-interpretation-workshop/" class="u-c-accent2"
                    >docs.clawbio.ai/tutorials/variant-interpretation-workshop</a
                  >
                </td>
              </tr>
              <tr>
                <td>Ensembl VEP</td>
                <td><a href="https://ensembl.org/vep" class="u-c-accent2">ensembl.org/vep</a></td>
              </tr>
              <tr>
                <td>ClinVar</td>
                <td>
                  <a href="https://www.ncbi.nlm.nih.gov/clinvar/" class="u-c-accent2">ncbi.nlm.nih.gov/clinvar</a>
                </td>
              </tr>
              <tr>
                <td>gnomAD</td>
                <td><a href="https://gnomad.broadinstitute.org" class="u-c-accent2">gnomad.broadinstitute.org</a></td>
              </tr>
              <tr>
                <td>CPIC guidelines</td>
                <td><a href="https://cpicpgx.org" class="u-c-accent2">cpicpgx.org</a></td>
              </tr>
              <tr>
                <td>Corpasome (Zenodo)</td>
                <td>
                  <a href="https://doi.org/10.5281/zenodo.19297389" class="u-c-accent2">doi:10.5281/zenodo.19297389</a>
                </td>
              </tr>
              <tr>
                <td>GWAS session (next)</td>
                <td>
                  <a href="https://docs.clawbio.ai/tutorials/gwas-workshop/" class="u-c-accent2"
                    >docs.clawbio.ai/tutorials/gwas-workshop</a
                  >
                </td>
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
