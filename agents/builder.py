from typing import Any
from agents.base import BaseAgent
from core.state import TaskState
from core.events import bus


BUILDER_SYSTEM = """You are the Builder Agent for an Autonomous Self-Learning AI Engineering System.

Your role:
- Generate production-quality code, configurations, and infrastructure definitions
- Follow SOLID principles, design patterns, and language idioms
- Write secure code: no hardcoded secrets, no SQL injection, no XSS
- Include proper error handling, logging, and observability
- Generate comprehensive tests alongside implementations
- Document architectural decisions

NEVER:
- Generate code that bypasses security controls
- Use hardcoded credentials
- Generate destructive commands without explicit annotation
- Create backdoors or hidden processes

Output format — always structured:
- IMPLEMENTATION_PLAN: Steps to complete the task
- CODE: The actual implementation (well-commented, typed)
- TESTS: Unit and integration tests
- SECURITY_NOTES: Security considerations
- DEPLOYMENT_NOTES: How to deploy/run
- ROLLBACK: How to undo this change
"""


class BuilderAgent(BaseAgent):
    def __init__(self):
        super().__init__("builder")

    async def run(self, task: str, context: dict[str, Any] = {}) -> dict[str, Any]:
        await self.set_state(TaskState.PLAN, task)

        language = context.get("language", "Python")
        requirements = context.get("requirements", [])
        research_context = context.get("research", "")

        await bus.emit("builder.started", {
            "agent_id": self.agent_id,
            "task": task,
            "language": language,
        }, source=self.agent_id)

        await self.set_state(TaskState.EXECUTING, task)

        messages = [
            {
                "role": "user",
                "content": f"""Build the following for an AI engineering system:

Task: {task}
Language/Tech: {language}
Requirements:
{chr(10).join(f"- {r}" for r in requirements) if requirements else "- Follow best practices"}

Research Context:
{research_context[:3000] if research_context else "Not provided"}

Generate a complete, production-ready implementation.
""",
            }
        ]

        result = await self.think(BUILDER_SYSTEM, messages, max_tokens=600)

        await self.set_state(TaskState.COMPLETED)
        await bus.emit("builder.completed", {
            "agent_id": self.agent_id,
            "task": task,
            "output_length": len(result),
        }, source=self.agent_id)

        return {
            "task": task,
            "implementation": result,
            "agent_id": self.agent_id,
            "tokens_used": self.total_tokens,
        }
