from fastapi import APIRouter
from core.events import bus

router = APIRouter(prefix="/api/agents", tags=["agents"])

# Shared reference set by main.py after orchestrator is created
_orchestrator = None


def set_orchestrator(orch):
    global _orchestrator
    _orchestrator = orch


@router.get("/status")
async def get_agents_status():
    if _orchestrator is None:
        return {"agents": [], "error": "Orchestrator not initialized"}
    return {"agents": _orchestrator.all_agents_status()}


@router.get("/pending-approvals")
async def get_pending_approvals():
    if _orchestrator is None:
        return {"approvals": []}
    return {"approvals": _orchestrator.get_pending_approvals()}


@router.post("/approve/{session_id}")
async def approve_action(session_id: str, approver: str = "human-operator"):
    if _orchestrator is None:
        return {"error": "Orchestrator not initialized"}
    req = await _orchestrator.process_approval(session_id, True, approver)
    if req:
        return {"status": "approved", "session_id": session_id}
    return {"error": "Action request not found"}


@router.post("/reject/{session_id}")
async def reject_action(session_id: str):
    if _orchestrator is None:
        return {"error": "Orchestrator not initialized"}
    req = await _orchestrator.process_approval(session_id, False)
    if req:
        return {"status": "rejected", "session_id": session_id}
    return {"error": "Action request not found"}


@router.get("/events")
async def get_recent_events(n: int = 50, event_type: str | None = None):
    return {"events": bus.get_recent(n, event_type)}
