<!-- markdownlint-disable MD041 -- included under the page's own heading -->

A short walkthrough of every step. Pick how you want to set up: the **desktop app** needs no terminal at all, or follow the **Mac** or **Windows** terminal steps. The screens are drawn, not recorded, and the command output is shortened.

:::tabs
== Desktop app

<StepVideo name="setup-desktop-app" title="Setting up ClawBio in the Claude desktop app" :starts="[0, 6, 9.8, 14.6, 29.6, 37.7, 46.1]">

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
   I am a biologist with no programming experience. Please set up ClawBio for me
   and run its first demo, explaining what you are doing in plain language.

   1. Check whether Python 3.11 or newer is installed. If it is not, install it
      for my operating system and confirm it works.
   2. Install ClawBio with: pip install clawbio
   3. Run: clawbio run pharmgx --demo
   4. Open the report it produces and explain the findings to me as you would to
      a colleague: which genes were tested, what each result means, and what the
      reproducibility bundle is for.
   5. Then run: clawbio list
      and tell me which three skills you think I should try next and why.
   ```

6. **Approve each step**

   Claude says what it wants to do before it does it. Read it, then click Allow. Here it checks Python and installs ClawBio.

7. **Read your first report**

   Claude runs the demo and explains the report in plain words. From here, just ask in English.

</StepVideo>

== Mac terminal

<StepVideo name="setup-mac-terminal" title="Setting up ClawBio in the Mac terminal" :starts="[0, 7.5, 15.6, 23.1, 35.9, 42.7, 50.9]">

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
   I am a biologist with no programming experience. Please set up ClawBio for me
   and run its first demo, explaining what you are doing in plain language.

   1. Check whether Python 3.11 or newer is installed. If it is not, install it
      for my operating system and confirm it works.
   2. Install ClawBio with: pip install clawbio
   3. Run: clawbio run pharmgx --demo
   4. Open the report it produces and explain the findings to me as you would to
      a colleague: which genes were tested, what each result means, and what the
      reproducibility bundle is for.
   5. Then run: clawbio list
      and tell me which three skills you think I should try next and why.
   ```

6. **Approve each step**

   Claude says what it will run before it runs it. Press <kbd>1</kbd> (Yes) for each step.

7. **Read your first report**

   Claude runs the demo and explains the report. From here, just ask in plain English.

</StepVideo>

== Windows terminal

<StepVideo name="setup-windows-terminal" title="Setting up ClawBio in Windows PowerShell" :starts="[0, 7.7, 15.8, 23.4, 36.1, 42.9, 51.1]">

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
   I am a biologist with no programming experience. Please set up ClawBio for me
   and run its first demo, explaining what you are doing in plain language.

   1. Check whether Python 3.11 or newer is installed. If it is not, install it
      for my operating system and confirm it works.
   2. Install ClawBio with: pip install clawbio
   3. Run: clawbio run pharmgx --demo
   4. Open the report it produces and explain the findings to me as you would to
      a colleague: which genes were tested, what each result means, and what the
      reproducibility bundle is for.
   5. Then run: clawbio list
      and tell me which three skills you think I should try next and why.
   ```

6. **Approve each step**

   Claude says what it will run before it runs it. Press <kbd>1</kbd> (Yes) for each step.

7. **Read your first report**

   Claude runs the demo and explains the report. From here, just ask in plain English.

</StepVideo>

:::
