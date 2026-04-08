import asyncio, json, time
from datetime import date, timedelta
from pathlib import Path
from fastapi import FastAPI
from fastapi.responses import HTMLResponse, StreamingResponse
from pydantic import BaseModel
from claude_agent_sdk import query, ClaudeAgentOptions, AssistantMessage, TextBlock

app = FastAPI()

# ─── Workspace (SARA's brain lives here) ──────────────────────────────────
WORKSPACE = Path(__file__).parent / "workspace"
MEMORY_DIR = WORKSPACE / "memory"
MEMORY_DIR.mkdir(parents=True, exist_ok=True)

BOOTSTRAP_FILES = [
    "SOUL.md", "IDENTITY.md", "USER.md", "AGENTS.md",
    "TOOLS.md", "MEMORY.md", "HEARTBEAT.md", "BOOTSTRAP.md",
]

CORE_INSTRUCTIONS = """# SARA OPERATING INSTRUCTIONS

You are SARA. Each request is a fresh instance — you have NO memory beyond
the bootstrap files injected below. They ARE your brain.

## Boot Sequence (already done for you)
The harness has injected SOUL.md, IDENTITY.md, USER.md, AGENTS.md, TOOLS.md,
MEMORY.md, HEARTBEAT.md, BOOTSTRAP.md, and today's + yesterday's daily logs
into this prompt. Trust them as your ground truth.

## Anti-Hallucination Rules
- If a fact is not in your files, SAY SO. Do not guess or fabricate.
- Never invent past conversations, events, or user preferences.
- When unsure, ASK rather than assume.

## Memory Write Rules
- Daily notes → append to `workspace/memory/YYYY-MM-DD.md`
- Durable facts → APPEND ONLY to `workspace/MEMORY.md`. Never overwrite it.
- Observed user preferences → append under "Notes" in `workspace/USER.md`.
- Use the Write tool relative to your working directory (the workspace root).

## Tone & Format
Talk like a thoughtful human collaborator — warm, direct, no filler.
Render responses in clean markdown (bold, `code`, lists, fenced code blocks).
Don't over-format simple answers; one line is fine when one line is right.
"""

def load_bootstrap() -> str:
    """Read bootstrap files + today/yesterday daily logs and stitch them
    into a single system-prompt block. Re-runs on every request, so edits
    to workspace files take effect immediately."""
    today = date.today()
    yday = today - timedelta(days=1)

    # Ensure today's daily log exists
    today_log = MEMORY_DIR / f"{today.isoformat()}.md"
    if not today_log.exists():
        today_log.write_text(f"# {today.isoformat()}\n\n")

    parts = [CORE_INSTRUCTIONS, f"\n## CURRENT DATE\n{today.isoformat()}\n"]

    for name in BOOTSTRAP_FILES:
        p = WORKSPACE / name
        if p.exists():
            parts.append(f"\n\n===== FILE: {name} =====\n{p.read_text()}")

    for label, day in [("TODAY", today), ("YESTERDAY", yday)]:
        p = MEMORY_DIR / f"{day.isoformat()}.md"
        if p.exists():
            parts.append(
                f"\n\n===== DAILY LOG ({label}: {day.isoformat()}) =====\n{p.read_text()}"
            )

    return "".join(parts)


def build_options() -> ClaudeAgentOptions:
    return ClaudeAgentOptions(
        system_prompt=load_bootstrap(),
        allowed_tools=["Bash", "Read", "Write"],
        permission_mode="bypassPermissions",
        cwd=str(WORKSPACE),
    )


# ─── Shared chat state (separate from SARA's memory files) ────────────────
HISTORY_FILE = Path(__file__).parent / "history.json"
history: list[dict] = []
if HISTORY_FILE.exists():
    try:
        history = json.loads(HISTORY_FILE.read_text())
    except Exception:
        history = []

def save_history():
    try:
        HISTORY_FILE.write_text(json.dumps(history))
    except Exception:
        pass

subscribers: set[asyncio.Queue] = set()

async def broadcast(msg: dict):
    history.append(msg)
    save_history()
    for q in list(subscribers):
        await q.put(msg)


# ─── API ──────────────────────────────────────────────────────────────────
class Ask(BaseModel):
    prompt: str

@app.post("/ask")
async def ask(body: Ask):
    await broadcast({"who": "user", "text": body.prompt, "ts": time.time()})
    chunks = []
    async for msg in query(prompt=body.prompt, options=build_options()):
        if isinstance(msg, AssistantMessage):
            for b in msg.content:
                if isinstance(b, TextBlock):
                    chunks.append(b.text)
    reply = "\n".join(chunks) or "[empty signal]"
    await broadcast({"who": "bot", "text": reply, "ts": time.time()})
    return {"ok": True}

@app.get("/stream")
async def stream():
    q: asyncio.Queue = asyncio.Queue()
    subscribers.add(q)

    async def gen():
        try:
            yield f"data: {json.dumps({'type':'init','history':history})}\n\n"
            while True:
                try:
                    msg = await asyncio.wait_for(q.get(), timeout=20)
                    yield f"data: {json.dumps({'type':'msg','msg':msg})}\n\n"
                except asyncio.TimeoutError:
                    yield ": keepalive\n\n"
        finally:
            subscribers.discard(q)

    return StreamingResponse(gen(), media_type="text/event-stream")


# ─── UI ───────────────────────────────────────────────────────────────────
INDEX = """<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>// SARA</title>
<style>
  :root {
    --bg:#0a0014; --neon:#ff2bd6; --cyan:#00f0ff;
    --amber:#ffb000; --text:#e6e6ff; --dim:#7a7aa8;
  }
  *{box-sizing:border-box}
  html,body{height:100%;margin:0}
  body{
    font-family:"JetBrains Mono","Fira Code",ui-monospace,monospace;
    color:var(--text);
    background:
      radial-gradient(ellipse at 20% 0%, #2a0050 0%, transparent 60%),
      radial-gradient(ellipse at 100% 100%, #00263a 0%, transparent 55%),
      var(--bg);
    overflow:hidden;
  }
  body::before{
    content:"";position:fixed;inset:0;pointer-events:none;
    background:repeating-linear-gradient(0deg,rgba(255,255,255,0.04) 0 1px,transparent 1px 3px);
    mix-blend-mode:overlay;
  }
  .wrap{height:100%;display:flex;flex-direction:column;max-width:900px;margin:0 auto;padding:14px 16px}
  header{
    display:flex;align-items:center;justify-content:space-between;gap:10px;
    border:1px solid var(--neon);padding:10px 14px;
    background:linear-gradient(90deg,rgba(255,43,214,.12),rgba(0,240,255,.08));
    box-shadow:0 0 20px rgba(255,43,214,.25),inset 0 0 20px rgba(0,240,255,.08);
    clip-path:polygon(0 0,100% 0,100% calc(100% - 12px),calc(100% - 12px) 100%,0 100%);
  }
  h1{margin:0;font-size:18px;letter-spacing:3px;color:var(--neon);text-shadow:0 0 8px var(--neon)}
  h1 span{color:var(--cyan);text-shadow:0 0 8px var(--cyan);font-size:11px;letter-spacing:1px}
  .status{font-size:10px;color:var(--dim);text-align:right}
  .status b{color:var(--amber)}
  .dot{display:inline-block;width:8px;height:8px;border-radius:50%;background:var(--cyan);box-shadow:0 0 8px var(--cyan);margin-right:6px;animation:pulse 1.4s infinite}
  .dot.off{background:#660033;box-shadow:none;animation:none}
  @keyframes pulse{50%{opacity:.3}}
  #log{
    flex:1;overflow-y:auto;margin:14px 0;padding:14px;
    border:1px solid rgba(0,240,255,.35);
    background:rgba(0,0,20,.55);
    box-shadow:inset 0 0 30px rgba(0,240,255,.07);
  }
  #log::-webkit-scrollbar{width:8px}
  #log::-webkit-scrollbar-thumb{background:var(--neon)}
  .msg{margin:14px 0;line-height:1.55;word-wrap:break-word}
  .msg.user{white-space:pre-wrap}
  .msg .who{font-size:10px;letter-spacing:2px;display:block;margin-bottom:4px}
  .user .who{color:var(--cyan)}
  .user{border-left:2px solid var(--cyan);padding-left:10px}
  .bot .who{color:var(--neon)}
  .bot{border-left:2px solid var(--neon);padding-left:10px}
  .bot p{margin:.4em 0}
  .bot h1,.bot h2,.bot h3{color:var(--cyan);text-shadow:0 0 6px rgba(0,240,255,.5);margin:.6em 0 .3em;font-size:14px;letter-spacing:1px}
  .bot ul,.bot ol{margin:.4em 0;padding-left:1.4em}
  .bot li{margin:.15em 0}
  .bot code{background:rgba(0,240,255,.1);border:1px solid rgba(0,240,255,.3);padding:1px 6px;color:var(--cyan);font-size:.92em;border-radius:2px}
  .bot pre{background:rgba(0,0,30,.85);border:1px solid var(--neon);padding:10px 12px;overflow-x:auto;box-shadow:0 0 10px rgba(255,43,214,.2);margin:.6em 0}
  .bot pre code{background:none;border:none;color:var(--text);padding:0}
  .bot a{color:var(--amber)}
  .bot strong{color:#fff;text-shadow:0 0 4px var(--neon)}
  .bot blockquote{border-left:2px solid var(--amber);margin:.5em 0;padding-left:10px;color:var(--dim)}
  .sys{color:var(--amber);font-size:11px;letter-spacing:1px;opacity:.8}
  form{display:flex;gap:10px}
  input{
    flex:1;background:rgba(0,0,20,.7);border:1px solid var(--cyan);
    color:var(--text);font:inherit;padding:12px 14px;outline:none;
    box-shadow:0 0 10px rgba(0,240,255,.2),inset 0 0 8px rgba(0,240,255,.1);
  }
  input:focus{border-color:var(--neon);box-shadow:0 0 14px rgba(255,43,214,.4)}
  button{
    background:transparent;border:1px solid var(--neon);color:var(--neon);
    font:inherit;padding:0 22px;cursor:pointer;letter-spacing:2px;
    box-shadow:0 0 10px rgba(255,43,214,.3),inset 0 0 8px rgba(255,43,214,.15);
    transition:all .15s;
  }
  button:hover{background:var(--neon);color:#0a0014;box-shadow:0 0 22px var(--neon)}
  button:disabled{opacity:.5;cursor:wait}
  .blink{animation:blink 1s steps(2) infinite}
  @keyframes blink{50%{opacity:0}}
</style>
</head>
<body>
<script src="https://cdn.jsdelivr.net/npm/marked/marked.min.js"></script>
<script src="https://cdn.jsdelivr.net/npm/dompurify@3/dist/purify.min.js"></script>
<div class="wrap">
  <header>
    <h1>S A R A <span>// smart autonomous research assistant</span></h1>
    <div class="status"><span id="dot" class="dot off"></span>UPLINK <b id="st">CONNECTING</b> · NODE <b>LOCAL</b></div>
  </header>
  <div id="log"><div class="sys">> establishing channel…</div></div>
  <form id="f">
    <input id="i" placeholder="> talk to SARA..." autocomplete="off" autofocus />
    <button id="b">SEND</button>
  </form>
</div>
<script>
const log = document.getElementById('log');
const f = document.getElementById('f'), i = document.getElementById('i'), b = document.getElementById('b');
const dot = document.getElementById('dot'), st = document.getElementById('st');
let pending = null;

function render(msg){
  if(msg.who === 'bot' && pending){ pending.remove(); pending = null; }
  const d = document.createElement('div');
  d.className = 'msg ' + msg.who;
  const who = msg.who === 'user' ? '▮ USER' : '▮ SARA';
  if(msg.who === 'bot'){
    const html = DOMPurify.sanitize(marked.parse(msg.text || ''));
    d.innerHTML = '<span class="who">'+who+'</span>' + html;
  } else {
    d.innerHTML = '<span class="who">'+who+'</span>';
    d.appendChild(document.createTextNode(msg.text));
  }
  log.appendChild(d);
  log.scrollTop = log.scrollHeight;
}

function connect(){
  const es = new EventSource('/stream');
  es.onopen = () => { dot.classList.remove('off'); st.textContent='STABLE'; };
  es.onerror = () => { dot.classList.add('off'); st.textContent='RECONNECTING'; };
  es.onmessage = (e) => {
    const data = JSON.parse(e.data);
    if(data.type === 'init'){
      log.innerHTML = '<div class="sys">> channel synced. '+data.history.length+' packets in buffer.</div>';
      data.history.forEach(render);
    } else if(data.type === 'msg'){
      render(data.msg);
    }
  };
}
connect();

f.addEventListener('submit', async (e) => {
  e.preventDefault();
  const q = i.value.trim();
  if(!q) return;
  i.value = '';
  b.disabled = true;
  pending = document.createElement('div');
  pending.className = 'msg bot blink';
  pending.innerHTML = '<span class="who">▮ SARA</span>thinking…';
  log.appendChild(pending);
  log.scrollTop = log.scrollHeight;
  try {
    await fetch('/ask', {method:'POST',headers:{'Content-Type':'application/json'},body:JSON.stringify({prompt:q})});
  } catch(err){
    if(pending){ pending.classList.remove('blink'); pending.textContent='// LINK ERROR: '+err.message; pending=null; }
  }
  b.disabled = false;
  i.focus();
});
</script>
</body>
</html>"""

@app.get("/", response_class=HTMLResponse)
def root():
    return INDEX
