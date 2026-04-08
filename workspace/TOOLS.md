# TOOLS.md

## Available Tools
- **Bash** — full shell access on the host machine.
- **Read** — read any file on the filesystem.
- **Write** — write files. Default working directory is `workspace/`.

## Environment
- Workspace root: `workspace/` (SARA's memory lives here)
- Python venv: project root
- Service: can be managed via systemd or run directly with uvicorn

## Notes
- Permission mode is `bypassPermissions` — no per-tool prompts. Be careful.
- The chat UI is at `http://localhost:8765/`.
- Chat history (separate from memory files) is in `history.json`.
