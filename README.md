# SARA v2 — Smart Autonomous Research Assistant

A persistent, file-grounded personal AI assistant powered by Claude. Runs on any Linux machine (tested on Raspberry Pi) with a cyberpunk-themed web UI.

## What is SARA?

SARA is a stateful AI agent that maintains memory across sessions through markdown files. Unlike typical chatbots, SARA:

- **Remembers** — persists facts, preferences, and session logs to disk
- **Has personality** — warm, direct, opinionated (configurable via `SOUL.md`)
- **Has shell access** — can run commands, read/write files on your machine
- **Anti-hallucinates** — only states facts from its memory files, flags uncertainty

## Architecture

```
agent.py          ← FastAPI server + Claude Agent SDK integration + embedded UI
workspace/
  SOUL.md         ← Personality & boundaries
  IDENTITY.md     ← Agent metadata
  USER.md         ← User profile & preferences (learned over time)
  AGENTS.md       ← Behavioral instructions & workflows
  TOOLS.md        ← Available tools & environment info
  MEMORY.md       ← Append-only long-term memory
  HEARTBEAT.md    ← Startup checks & scheduled tasks
  BOOTSTRAP.md    ← First-run instructions
  memory/         ← Daily session logs (YYYY-MM-DD.md)
```

Every request, SARA re-reads all bootstrap files + today/yesterday's logs and injects them as a system prompt. Edits to any file take effect immediately.

## Setup

### Prerequisites
- Python 3.11+
- [Claude Agent SDK](https://docs.anthropic.com/en/docs/claude-agent-sdk) (`claude_agent_sdk`)
- A valid Anthropic API key (or Claude Code session)

### Install

```bash
# Clone
git clone https://github.com/mickeysbyte/SARA-v2.git
cd SARA-v2

# Create venv & install deps
python3 -m venv .
source bin/activate
pip install -r requirements.txt

# Run
uvicorn agent:app --host 0.0.0.0 --port 8765
```

Open `http://localhost:8765` in your browser.

### Run as a systemd service (optional)

```ini
# ~/.config/systemd/user/sara.service
[Unit]
Description=SARA Agent
After=network.target

[Service]
WorkingDirectory=/path/to/SARA-v2
ExecStart=/path/to/SARA-v2/bin/uvicorn agent:app --host 0.0.0.0 --port 8765
Restart=always

[Install]
WantedBy=default.target
```

```bash
systemctl --user enable --now sara
```

## Customization

Edit the workspace markdown files to make SARA yours:

- **`SOUL.md`** — Change personality, tone, boundaries
- **`USER.md`** — Add your name, preferences
- **`IDENTITY.md`** — Rename the agent, change the host
- **`TOOLS.md`** — Document what tools/environment SARA has access to
- **`MEMORY.md`** — SARA appends here automatically; you can seed it too

## Privacy

Your personal data lives only in `workspace/MEMORY.md`, `workspace/USER.md`, and `workspace/memory/`. These are gitignored by default. **Never commit them to a public repo.**

## License

MIT
