---
url: https://clawbio.ai/ClawBio/docs/tutorials/telegram-bot.md
description: Set up the RoboTerri Telegram bot to run ClawBio skills from your phone.
---

# Telegram Bot

Deploy **RoboTerri** — a Telegram bot that runs ClawBio bioinformatics skills using any LLM as the reasoning engine. Send genetic data, medication photos, or natural language questions and get personalised genomic reports back.

***

## Prerequisites

* Python {{ facts.pythonMin }}+
* ClawBio cloned and working (`python3 clawbio.py run pharmgx --demo`)
* A Telegram account
* An API key from any OpenAI-compatible LLM provider

## 1. Install Bot Dependencies

```bash
cd ClawBio
pip3 install -e .
```

## 2. Create a Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`, choose a name and username
3. Save the **bot token** BotFather gives you

### Get your chat ID (optional)

The bot is open to all users by default. To identify yourself as admin (bypasses rate limits):

1. Start a conversation with your new bot
2. Send any message
3. Visit `https://api.telegram.org/bot<YOUR_TOKEN>/getUpdates`
4. Find `"chat":{"id":123456789}` — that number is your chat ID

## 3. Configure Your LLM Provider

Create a `.env` file in the ClawBio root directory:

```bash
# Telegram
TELEGRAM_BOT_TOKEN=your-bot-token-here

# LLM provider
LLM_API_KEY=your-api-key-here
CLAWBIO_MODEL=gemini-2.0-flash

# Optional
TELEGRAM_CHAT_ID=your-chat-id-here
RATE_LIMIT_PER_HOUR=10
```

### Provider Examples

Any provider that speaks the OpenAI chat completions API works. Set `LLM_BASE_URL` to point to your provider:

:::tabs
\== Google Gemini (free)

```bash
LLM_BASE_URL=https://generativelanguage.googleapis.com/v1beta/openai/
LLM_API_KEY=your-google-api-key
CLAWBIO_MODEL=gemini-2.0-flash
```

Get a free API key at [aistudio.google.com/apikey](https://aistudio.google.com/apikey) — 1,500 requests/day.

\== OpenAI

```bash
LLM_API_KEY=sk-...
CLAWBIO_MODEL=gpt-4o
```

\== Anthropic (via OpenRouter)

```bash
LLM_BASE_URL=https://openrouter.ai/api/v1
LLM_API_KEY=sk-or-...
CLAWBIO_MODEL=anthropic/claude-sonnet-4-5-20250929
```

\== Ollama (local, free)

```bash
LLM_BASE_URL=http://localhost:11434/v1
LLM_API_KEY=ollama
CLAWBIO_MODEL=llama3.1
```

:::

::: tip Vision and tool calling
Photo/drug detection requires a model with vision capabilities (e.g. GPT-4o, Claude Sonnet, Gemini Pro). Tool calling requires function calling support. Most major providers support both.
:::

## 4. Run the Bot

```bash
python3 bot/roboterri.py
```

You should see:

```
🤖 RoboTerri is running...
```

## 5. Try It Out

Open your bot in Telegram and try these:

| Action                  | What happens                                                   |
| ----------------------- | -------------------------------------------------------------- |
| `/start`                | Welcome message and available commands                         |
| `/skills`               | List all available ClawBio skills                              |
| `/demo pharmgx`         | Run PharmGx with demo data — returns a pharmacogenomics report |
| Send a `.txt` file      | Analyses a 23andMe-format genetic file                         |
| Send a medication photo | Identifies the drug and checks for gene-drug interactions      |
| Ask a question          | Routes to the most relevant skill via the LLM                  |

## 6. Discord Support

RoboTerri also supports Discord. The setup is similar:

1. Create a bot at [discord.com/developers/applications](https://discord.com/developers/applications)
2. Enable **Message Content Intent** under Privileged Gateway Intents
3. Add to your `.env`:

```bash
DISCORD_BOT_TOKEN=your-discord-bot-token-here
DISCORD_CHANNEL_ID=your-channel-id-here
```

4. Run: `python3 bot/roboterri_discord.py`

Discord commands use `!` instead of `/` (e.g. `!demo pharmgx`).

## Security Notes

* All genetic data is processed locally — nothing leaves your machine
* Per-user rate limiting prevents abuse (default: 10 messages/hour)
* Never commit your `.env` file (already in `.gitignore`)

## Minimal Telegram Adapter Tutorial

This compact Telegram walkthrough builds a small teaching bot rather than the
current production adapters. It preserves the original request/response pattern
in the smallest useful form.

For maintained interfaces, see [`bot/`](https://github.com/ClawBio/ClawBio/blob/main/bot) and [`bot/README.md`](https://github.com/ClawBio/ClawBio/blob/main/bot/README.md):
there are Telegram, Discord, and WhatsApp adapters. A browser route through the
OpenClaw bridge is documented in [docs/custom-domain-webchat.md](/guide/how-to/custom-domain-webchat)
and is more operationally involved.

**Time**: ~20 minutes | **Difficulty**: Intermediate | **Prerequisites**: Python 3.12+, Telegram for this walkthrough

***

### Table of Contents

1. [Overview](#1-overview)
2. [Prerequisites](#2-prerequisites)
3. [Clone and Install ClawBio](#3-clone-and-install-clawbio)
4. [Create a Telegram Bot](#4-create-a-telegram-bot)
5. [Get Your Telegram Chat ID](#5-get-your-telegram-chat-id)
6. [Configure Environment](#6-configure-environment)
7. [Build the Bot](#7-build-the-bot)
8. [Run It](#8-run-it)
9. [Test It](#9-test-it)
10. [What the Maintained Adapters Add](#10-what-the-maintained-adapters-add)
11. [Next Steps](#11-next-steps)
12. [Troubleshooting](#12-troubleshooting)

***

### 1. Overview

```
      ┌── report + figures; you choose next command ─┐
      ▼                                              │
You (Telegram)                                       │
      │ sends command or file                        │
      ▼                                              │
Toy Telegram bot on your machine                     │
      │ calls clawbio.py                             │
      ▼                                              │
ClawBio skills (local)                               │
      └──────────────────────────────────────────────┘
```

The bot you'll build:

* accepts commands and genetic data files in Telegram
* routes to ClawBio by command or file extension
* runs the analysis **locally** — no genetic data leaves your machine
* sends reports and figures back to Telegram, where you decide the next step

#### Common Confusions

* **LLM integration**: this toy bot does not use an LLM. It maps `/demo` and file
  extensions directly to `python3 clawbio.py run ...`. The maintained adapters in
  [`bot/`](https://github.com/ClawBio/ClawBio/blob/main/bot) add the LLM as a planning layer: it chooses a candidate local
  tool call from tool descriptions, argument schemas, and the user's wording.
  The adapter still validates and executes `clawbio.py` locally.
* **Slash commands**: `/start`, `/list`, and `/demo` are Telegram bot commands
  handled by `python-telegram-bot`'s `CommandHandler`. They are separate from the
  repository's [`commands/`](https://github.com/ClawBio/ClawBio/tree/main/commands) directory, which contains
  agent-facing slash-command workflows such as `/analyse` and `/run-demo`.

***

### 2. Prerequisites

| Requirement | Version | Check                        |
|-------------|---------|------------------------------|
| Python      | 3.12+   | `python3 --version`          |
| pip         | latest  | `pip3 install --upgrade pip` |
| Git         | any     | `git --version`              |
| Telegram    | account + app for this walkthrough | [telegram.org](https://telegram.org) |

#### macOS

```bash
brew install python@3.12
```

#### Linux (Ubuntu/Debian)

```bash
sudo apt update && sudo apt install python3.12 python3.12-venv python3-pip
```

***

### 3. Clone and Install ClawBio

```bash
git clone https://github.com/ClawBio/ClawBio.git
cd ClawBio
pip3 install -e .
```

Verify it works:

```bash
python3 clawbio.py list
python3 clawbio.py run pharmgx --demo
```

You should see a pharmacogenomics report generated in under 1 second.

Install the two Python packages used by the teaching bot:

```bash
pip3 install "python-telegram-bot[job-queue]>=21.0" python-dotenv
```

***

### 4. Create a Telegram Bot

1. Open Telegram and search for **@BotFather**
2. Send `/newbot`
3. Choose a **name** (e.g., "My ClawBio Agent")
4. Choose a **username** (must end in `bot`, e.g., `my_clawbio_bot`)
5. BotFather replies with your **bot token** — save it securely

> **Security**: Never share your bot token or commit it to Git. Treat it like a password.

#### Optional: Set bot commands

Still in the BotFather chat, send `/setcommands`, select your bot, then paste:

```
start - Start the bot
list - List ClawBio skills
demo - Run a ClawBio demo skill
```

***

### 5. Get Your Telegram Chat ID

Restrict your bot so only you can use it. To find your chat ID:

1. Start a conversation with your new bot (press **Start**)
2. Send any message (e.g., "hello")
3. Open this URL in your browser (replace `YOUR_BOT_TOKEN`):

```
https://api.telegram.org/botYOUR_BOT_TOKEN/getUpdates
```

4. Look for `"chat":{"id":123456789}` — that number is your **chat ID**

Alternatively, search for **@userinfobot** on Telegram and send `/start`.

***

### 6. Configure Environment

Create a file called `.env` in the ClawBio directory:

```
TELEGRAM_BOT_TOKEN=your-bot-token-here
TELEGRAM_CHAT_ID=your-chat-id-here
```

The teaching bot uses `TELEGRAM_CHAT_ID` as a simple allow-list so only your
chat can run local analyses.

Add `.env` to your `.gitignore` so it never gets committed:

```bash
echo ".env" >> .gitignore
```

***

### 7. Build the Bot

Create a file called `telegram_bot.py` in the ClawBio directory:

````python
#!/usr/bin/env python3
"""Minimal Telegram bot that runs ClawBio skills."""

import os
import subprocess
import tempfile
from pathlib import Path

from dotenv import load_dotenv
from telegram import Update
from telegram.ext import (
    Application,
    CommandHandler,
    ContextTypes,
    MessageHandler,
    filters,
)

load_dotenv()

# The token and chat ID stay outside the script so they are not committed.
BOT_TOKEN = os.environ["TELEGRAM_BOT_TOKEN"]
ALLOWED_CHAT_ID = int(os.environ["TELEGRAM_CHAT_ID"])
CLAWBIO = Path(__file__).parent / "clawbio.py"


def is_authorised(update: Update) -> bool:
    # Keep the demo private; remove this check only for a public bot.
    return update.effective_chat.id == ALLOWED_CHAT_ID


async def start(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorised(update):
        return
    await update.message.reply_text(
        "ClawBio Telegram Bot\n\n"
        "Commands:\n"
        "  /demo <skill>  — Run a demo (pharmgx, equity, nutrigx, compare)\n"
        "  /list           — List available skills\n\n"
        "Or send a genetic data file (.txt, .csv, .vcf) to analyse it."
    )


async def list_skills(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorised(update):
        return
    result = subprocess.run(
        ["python3", str(CLAWBIO), "list"],
        capture_output=True, text=True, timeout=30,
    )
    await update.message.reply_text(f"```\n{result.stdout}\n```", parse_mode="Markdown")


async def demo(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    if not is_authorised(update):
        return
    skill = ctx.args[0] if ctx.args else "pharmgx"
    await update.message.reply_text(f"Running {skill} demo...")

    with tempfile.TemporaryDirectory() as tmpdir:
        # Call the local CLI. The bot is only a thin Telegram wrapper.
        cmd = ["python3", str(CLAWBIO), "run", skill, "--demo", "--output", tmpdir]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            await update.message.reply_text(f"Error:\n```\n{result.stderr[:2000]}\n```", parse_mode="Markdown")
            return

        # Telegram messages have length limits, so split long stdout summaries.
        if result.stdout.strip():
            for chunk in [result.stdout[i:i+4000] for i in range(0, len(result.stdout), 4000)]:
                await update.message.reply_text(chunk)

        # Send generated files (reports, figures)
        output = Path(tmpdir)
        for md_file in sorted(output.rglob("*.md")):
            await update.message.reply_document(document=open(md_file, "rb"))
        for img_file in sorted(output.rglob("*.png")):
            await update.message.reply_photo(photo=open(img_file, "rb"))


async def handle_file(update: Update, ctx: ContextTypes.DEFAULT_TYPE):
    """Auto-detect genetic file and run the appropriate skill."""
    if not is_authorised(update):
        return
    doc = update.message.document
    if not doc:
        return

    await update.message.reply_text(f"Received {doc.file_name}. Analysing...")

    tg_file = await doc.get_file()
    with tempfile.TemporaryDirectory() as tmpdir:
        # Keep uploaded data and generated output in a temporary local directory.
        local_path = Path(tmpdir) / doc.file_name
        await tg_file.download_to_drive(local_path)

        # Detect skill by extension
        ext = local_path.suffix.lower()
        if ext in (".txt", ".csv"):
            skill = "pharmgx"
        elif ext == ".vcf":
            skill = "equity"
        else:
            await update.message.reply_text(f"Unsupported file type: {ext}")
            return

        out_dir = Path(tmpdir) / "output"
        out_dir.mkdir()
        cmd = ["python3", str(CLAWBIO), "run", skill, "--input", str(local_path), "--output", str(out_dir)]
        result = subprocess.run(cmd, capture_output=True, text=True, timeout=300)

        if result.returncode != 0:
            await update.message.reply_text(f"Error:\n```\n{result.stderr[:2000]}\n```", parse_mode="Markdown")
            return

        if result.stdout.strip():
            for chunk in [result.stdout[i:i+4000] for i in range(0, len(result.stdout), 4000)]:
                await update.message.reply_text(chunk)

        for md_file in sorted(out_dir.rglob("*.md")):
            await update.message.reply_document(document=open(md_file, "rb"))
        for img_file in sorted(out_dir.rglob("*.png")):
            await update.message.reply_photo(photo=open(img_file, "rb"))


def main():
    app = Application.builder().token(BOT_TOKEN).build()
    # Telegram slash commands are wired to plain Python functions here.
    app.add_handler(CommandHandler("start", start))
    app.add_handler(CommandHandler("list", list_skills))
    app.add_handler(CommandHandler("demo", demo))
    # Uploaded documents use the extension-based router above.
    app.add_handler(MessageHandler(filters.Document.ALL, handle_file))
    print("Bot is running. Press Ctrl+C to stop.")
    app.run_polling()


if __name__ == "__main__":
    main()
````

This is a self-contained bot (~100 lines) that:

* Restricts access to your chat ID only
* Runs `/demo pharmgx`, `/demo equity`, `/demo compare` etc.
* Auto-detects genetic file types when you send a document
* Sends back reports and figures

***

### 8. Run It

```bash
python3 telegram_bot.py
```

You should see:

```
Bot is running. Press Ctrl+C to stop.
```

#### Run in the background (optional)

Using nohup

```bash
nohup python3 telegram_bot.py > bot.log 2>&1 &
```

Or using [screen](https://www.gnu.org/software/screen/):

```bash
screen -S clawbio-bot
python3 telegram_bot.py
```

To detach use Ctrl+A followed by 'D'.
To reattach from the command line: screen -r clawbio-bot

***

### 9. Test It

Open your Telegram bot and try:

#### List skills

```
You: /list
Bot: Available skills:
       pharmgx    Pharmacogenomics reporter ...
       equity     HEIM equity scorer ...
       ...
```

#### Run a demo

```
You: /demo pharmgx
Bot: Running pharmgx demo...
     CYP2D6 *4/*4 — Poor Metabolizer → 10 drugs AVOID
     [report.md attached]
     [figures attached]
```

#### Send your own genetic data

1. Export your 23andMe raw data (Settings > 23andMe Data > Download Raw Data)
2. Send the `.txt` file to the bot
3. The bot auto-detects the format and runs PharmGx Reporter

```
You: [attach 23andMe_raw_data.txt]
Bot: Received 23andMe_raw_data.txt. Analysing...
     CYP2C19 *1/*2 — Intermediate Metabolizer
     ...
```

***

### 10. What the Maintained Adapters Add

The teaching bot above is intentionally thin. The maintained adapters in
[`bot/`](https://github.com/ClawBio/ClawBio/blob/main/bot) build on the same local `clawbio.py` runner, but add the pieces
needed for conversational and multi-platform use. If you find yourself wanting
any of these, switch to a maintained adapter rather than expanding the toy bot.

| Capability | Teaching bot in this tutorial | Maintained adapters |
|------------|--------------------------------|---------------------|
| Routing | File extension and explicit commands | LLM tool-use loop with structured tool descriptions; optional `INTENTS.json` descriptors |
| State across messages | Stateless; every request starts a new subprocess | Pending action store with expiry, numbered replies, cancellation, and confirmation gates |
| Skill follow-ups | Sends stdout, reports, and figures | Renders `workflow_state`, `chat_summary_lines`, `suggested_actions`, and `preferred_artifacts` from `result.json` |
| Safety | Simple chat-ID allow-list | Per-skill flag allow-lists, file scoping, rate limits, and redacted audit logs |
| Platforms | Telegram only | Telegram, Discord, WhatsApp, and a browser route through the OpenClaw bridge |
| Media handling | Telegram documents and generated files | Documents, photos, queued media, and optional voice replies where supported |
| Client compatibility | Chat-only example | The same structured result fields can also be used by richer clients and GUI panels |

There is no architectural break between the two. The toy bot shows the core
loop; the maintained adapters keep that local runner and add planning, state,
platform handling, and structured follow-up menus around it. The structured
follow-up fields are described in the [Skill Action Contract](/guide/concepts/skill-action-contract).

***

### 11. Next Steps

* **Add more skills**: Extend `handle_file()` to route `.fastq` to metagenomics, or add keyword detection
* **Use a maintained adapter**: See the comparison above and the setup notes in [`bot/README.md`](https://github.com/ClawBio/ClawBio/blob/main/bot/README.md)
* **Build your own skill**: See [CONTRIBUTING.md](/contributing/) and the [skill template](/community/templates/skill-template)
* **Explore the architecture**: See [docs/architecture.md](/guide/concepts/architecture)
* **Watch the demo**: [ClawBio at UK AI Agent Hack](https://www.youtube.com/watch?v=eEEA71qSOmU)

***

### 12. Troubleshooting

#### "Error: TELEGRAM_BOT_TOKEN not set"

Create `.env` in the ClawBio root and add `TELEGRAM_BOT_TOKEN=...`.

#### "ModuleNotFoundError: No module named 'telegram'"

```bash
pip3 install "python-telegram-bot[job-queue]"
```

#### Bot doesn't respond

* Verify your chat ID matches what's in `.env`
* Check the bot token is correct (no extra spaces or quotes)
* Send `/start` to your bot first

#### ClawBio skill fails

Run it standalone to isolate the issue:

```bash
python3 clawbio.py run pharmgx --demo
```

#### Permission denied

Make sure `clawbio.py` is executable or invoke it via `python3`:

```bash
python3 clawbio.py run pharmgx --demo
```

***

*ClawBio is a research and educational tool. It is not a medical device and does not provide clinical diagnoses. Consult a healthcare professional before making any medical decisions.*

***

**Next:** [Context Management](/tutorials/context-management) — understand context windows and keep agent runs efficient.
