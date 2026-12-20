---
description: 'ClawBio is a bioinformatics-native skill library for AI agents that an agent, or you, can run locally on genomic data.'
title: Getting started
---

<script setup>
import facts from '../.vitepress/generated/facts.json'
</script>

# Getting started

ClawBio is a bioinformatics-native skill library for AI agents. It ships
{{ facts.skillCount }} skills ({{ facts.mvpCount }} at MVP) that an agent, or you,
can run locally on genomic data.

## Install

ClawBio needs Python {{ facts.pythonVersion }}.

::: code-group

```sh [pip]
pip install clawbio
```

```sh [conda]
conda install -c bioconda clawbio
```

```sh [uv (source checkout)]
git clone https://github.com/ClawBio/ClawBio.git && cd ClawBio
uv sync
```

:::

## Run your first skill

Every skill has a `--demo` mode with bundled data. The pharmacogenomics reporter
runs against the public [Corpasome demo genome](./demo-genome) in under two seconds:

```sh
clawbio run pharmgx --demo
```

From a source checkout, prefix with `uv run python clawbio.py` instead of `clawbio`.

## Use it from your agent

- **Claude Code plugin**: `/plugin marketplace add ClawBio/ClawBio`
- **Any editor that reads [Agent Skills](https://agentskills.io)**: copy or symlink
  folders from `skills/` into `~/.agents/skills/`.
- **Python library**: `from clawbio import run_skill; run_skill("pharmgx", demo=True)`

## Where next

- [Using ClawBio](./usage): library calls, slash commands, your own data, tests.
- [Concepts](./concepts/architecture): how skills, the orchestrator and the action contract fit together.
- [Tutorials](/tutorials/): notebooks that walk through building and running skills.
- [Skill catalogue](/skills/): search all {{ facts.skillCount }} skills.
