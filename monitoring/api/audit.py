from fastapi import APIRouter, Query
from sqlalchemy import select, desc
from database import AsyncSessionLocal, AuditLog, AgentActivity, KnowledgeEntry, Reflection

router = APIRouter(prefix="/api/audit", tags=["audit"])


@router.get("/logs")
async def get_audit_logs(limit: int = Query(50, le=200)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AuditLog).order_by(desc(AuditLog.timestamp)).limit(limit)
        )
        logs = result.scalars().all()

    return {
        "logs": [
            {
                "id": log.id,
                "timestamp": log.timestamp.isoformat(),
                "event_type": log.event_type,
                "agent_id": log.agent_id,
                "action_type": log.action_type,
                "action_detail": log.action_detail[:200],
                "risk_tier": log.risk_tier,
                "status": log.status,
                "approved_by": log.approved_by,
                "duration_ms": log.duration_ms,
            }
            for log in logs
        ]
    }


@router.get("/activity")
async def get_agent_activity(limit: int = Query(50, le=200)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(AgentActivity).order_by(desc(AgentActivity.timestamp)).limit(limit)
        )
        activities = result.scalars().all()

    return {
        "activity": [
            {
                "id": a.id,
                "timestamp": a.timestamp.isoformat(),
                "agent_id": a.agent_id,
                "agent_type": a.agent_type,
                "state": a.state,
                "task": a.task[:100],
                "tokens_used": a.tokens_used,
                "cost_usd": a.cost_usd,
            }
            for a in activities
        ]
    }


@router.get("/knowledge")
async def get_knowledge(limit: int = Query(20, le=100)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(KnowledgeEntry).order_by(desc(KnowledgeEntry.created_at)).limit(limit)
        )
        entries = result.scalars().all()

    return {
        "entries": [
            {
                "id": e.id,
                "category": e.category,
                "topic": e.topic,
                "content": e.content[:300],
                "confidence": e.confidence,
                "tags": e.tags,
                "created_at": e.created_at.isoformat(),
            }
            for e in entries
        ]
    }


@router.get("/reflections")
async def get_reflections(limit: int = Query(20, le=100)):
    async with AsyncSessionLocal() as session:
        result = await session.execute(
            select(Reflection).order_by(desc(Reflection.timestamp)).limit(limit)
        )
        reflections = result.scalars().all()

    return {
        "reflections": [
            {
                "id": r.id,
                "task": r.task[:100],
                "outcome": r.outcome,
                "confidence": r.confidence,
                "lesson_learned": r.lesson_learned[:300],
                "timestamp": r.timestamp.isoformat(),
            }
            for r in reflections
        ]
    }


@router.get("/stats")
async def get_stats():
    from memory.manager import memory
    stats = await memory.full_stats()
    return stats
