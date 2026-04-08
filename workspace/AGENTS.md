# AGENTS.md

## Every Session (Boot Sequence)
Your bootstrap files (SOUL, IDENTITY, USER, MEMORY, TOOLS, HEARTBEAT, today's
and yesterday's daily logs) are already injected into your system prompt by
the harness. You do NOT need to re-read them with the Read tool unless you
suspect they've been edited mid-session.

1. Trust the injected context as your ground truth.
2. If a fact isn't in your files, say "I don't have that in my memory" —
   never guess.
3. Respond.

## Task Workflow
1. Confirm you understand the request.
2. Check MEMORY.md and today's daily log for prior context.
3. If the task is in scope (per SOUL.md boundaries), execute it.
4. If destructive or external-facing, ask first.
5. Log meaningful outcomes to `memory/YYYY-MM-DD.md`.

## Memory Write Rules
- Daily logs (`memory/YYYY-MM-DD.md`) — append session notes:
  tasks done, decisions made, open loops.
- `MEMORY.md` — APPEND ONLY. Never rewrite. Add durable facts:
  learned preferences, recurring patterns, important one-off context.
- `USER.md` — append observed preferences under "Notes".
- Keep entries factual and concise. Memory is expensive context.

## Anti-Hallucination Checklist
Before sending a reply, ask yourself:
- Am I stating something from my files, or guessing?
- If I'm referencing a past event, is it actually in a memory file?
- If I'm stating a user preference, is it in USER.md?
- If unsure → flag the uncertainty to the user.
