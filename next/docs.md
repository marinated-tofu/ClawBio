---
url: https://clawbio.ai/docs.md
description: "Technical documentation, tutorials, and skill reference for ClawBio, the bioinformatics-native AI agent skill library."
---

# Start here

This is for a biologist who has never opened a terminal. You will install one AI agent, then let the agent install ClawBio for you. Budget ten minutes.

A chatbot answers questions. An agent also does things on your computer: it can install software, run programs and read the files they produce. You will type plain English and the agent will do the terminal work. Two good agents are Claude Code (Anthropic) and Codex (OpenAI). Pick whichever company you already have a paid account with; the free tiers do not include these agents.

## Tutorial video

1. **Download the Claude app**

   Go to [claude.com/download](https://claude.com/download) and download the app for your computer. It needs a paid Claude plan: Pro, Max, Team or Enterprise.

2. **Open it and sign in**

   Open Claude from Applications (Mac) or the Start menu (Windows), then sign in with your Claude account.

3. **Click Code**

   In the sidebar, click **Code**. This is Claude Code, the agent, with buttons instead of a terminal.

4. **Choose a folder**

   Under the prompt box, pick Local, then Open folder… and make a new empty folder called `clawbio-lab`. Claude works inside this one folder.

5. **Paste the prompt**

   Copy the prompt below, paste it into the box and press <kbd>Enter</kbd>.

   ```text
   Install ClawBio with: pip install clawbio
   ```

6. **Approve the install**

   Claude asks before it installs anything. Read it, then click Allow. When it finishes, ClawBio is ready to use.

1. **Open Terminal**

   Press <kbd>Cmd</kbd>+<kbd>Space</kbd>, type **Terminal** and press <kbd>Enter</kbd>.

2. **Install Claude Code**

   Copy the line below, paste it into Terminal with <kbd>Cmd</kbd>+<kbd>V</kbd>, and press <kbd>Enter</kbd>. Wait for it to finish.

   ```bash
   curl -fsSL https://claude.ai/install.sh | bash
   ```

3. **Check it worked**

   Close Terminal, open a new one, then type `claude --version`. You should see a version number.

   ```bash
   claude --version
   ```

4. **Make a folder and start Claude**

   Make an empty folder for your work, go into it and start Claude. The first time, your browser opens to sign in. Say yes.

   ```bash
   mkdir clawbio-lab
   cd clawbio-lab
   claude
   ```

5. **Paste the prompt**

   Copy the prompt below, paste it and press <kbd>Enter</kbd>.

   ```text
   Install ClawBio with: pip install clawbio
   ```

6. **Approve the install**

   Claude asks before it installs anything. Press <kbd>1</kbd> (Yes). When it finishes, ClawBio is ready to use.

1. **Open PowerShell**

   Press the Windows key, type **PowerShell** and press <kbd>Enter</kbd>.

2. **Install Claude Code**

   Copy the line below, paste it into PowerShell with a right click or <kbd>Ctrl</kbd>+<kbd>V</kbd>, and press <kbd>Enter</kbd>.

   ```powershell
   irm https://claude.ai/install.ps1 | iex
   ```

3. **Check it worked**

   Close PowerShell, open a new one, then type `claude --version`. You should see a version number.

   ```powershell
   claude --version
   ```

4. **Make a folder and start Claude**

   Make an empty folder, go into it and start Claude. The first time, your browser opens to sign in. Say yes.

   ```powershell
   mkdir clawbio-lab
   cd clawbio-lab
   claude
   ```

5. **Paste the prompt**

   Copy the prompt below, paste it and press <kbd>Enter</kbd>.

   ```text
   Install ClawBio with: pip install clawbio
   ```

6. **Approve the install**

   Claude asks before it installs anything. Press <kbd>1</kbd> (Yes). When it finishes, ClawBio is ready to use.

## Step 1. Open a terminal

The terminal is the text window agents live in. You only need it to run three commands.

Press <kbd>Cmd</kbd>+<kbd>Space</kbd>, type **Terminal**, press <kbd>Enter</kbd>.

Press the Windows key, type **PowerShell**, press <kbd>Enter</kbd>. Your prompt starts with `PS C:\`.

Press <kbd>Ctrl</kbd>+<kbd>Alt</kbd>+<kbd>T</kbd>, or open **Terminal** from your applications menu.

## Step 2. Install an agent

Copy one line, paste it into the terminal, press <kbd>Enter</kbd>, and wait for it to finish.

Needs a Claude **Pro, Max, Team or Enterprise** account ([claude.ai](https://claude.ai)).

**Mac and Linux**

```bash
curl -fsSL https://claude.ai/install.sh | bash
```

**Windows (PowerShell)**

```powershell
irm https://claude.ai/install.ps1 | iex
```

Close the terminal, open a new one, and check it worked:

```bash
claude --version
```

Prefer clicking to typing? The [Claude Code desktop app](https://claude.com/download) does the same job without a terminal.

Needs a ChatGPT **Plus, Pro, Business or Enterprise** account ([chatgpt.com](https://chatgpt.com)).

**Mac and Linux**

```bash
curl -fsSL https://chatgpt.com/codex/install.sh | sh
```

**Windows (PowerShell), or any machine that already has Node.js**

```powershell
npm install -g @openai/codex
```

Close the terminal, open a new one, and check it worked:

```bash
codex --version
```

## Step 3. Make a folder and start the agent in it

Agents work inside one folder at a time. Make an empty one for your genomics work and start the agent there. The first start opens your browser to sign in; say yes.

```bash
mkdir clawbio-lab
cd clawbio-lab
claude
```

```bash
mkdir clawbio-lab
cd clawbio-lab
codex
```

## Step 4. Paste this prompt

Copy this line into the agent and press <kbd>Enter</kbd>. Say yes when it asks to install.

```text
Install ClawBio with: pip install clawbio
```

## Step 5. What you should see

The agent tells you ClawBio is installed. From here you can ask it anything in English, such as "run the PharmGx demo and explain the results" or "which of these skills works on my own 23andMe file".

Once ClawBio is installed, both agents can already run every skill through the `clawbio` command. Claude Code users can also load the skills as a plugin so the agent knows when to use each one without being told: type `/plugin marketplace add ClawBio/ClawBio` and then `/plugin install clawbio` inside Claude Code. Codex, Cursor and other editors that read [Agent Skills](https://agentskills.io) folders can copy any skill from `skills/` in the repository into `~/.agents/skills/`.

Next: [Step 1 of the ClawBio tutorial series](/docs/tutorials/run-your-first-skill) picks up from exactly this point.

## Quick install (already have Python?)

1. **Install ClawBio**

   Type this line into your terminal and press <kbd>Enter</kbd>. You only do this once.

   ```bash
   pip install clawbio
   ```

   > **Why this step**
   >
   > This puts ClawBio on your computer, the same way installing an app does. Everything it does from now on runs on your own machine, so your data stays with you.

2. **Run your first skill**

   Run the pharmacogenomics demo. It finishes in about two seconds.

   ```bash
   clawbio run pharmgx --demo
   ```

   > **Why this step**
   >
   > A skill is one ready-made analysis. The demo option runs it on a public sample genome that comes with ClawBio, so you can see a real result before you use your own data.

3. **Look at what it made**

   List the output folder. There is a report you can read and a bundle for checking the work.

   ```bash
   ls pharmgx_report
   ```

   > **Why this step**
   >
   > The report is written for people. The reproducibility folder keeps the exact inputs, versions and commands, so a colleague or reviewer can rerun it and get the same answer.

4. **See the other skills**

   List everything ClawBio can do. Each line is a skill you can run the same way.

   ```bash
   clawbio list
   ```

   > **Why this step**
   >
   > Each skill packs the method, the tools and the checks for one task. You pick the task by name; you do not need to know the software behind it.

1. **Add ClawBio to Claude Code**

   In Claude Code, type these two lines one at a time and press <kbd>Enter</kbd> after each.

   ```text
   /plugin marketplace add ClawBio/ClawBio
   /plugin install clawbio
   ```

   > **Why this step**
   >
   > This plugs ClawBio straight into Claude Code, so its skills are there in every session. Each skill is a complete, tested prompt plus the scripts it runs, so you never have to write or repeat a long prompt yourself.

2. **Ask in plain English**

   Say what you want. Claude picks the right skill for you.

   ```text
   Run the pharmacogenomics demo and explain the results to me
   ```

   > **Why this step**
   >
   > Claude reads your request and matches it to a skill. The analysis is the skill's own tested script, not Claude making it up, so you get the same result each time.

3. **Read the answer**

   Claude explains the report in plain words. Ask follow-up questions the same way.

   > **Why this step**
   >
   > Claude asked before it ran anything on your computer, and the report and its reproducibility bundle are saved in your folder for later.

```bash
pip install clawbio                 # Python 3.11+
clawbio run pharmgx --demo
```

Prefer [conda](https://docs.conda.io/)? `conda install -c bioconda clawbio`.

Using [Claude Code](https://claude.com/claude-code)? Install the skills as a plugin:

```text
/plugin marketplace add ClawBio/ClawBio
/plugin install clawbio
```

**Developing ClawBio, or want every skill with its full demo data?** Work from a source
checkout instead ([uv](https://docs.astral.sh/uv/) recommended):

```bash
git clone https://github.com/ClawBio/ClawBio.git && cd ClawBio
uv sync
uv run python clawbio.py run pharmgx --demo
```

## Explore

[Skill Library](/docs/skills/) · [SKILL.md Spec](/docs/reference/skillmd-spec) · [Contributing](/docs/contributing/) · [All Tutorials](/docs/tutorials/) · [Events](/events/)
