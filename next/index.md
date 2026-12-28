---
url: https://clawbio.ai/index.md
description: "ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call."
---

# The first _bioinformatics-native_ AI agent skill library

ClawBio is where biological AI gets its skills: a curated, reproducible, open repository any agent can call.

[Read the docs](/docs/)
[Browse skills](/docs/skills/)

**{passing.pass} of {passing.total}** independent tests pass, across {benchRows} of our {n.skills} skills, on {siteDate(bench.date)}. [See the results](/benchmarks/)

**Skills draw on {frontmatter.sources.length} open evidence sources.** Pick one to see a skill that uses it.

##  skills, {n.demo} with runnable demo data

Try one immediately, without your own files.

## Reproducing bioinformatics analyses is broken

Researchers re-ran the code behind published biomedical papers. Only 4 in 100 gave the same results.

Source: [Samuel and Mietchen, GigaScience, 2024](https://doi.org/10.1093/gigascience/giad113). It tested 22,578 Jupyter notebooks from biomedical papers, shown here per 100 and rounded.

## With ClawBio, results are reproducible

A drug warning should be the same every time. We checked one person's DNA against {replay.total} drugs, twice. All {replay.same} matched.

Tested with [PharmGx Reporter](/docs/skills/pharmgx-reporter) on 23 Dec 2026, using its demo file: a real person's public 23andMe data. Only the timestamp differed. Exact files vary by skill, and some replays still require local tools or original inputs.

## Written by researchers. _Run by any AI agent._

ClawBio skills are domain experts' proven pipelines.

Source: [CPIC guideline for CYP2C19 and clopidogrel, 2022](https://pmc.ncbi.nlm.nih.gov/articles/PMC9287492/).

## Genomics skills, in your editor

Every ClawBio skill is a plain [Agent Skills](https://agentskills.io) folder.

```text file=docs/src/parts/install-prompt.txt lines=9

```

```text
git clone --depth 1 https://github.com/ClawBio/ClawBio.git
cd ClawBio
curl -LsSf https://astral.sh/uv/install.sh | sh
~/.local/bin/uv run python clawbio.py run pharmgx --demo
```

```text
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio
```

```text
# Cursor, VS Code, Codex, Zed: Agent Skills
git clone https://github.com/ClawBio/ClawBio
cp -r ClawBio/skills/pharmgx-reporter ~/.agents/skills/
```

```text
# Python, any language
pip install clawbio
clawbio run pharmgx --demo
```

Other editors: copy or symlink the skill folders you need into `~/.agents/skills/`.

<!-- markdownlint-disable MD041 -- included under the page's own heading -->

<!-- The opening lines of one skill's files, read from skills/pharmgx-reporter/ at build time, and of what
`clawbio run pharmgx --demo` wrote on 22 December 2026 (the bundled demo data, no patient). -->

```yaml file=skills/pharmgx-reporter/SKILL.md lines=16

```

```python file=skills/pharmgx-reporter/pharmgx_reporter.py lines=16

```

```text file=skills/pharmgx-reporter/demo_patient.txt lines=8

```

```python file=skills/pharmgx-reporter/tests/test_repro_bundle.py lines=16

```

```text
# ClawBio PharmGx Report

**Date**: 2026-12-22 23:54 UTC
**Input**: `demo_patient.txt`
**Format detected**: 23andme
**Checksum (SHA-256)**: `ffe44b340edfbb21abf648f00c2ce68715f5c9453a590caef753bc25e316c5cc`
**Total SNPs in file**: 23
**Pharmacogenomic SNPs found**: 23/33
**Genes profiled**: 13
**Drugs assessed**: 59

```

```json
{
  "skill": "pharmgx",
  "version": "0.2.0",
  "completed_at": "2026-12-22T23:54:04.359963+00:00",
  "input_checksum": "sha256:ffe44b340edfbb21",
  "datasets": [
    {
      "namespace": "https://api.cpicpgx.org",
      "name": "diplotype_phenotype",
      "version": "2026-10-05"
    },
    {
      "namespace": "https://files.cpicpgx.org",
      "name": "DPYD_Diplotype_Phenotype_Table.xlsx",
      "version": "2026-08-07"
    }
```

```bash
#!/usr/bin/env bash
# Reproduce this ClawBio PharmGx report. Input SHA-256: ffe44b340edfbb21abf648f00c2ce68715f5c9453a590caef753bc25e316c5cc
set -euo pipefail
SCRIPT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")" && pwd)"
OUTPUT_DIR="$(dirname "$SCRIPT_DIR")"
if [ -z "${CLAWBIO_ROOT:-}" ]; then
  for _start in "$SCRIPT_DIR" "$PWD"; do
    _dir="$_start"
    while [ "$_dir" != "/" ] && [ ! -d "$_dir/skills" ]; do _dir="$(dirname "$_dir")"; done
    if [ -d "$_dir/skills" ]; then CLAWBIO_ROOT="$_dir"; break; fi
  done
fi
CLAWBIO_ROOT="${CLAWBIO_ROOT:-}"
if [ ! -d "$CLAWBIO_ROOT/skills" ]; then
  echo "Cannot find the ClawBio checkout (CLAWBIO_ROOT=${CLAWBIO_ROOT:-unset})." >&2
  echo "Run this from inside a ClawBio clone, or set CLAWBIO_ROOT=/path/to/ClawBio." >&2
  exit 1
fi

"${PYTHON:-python3}" "$CLAWBIO_ROOT/skills/pharmgx-reporter/pharmgx_reporter.py" \
  --demo \
  --output \
  "$OUTPUT_DIR"
```

```text
9d6a8c512ba3a73cc01ad83c7cc2920f166c13d18d4fe840855861e135fe8a9b  report.md
5bfd4865f7a5a0161de3611302333fdbabccef6fa7433cedbe77c48cf5814978  report.html
56f48f2e075ae8b4e8262366ce8001f3c59cc95de4ac8ee6f77f1aaf167abb41  result.json
3f8bf0dd57fd9e94e14ebaa2a931d89cde84e54ec0c6da90aa89c938e5d07375  reproducibility/commands.sh
018da3da44bc8bb38fbba5e4311df046ccf1bbd040cdea8f1faf18b8f0b309d9  reproducibility/environment.yml
```

- **{n.skills} skills**, {n.cli} with a deterministic CLI entry point
- **Demo data included**, your files only when you pass them
- **Local-first**. No server, no hosted endpoint, by design. Skills that transmit data to external services are clearly labelled and run only when you invoke them.
- **New in [v0.7.0](/releases/v0.7.0/)**: installs as a Claude Code plugin

[What is new in v0.7.0](/releases/v0.7.0/)
[Release notes](https://github.com/ClawBio/ClawBio/releases/tag/v0.7.0)

## Get started in 30 seconds

Install with pip or through your AI agent.

 w.name !== 'conda')}
  labels={frontmatter.install.labels}
/>

[Read the docs](/docs/)
[Star on GitHub](https://github.com/ClawBio/ClawBio)

<video width="1280" height="640" controls poster={frontmatter.social.image} preload="none">
  <source src="https://github.com/ClawBio/ClawBio/releases/download/v0.2.0/david-nutrigx-demo.mp4" type="video/mp4" />
  <track kind="captions" srclang="en" label="English" src={withBase('/captions/nutrigx-demo.vtt')} />
</video>

NutriGx Advisor, a community-contributed skill, running locally on raw genetic data
