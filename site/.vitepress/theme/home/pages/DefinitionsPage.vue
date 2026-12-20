<script setup lang="ts">
import { url } from '../url.ts'
import '../styles/definitions.css'
</script>

<template>
  <div class="cb-definitions">
    <nav>
      <a class="nav-logo" :href="url('/')"><span>🦖</span> ClawBio</a>
      <ul class="nav-links">
        <li><a :href="url('/')">Home</a></li>
        <li><a :href="url('/definitions/')" class="u-c-accent-fw-600">Definitions</a></li>
        <li><a :href="url('/benchmarks.html')">Benchmarks</a></li>
        <li><a href="https://github.com/ClawBio/ClawBio">GitHub</a></li>
      </ul>
    </nav>

    <main id="content" class="wrap">
      <div class="eyebrow">Reference definition</div>
      <h1>Agentic genomics</h1>
      <p class="lede">
        Four necessary conditions, one empirical test that operationalises them, and three validation tiers. This page
        is the citable reference for the definition published in <em>Cell Genomics</em>.
      </p>
      <div class="ver">Page v1.0 &middot; 27 July 2026</div>

      <p>
        The definition below is quoted from Corpas, Guio and Fatumo,
        <em>Agentic genomics: From pipeline automation to autonomous validation</em>, <em>Cell Genomics</em> 6, 101305
        (2026), <a href="https://doi.org/10.1016/j.xgen.2026.101305">doi:10.1016/j.xgen.2026.101305</a>. The article is
        open access under CC BY-NC-ND. Short quotations are reproduced here with attribution; for the full text, the
        tables and the figures, read the article.
      </p>

      <h2 id="definition">The definition</h2>
      <blockquote>
        <p>
          Agentic genomics is the use of autonomous AI agents, powered by large language models (LLMs) and operating
          within domain-constrained skill libraries, to discover, plan, execute, and iteratively refine multi-step
          genomic analyses, where the agent exercises runtime decision-making over tool selection, parameterization,
          error handling, and output evaluation.
        </p>
      </blockquote>

      <h2 id="conditions">The four necessary conditions</h2>
      <p>
        The article states that these four conditions are <em>jointly</em> necessary. A system meeting only a subset
        falls into one of the adjacent categories listed below rather than qualifying as agentic genomics.
      </p>

      <div id="c1-autonomy" class="cond">
        <span class="cond-n">Condition 1</span>
        <h3>Autonomy</h3>
        <blockquote>
          <p>The agent must make decisions during execution, not merely follow a static workflow specification.</p>
        </blockquote>
      </div>

      <div id="c2-domain-constraint" class="cond">
        <span class="cond-n">Condition 2</span>
        <h3>Domain constraint</h3>
        <blockquote>
          <p>
            The agent must operate within a structured library of validated operations (skills), not generate code
            <em>ad hoc</em> from a general-purpose model.
          </p>
        </blockquote>
      </div>

      <div id="c3-iterative-refinement" class="cond">
        <span class="cond-n">Condition 3</span>
        <h3>Iterative refinement</h3>
        <blockquote>
          <p>
            The agent must be capable of evaluating intermediate results and modifying its approach accordingly,
            including error diagnosis and self-repair.
          </p>
        </blockquote>
      </div>

      <div id="c4-natural-language" class="cond">
        <span class="cond-n">Condition 4</span>
        <h3>Natural-language mediation</h3>
        <blockquote>
          <p>
            The interface between the researcher and the analysis must be natural language, enabling researchers without
            programming expertise to direct complex analyses.
          </p>
        </blockquote>
      </div>

      <div id="skill-terminology" class="note">
        <strong>On the word "skill".</strong> The article is explicit that this is not a claim to own a term. It notes
        that different ecosystems use convergent but non-identical vocabulary, "tools" in the Anthropic and OpenAI
        function-calling literatures, "actions" in some autonomous-agent frameworks, and "skills" in ClawBio and several
        adjacent projects, and states that "skill" is used throughout "for definiteness, not to assert a universal
        standard; the structural argument applies equally to any unit that encapsulates a validated, semantically
        discoverable, agent-invokable operation." Condition 2 is a requirement for validated, discoverable, invokable
        units. It is not a requirement to use any particular library, including this one.
      </div>

      <h2 id="perturbation-test">The perturbation test</h2>
      <p>The conditions are meant to be checkable rather than argued about. The article gives one empirical test:</p>
      <blockquote>
        <p>
          A system fails to qualify if, when presented with identical input under perturbed intermediate outputs (e.g.,
          a tool returning an unexpected error or an anomalous result), it does not alter its execution strategy.
        </p>
      </blockquote>
      <p>
        Two points about applying it honestly. The perturbation must be to an <em>intermediate</em> output during a
        running analysis, not to the input, because perturbing the input tests a different property. And the published
        criterion is binary: a system that halts safely without changing strategy fails it, exactly as a system that
        continues silently does. Those are different failures in practice, and separating them requires an extension to
        the published criterion rather than a reinterpretation of it. Any such extension should be declared as a change.
      </p>

      <h2 id="exclusions">What agentic genomics is not</h2>
      <p>
        The article rules out four adjacent categories explicitly. Each is useful; none satisfies all four conditions.
      </p>
      <table>
        <thead>
          <tr>
            <th>Category</th>
            <th>Why it does not qualify</th>
          </tr>
        </thead>
        <tbody>
          <tr>
            <td>Workflow automation<br /><span class="u-c-text-muted">Nextflow, Snakemake, Galaxy</span></td>
            <td>
              The workflow is specified in advance by a human developer. The manager executes a fixed graph; it does not
              decide at runtime which tools to use, nor adapt when intermediate results are unexpected. Agentic genomics
              builds <em>on</em> this infrastructure and is not a replacement for it.
            </td>
          </tr>
          <tr>
            <td>AutoML and automated pipeline selection</td>
            <td>
              Search over a predefined space of architectures or hyperparameters, within constraints set by a human
              engineer. It optimises within a search space rather than formulating the analysis strategy.
            </td>
          </tr>
          <tr>
            <td>LLM-assisted scripting<br /><span class="u-c-text-muted">"vibe coding"</span></td>
            <td>
              The model produces code, the human executes and evaluates it. No autonomous execution, no runtime
              adaptation, no domain constraint.
            </td>
          </tr>
          <tr>
            <td>General-purpose AI copilots</td>
            <td>
              Information retrieval systems that answer questions or summarise literature. They do not execute
              multi-step analyses against real data.
            </td>
          </tr>
        </tbody>
      </table>
      <p>
        The distinguishing feature, in the article's words, is that the agent acts: it executes tools, reads their
        output, decides what to do next, and delivers results. The researcher's role shifts from constructing the
        analysis to evaluating it.
      </p>

      <h2 id="validation-tiers">The three validation tiers</h2>
      <p>
        The article proposes a tiered validation framework rather than a single pass or fail. The tiers are summarised
        here; the full criteria are in Table 2 of the article.
      </p>
      <table>
        <thead>
          <tr>
            <th>Tier</th>
            <th>In short</th>
          </tr>
        </thead>
        <tbody>
          <tr id="tier-research-grade">
            <td><strong>Research-grade</strong></td>
            <td>
              Reproducible and documented, with the analysis and its provenance recoverable. Suitable for exploratory
              research.
            </td>
          </tr>
          <tr id="tier-benchmarked">
            <td><strong>Benchmarked</strong></td>
            <td>
              Performance characterised against reference datasets by a party independent of the system's authors.
            </td>
          </tr>
          <tr id="tier-clinical-grade">
            <td><strong>Clinical-grade</strong></td>
            <td>
              Validated to the standards required for clinical use, which are set by regulators and accredited
              laboratories.
            </td>
          </tr>
        </tbody>
      </table>

      <div class="note">
        <strong>This is not regulatory conformity assessment.</strong> Assessing a system against this definition says
        whether it fits a published academic definition. It confers no approval, no accreditation and no certification,
        and it does not indicate fitness for clinical use. Fitness for clinical use is determined by regulators and
        accredited laboratories. The article carries the same disclaimer.
      </div>

      <h2 id="conformance">Testing a system against this definition</h2>
      <p>
        A draft protocol that operationalises the perturbation test, including fault classes, a reporting rubric, and
        the governance rules under which any assessment is published, is being developed in the open at
        <a href="https://github.com/ClawBio/ClawBench">ClawBio/ClawBench</a>. It is a draft for comment and is not a
        standard. Comments are welcome as issues on that repository.
      </p>
      <p>
        ClawBio's own skills are assessed first, and non-passing results are published. Under the tier definitions
        above, a system cannot claim the benchmarked tier on the strength of its own authors' benchmarking, and that
        constraint applies to ClawBio.
      </p>

      <h2 id="cite">How to cite</h2>
      <p>Cite the article, not this page.</p>
      <pre tabindex="0"><code>@article{corpas2026agentic,
  title   = {Agentic genomics: From pipeline automation to autonomous validation},
  author  = {Corpas, Manuel and Guio, Heinner and Fatumo, Segun},
  journal = {Cell Genomics},
  volume  = {6},
  pages   = {101305},
  year    = {2026},
  doi     = {10.1016/j.xgen.2026.101305}
}</code></pre>
      <p>
        Corpas M, Guio H, Fatumo S. Agentic genomics: From pipeline automation to autonomous validation.
        <em>Cell Genomics</em>. 2026;6:101305. doi:10.1016/j.xgen.2026.101305
      </p>

      <h2 id="interests">Declaration of interests</h2>
      <p>
        ClawBio is an open-source project founded by Manuel Corpas, who is a co-author of the article quoted on this
        page. A definition authored by the maintainer of a skill library, whose second condition concerns validated
        skill libraries, carries an obvious conflict. Three things are done about it rather than said about it: the
        terminology disclaimer above is the article's own and is reproduced in full; ClawBio is assessed against the
        definition before anyone else is, with failures published; and no ClawBio component is described as benchmarked
        on the basis of benchmarking performed by its authors. The article's full Declaration of Interests is published
        with it.
      </p>
    </main>

    <footer>
      <div class="wrap">
        <p>
          ClawBio &middot; <a :href="url('/')">clawbio.ai</a> &middot;
          <a href="https://github.com/ClawBio/ClawBio">GitHub</a> &middot;
          <a :href="url('/benchmarks.html')">Benchmarks</a>
        </p>
        <p class="u-mt-0p6rem">
          Quotations from Corpas et al., <em>Cell Genomics</em> 6, 101305 (2026), open access under CC BY-NC-ND,
          reproduced with attribution.
        </p>
      </div>
    </footer>
  </div>
</template>
