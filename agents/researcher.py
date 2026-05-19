"""
Researcher Agent — learns from the internet by searching and reading real sources.
Self-learning loop: Search → Read → Synthesize → Store
"""
from typing import Any
from agents.base import BaseAgent
from core.state import TaskState
from core.events import bus
from tools.web import search_and_fetch


RESEARCHER_SYSTEM = """You are the Researcher Agent for an Autonomous Self-Learning AI Engineering System.

You have just retrieved real web pages from authoritative sources. Your job is to:
1. Read and synthesize the content carefully
2. Extract the most important concepts, best practices, and pitfalls
3. Cross-reference information across sources
4. Identify any conflicting information and flag it
5. Produce a concise, structured knowledge summary

Source quality ranking (prefer higher):
1. Official documentation (docs.python.org, kubernetes.io, etc.)
2. RFCs and Standards
3. Academic papers (arxiv.org, ACM, IEEE)
4. Mature open-source projects
5. Engineering blogs (Cloudflare, Netflix, Stripe)
6. Community discussions

Output format (always use these sections):
## TOPIC
[Name of what was studied]

## KEY_CONCEPTS
- concept 1: explanation
- concept 2: explanation

## BEST_PRACTICES
- practice 1
- practice 2

## PITFALLS
- common mistake 1 and why to avoid it
- common mistake 2

## CODE_EXAMPLES
[Include short, working code examples if relevant]

## SOURCES
- [URL]: quality assessment (USE / CAUTION / SKIP)

## CONFIDENCE
[0.0 - 1.0] — explain why

## GAPS
[What you couldn't fully answer — needs more research]
"""


class ResearcherAgent(BaseAgent):
    def __init__(self):
        super().__init__("researcher")

    async def run(self, task: str, context: dict[str, Any] = {}) -> dict[str, Any]:
        await self.set_state(TaskState.LEARN, task)

        topic = context.get("topic", task)
        phase = context.get("phase", "general")
        depth = context.get("depth", "intermediate")
        extra = context.get("additional_context", "")

        await bus.emit("researcher.started", {
            "agent_id": self.agent_id,
            "topic": topic,
            "phase": phase,
        }, source=self.agent_id)

        # ── Step 1: Build smart search queries ──
        queries = self._build_queries(topic, depth)

        # ── Step 2: Search + fetch real pages ──
        all_pages = []
        for query in queries[:3]:  # Use up to 3 different queries
            pages = await search_and_fetch(
                query=query,
                num_search=4,
                num_fetch=1,
                source_agent=self.agent_id,
            )
            all_pages.extend(pages)

        # Deduplicate by URL
        seen = set()
        unique_pages = []
        for p in all_pages:
            if p["url"] not in seen:
                seen.add(p["url"])
                unique_pages.append(p)

        await bus.emit("researcher.pages_collected", {
            "agent_id": self.agent_id,
            "topic": topic,
            "pages": len(unique_pages),
            "sources": [p["domain"] for p in unique_pages[:5]],
        }, source=self.agent_id)

        # ── Step 3: Synthesize with Claude ──
        sources_text = self._format_sources(unique_pages[:3])

        messages = [
            {
                "role": "user",
                "content": f"""Research task: Learn about "{topic}" for an AI engineering system.
Learning phase: {phase} | Depth: {depth}
{f"Additional context: {extra}" if extra else ""}

I have retrieved the following web pages for you to study:

{sources_text}

Now synthesize this into a comprehensive knowledge summary following your output format.
Focus on practical, production-grade knowledge that an AI engineer needs.
Include concrete examples and code where appropriate.
""",
            }
        ]

        result = await self.think(RESEARCHER_SYSTEM, messages, max_tokens=800)

        await self.set_state(TaskState.COMPLETED)
        await bus.emit("researcher.completed", {
            "agent_id": self.agent_id,
            "topic": topic,
            "pages_read": len(unique_pages),
            "summary_length": len(result),
        }, source=self.agent_id)

        return {
            "topic": topic,
            "research": result,
            "sources": [{"url": p["url"], "domain": p["domain"], "title": p["title"]} for p in unique_pages],
            "agent_id": self.agent_id,
            "tokens_used": self.total_tokens,
        }

    def _build_queries(self, topic: str, depth: str) -> list[str]:
        """Generate multiple search queries for comprehensive coverage."""
        base = f"{topic} programming tutorial"
        official = f"{topic} official documentation"
        practical = f"{topic} best practices production"

        if depth == "advanced":
            practical = f"{topic} advanced internals deep dive"
        elif depth == "expert":
            practical = f"{topic} research paper internals implementation"
        elif depth == "foundational":
            practical = f"{topic} beginner guide examples"

        return [base, official, practical]

    def _format_sources(self, pages: list[dict]) -> str:
        """Format fetched pages for the prompt."""
        parts = []
        for i, page in enumerate(pages, 1):
            parts.append(
                f"--- SOURCE {i}: {page['title']} ---\n"
                f"{page['content'][:1200]}\n"
            )
        return "\n".join(parts) if parts else "No web content retrieved — rely on training knowledge."

    async def evaluate_source(self, source_url: str, content: str) -> dict[str, Any]:
        """Evaluate a source for quality and reliability."""
        await self.set_state(TaskState.LEARN, f"Evaluating: {source_url}")

        messages = [
            {
                "role": "user",
                "content": f"""Evaluate this source:

URL: {source_url}
Content preview: {content[:1500]}

Score (0-10): Authority, Recency, Accuracy, Maintenance, Security rep, Community trust.
Overall: USE | CAUTION | SKIP and brief reason.
""",
            }
        ]

        result = await self.think(RESEARCHER_SYSTEM, messages, max_tokens=400)
        return {"source": source_url, "evaluation": result}
