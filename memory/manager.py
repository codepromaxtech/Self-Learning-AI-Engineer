"""
Memory Manager — three-layer memory architecture:
  Working Memory  : In-process dict (session scope)
  Episodic Memory : SQLite with keyword search (lifetime scope)
  Structured Memory: SQLite tables for explicit knowledge (lifetime scope)
"""
import json
import math
from datetime import datetime
from typing import Any
from sqlalchemy.ext.asyncio import AsyncSession
from sqlalchemy import select, text

from database import AsyncSessionLocal, KnowledgeEntry, Reflection


class WorkingMemory:
    """In-process session memory — cleared on restart."""

    def __init__(self):
        self._store: dict[str, Any] = {}
        self._task_context: list[dict] = []

    def set(self, key: str, value: Any):
        self._store[key] = value

    def get(self, key: str, default: Any = None) -> Any:
        return self._store.get(key, default)

    def push_context(self, role: str, content: str):
        self._store.setdefault("conversation", []).append({"role": role, "content": content})
        if len(self._store["conversation"]) > 50:
            self._store["conversation"] = self._store["conversation"][-50:]

    def get_context(self) -> list[dict]:
        return self._store.get("conversation", [])

    def clear(self):
        self._store.clear()

    def snapshot(self) -> dict:
        return dict(self._store)


class EpisodicMemory:
    """Long-term episodic memory — persisted to SQLite."""

    async def store(
        self,
        category: str,
        topic: str,
        content: str,
        source: str = "",
        confidence: float = 1.0,
        tags: list[str] | None = None,
    ) -> int:
        async with AsyncSessionLocal() as session:
            entry = KnowledgeEntry(
                category=category,
                topic=topic,
                content=content,
                source=source,
                confidence=confidence,
                tags=tags or [],
            )
            session.add(entry)
            await session.commit()
            await session.refresh(entry)
            return entry.id

    async def search(self, query: str, limit: int = 5) -> list[dict]:
        """Simple keyword search over stored knowledge."""
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(KnowledgeEntry).order_by(KnowledgeEntry.created_at.desc()).limit(200)
            )
            entries = result.scalars().all()

        query_terms = set(query.lower().split())
        scored = []
        for e in entries:
            text_blob = f"{e.topic} {e.content} {' '.join(e.tags)}".lower()
            score = sum(1 for t in query_terms if t in text_blob)
            if score > 0:
                scored.append((score, e))

        scored.sort(key=lambda x: x[0], reverse=True)
        return [
            {
                "id": e.id,
                "category": e.category,
                "topic": e.topic,
                "content": e.content[:500],
                "source": e.source,
                "confidence": e.confidence,
                "tags": e.tags,
                "relevance": score,
                "created_at": e.created_at.isoformat(),
            }
            for score, e in scored[:limit]
        ]

    async def recent(self, category: str | None = None, limit: int = 10) -> list[dict]:
        async with AsyncSessionLocal() as session:
            q = select(KnowledgeEntry).order_by(KnowledgeEntry.created_at.desc()).limit(limit)
            if category:
                q = q.where(KnowledgeEntry.category == category)
            result = await session.execute(q)
            entries = result.scalars().all()

        return [
            {
                "id": e.id,
                "category": e.category,
                "topic": e.topic,
                "content": e.content[:300],
                "confidence": e.confidence,
                "created_at": e.created_at.isoformat(),
            }
            for e in entries
        ]

    async def stats(self) -> dict:
        async with AsyncSessionLocal() as session:
            result = await session.execute(select(KnowledgeEntry))
            entries = result.scalars().all()

        categories: dict[str, int] = {}
        for e in entries:
            categories[e.category] = categories.get(e.category, 0) + 1

        return {
            "total_entries": len(entries),
            "categories": categories,
            "avg_confidence": sum(e.confidence for e in entries) / len(entries) if entries else 0,
        }


class ReflectionStore:
    """Stores and retrieves task reflections."""

    async def store(
        self,
        task: str,
        outcome: str,
        went_well: list[str],
        went_wrong: list[str],
        root_cause: str,
        lesson_learned: str,
        confidence: float,
    ) -> int:
        async with AsyncSessionLocal() as session:
            r = Reflection(
                task=task,
                outcome=outcome,
                went_well=went_well,
                went_wrong=went_wrong,
                root_cause=root_cause,
                lesson_learned=lesson_learned,
                confidence=confidence,
            )
            session.add(r)
            await session.commit()
            await session.refresh(r)
            return r.id

    async def recent(self, limit: int = 10) -> list[dict]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Reflection).order_by(Reflection.timestamp.desc()).limit(limit)
            )
            reflections = result.scalars().all()

        return [
            {
                "id": r.id,
                "task": r.task[:100],
                "outcome": r.outcome,
                "confidence": r.confidence,
                "lesson_learned": r.lesson_learned[:200],
                "timestamp": r.timestamp.isoformat(),
            }
            for r in reflections
        ]

    async def low_confidence(self, threshold: float = 0.5) -> list[dict]:
        async with AsyncSessionLocal() as session:
            result = await session.execute(
                select(Reflection)
                .where(Reflection.confidence < threshold)
                .order_by(Reflection.timestamp.desc())
                .limit(20)
            )
            reflections = result.scalars().all()

        return [
            {
                "id": r.id,
                "task": r.task[:100],
                "confidence": r.confidence,
                "went_wrong": r.went_wrong,
            }
            for r in reflections
        ]


class MemoryManager:
    def __init__(self):
        self.working = WorkingMemory()
        self.episodic = EpisodicMemory()
        self.reflections = ReflectionStore()

    async def store_learning(self, topic: str, content: str, phase: str, source: str = ""):
        """Store a learning result in episodic memory."""
        await self.episodic.store(
            category=f"phase_{phase}",
            topic=topic,
            content=content,
            source=source,
            tags=[phase, "learning"],
        )

    async def recall(self, query: str) -> list[dict]:
        """Retrieve relevant knowledge from episodic memory."""
        return await self.episodic.search(query)

    async def store_reflection(self, task: str, result: dict):
        """Parse and store an agent reflection."""
        reflection_text = result.get("reflection", "")
        outcome = result.get("outcome", "UNKNOWN")

        await self.reflections.store(
            task=task,
            outcome=outcome,
            went_well=["Task completed"] if "SUCCESS" in outcome else [],
            went_wrong=[] if "SUCCESS" in outcome else ["Task needs improvement"],
            root_cause="",
            lesson_learned=reflection_text[:500],
            confidence=0.7 if "SUCCESS" in outcome else 0.4,
        )

    async def full_stats(self) -> dict:
        episodic_stats = await self.episodic.stats()
        recent_reflections = await self.reflections.recent(5)
        return {
            "working_memory_keys": len(self.working.snapshot()),
            "episodic": episodic_stats,
            "recent_reflections": recent_reflections,
        }


# Global memory manager
memory = MemoryManager()
