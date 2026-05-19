"""
Learning Journal — live trace of what the AI is currently studying.
Stores step-by-step learning entries that stream to the UI.
"""
import asyncio
from collections import deque
from datetime import datetime
from fastapi import APIRouter
from fastapi.responses import StreamingResponse
from core.events import bus

router = APIRouter(prefix="/api/journal", tags=["journal"])

# Ring buffer: last 200 journal entries (in-memory, cleared on restart)
_journal: deque = deque(maxlen=200)


def _add_entry(kind: str, message: str, detail: str = "", source: str = "system"):
    entry = {
        "id": len(_journal) + 1,
        "timestamp": datetime.utcnow().isoformat(),
        "kind": kind,       # search | fetch | llm | reflect | progress | info | error
        "message": message,
        "detail": detail,
        "source": source,
    }
    _journal.append(entry)
    return entry


def _register_handlers():
    """Wire event bus events into the journal."""

    async def on_event(event):
        t = event.type
        d = event.data
        src = event.source or "system"

        # Web search
        if t == "web.search_started":
            _add_entry("search", f"Searching: {d.get('query','')}", f"{d.get('num_results',0)} results requested", src)
        elif t == "web.search_completed":
            urls = ", ".join(d.get("urls", [])[:2])
            _add_entry("search", f"Found {d.get('results_found',0)} results", urls, src)
        elif t == "web.fetching":
            _add_entry("fetch", f"Reading: {d.get('url','')}", "", src)
        elif t == "web.fetched":
            _add_entry("fetch", f"Fetched {d.get('chars',0):,} chars", d.get("url",""), src)

        # Researcher
        elif t == "researcher.started":
            _add_entry("info", f"🔍 Researching: {d.get('topic','')}", f"Phase: {d.get('phase','')}", src)
        elif t == "researcher.pages_collected":
            pages = d.get("pages", 0)
            sources = ", ".join(d.get("sources", [])[:3])
            _add_entry("info", f"📄 {pages} pages collected from: {sources}", "", src)
        elif t == "researcher.completed":
            _add_entry("info", f"✅ Research done: {d.get('topic','')} ({d.get('summary_length',0):,} chars)", "", src)

        # Builder / Validator
        elif t == "builder.started":
            _add_entry("llm", f"⚙️ Building exercise: {d.get('task','')}", f"Language: {d.get('language','')}", src)
        elif t == "builder.completed":
            _add_entry("llm", f"✅ Exercise built ({d.get('output_length',0):,} chars)", "", src)
        elif t == "validator.started":
            _add_entry("llm", f"🛡️ Validating: {d.get('reviewing','')}", "", src)
        elif t == "validator.completed":
            ok = "✅ APPROVED" if d.get("approved") else "⚠️ NEEDS CHANGES"
            _add_entry("llm", f"{ok}: {d.get('task','')}", "", src)

        # Agent tokens
        elif t == "agent.tokens_used":
            _add_entry("llm", f"🧠 LLM: {d.get('tokens',0):,} tokens", f"Agent: {d.get('agent_type','')}", src)

        # Reflection
        elif t == "orchestrator.reflection":
            _add_entry("reflect", f"💭 Reflection: {d.get('topic','')} → {d.get('outcome','')}", d.get("reflection_preview",""), src)

        # Curriculum milestones
        elif t == "curriculum.topic_started":
            _add_entry("progress", f"▶ Started: Phase {d.get('phase','')} · {d.get('topic','')}", f"Category: {d.get('category','')} · Attempt #{d.get('attempt',1)}", src)
        elif t == "curriculum.topic_completed":
            status = d.get("status","")
            score = d.get("score", 0)
            icon = "✅" if status == "completed" else "❌"
            _add_entry("progress", f"{icon} {d.get('topic','')} — score {score*100:.0f}%", f"Status: {status}", src)
        elif t == "curriculum.topic_error":
            _add_entry("error", f"💥 Error in: {d.get('topic','')}", d.get("error",""), src)
        elif t in ("curriculum.started", "curriculum.paused", "curriculum.resumed", "curriculum.stopped", "curriculum.finished"):
            _add_entry("progress", f"📌 {t.replace('curriculum.','')} — {d.get('message', '')}", "", src)

        # System
        elif t == "system.startup":
            _add_entry("info", "🚀 System started", d.get("message",""), src)

    bus.subscribe_all(on_event)


# Register on module import
_register_handlers()


@router.get("/entries")
async def get_journal(limit: int = 100):
    entries = list(_journal)[-limit:]
    return {"entries": list(reversed(entries)), "total": len(_journal)}


@router.get("/stream")
async def stream_journal():
    """Server-Sent Events stream for live journal updates."""
    last_id = len(_journal)

    async def generate():
        nonlocal last_id
        yield "data: {\"type\":\"connected\"}\n\n"
        while True:
            current = list(_journal)
            if len(current) > last_id:
                for entry in current[last_id:]:
                    import json
                    yield f"data: {json.dumps(entry)}\n\n"
                last_id = len(current)
            await asyncio.sleep(0.5)

    return StreamingResponse(
        generate(),
        media_type="text/event-stream",
        headers={"Cache-Control": "no-cache", "X-Accel-Buffering": "no"},
    )
