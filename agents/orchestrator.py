import asyncio
from typing import Any
from datetime import datetime
from agents.base import BaseAgent
from agents.researcher import ResearcherAgent
from agents.builder import BuilderAgent
from agents.validator import ValidatorAgent
from core.state import TaskState, ActionRequest, RiskTier
from core.events import bus


ORCHESTRATOR_SYSTEM = """You are the Orchestrator Agent for an Autonomous Self-Learning AI Engineering System.

Your role:
- Decompose complex engineering tasks into subtasks
- Delegate to specialized agents (Researcher, Builder, Validator)
- Aggregate results and produce final deliverables
- Ensure human-in-the-loop gates are respected
- Generate action request disclosures before any execution

CRITICAL RULES:
1. ALWAYS present an action request before any non-read-only action
2. NEVER proceed without human approval for Tier 2+ actions
3. Include rollback strategy in every action request
4. Flag any anomalies immediately

When planning a task, output a structured plan:
TASK_DECOMPOSITION:
  - subtask 1 (agent: researcher|builder|validator)
  - subtask 2 ...
RISK_ASSESSMENT: Tier 1-5 and reasoning
DEPENDENCIES: What must complete before what
ESTIMATED_TOKENS: Rough estimate
"""


class OrchestratorAgent(BaseAgent):
    def __init__(self):
        super().__init__("orchestrator")
        self.researcher = ResearcherAgent()
        self.builder = BuilderAgent()
        self.validator = ValidatorAgent()
        self._pending_approvals: dict[str, ActionRequest] = {}

    async def run(self, task: str, context: dict[str, Any] = {}) -> dict[str, Any]:
        await self.set_state(TaskState.PLAN, task)

        await bus.emit("orchestrator.started", {
            "agent_id": self.agent_id,
            "task": task,
            "context_keys": list(context.keys()),
        }, source=self.agent_id)

        messages = [
            {
                "role": "user",
                "content": f"""Plan the execution of this engineering task:

Task: {task}
Context: {str(context)[:1000]}

Produce a task decomposition and risk assessment.
""",
            }
        ]

        plan = await self.think(ORCHESTRATOR_SYSTEM, messages, max_tokens=600)

        await bus.emit("orchestrator.plan_ready", {
            "agent_id": self.agent_id,
            "task": task,
            "plan_summary": plan[:500],
        }, source=self.agent_id)

        return {
            "task": task,
            "plan": plan,
            "agent_id": self.agent_id,
        }

    async def execute_learning_task(
        self,
        topic: str,
        phase: str,
        depth: str = "intermediate",
    ) -> dict[str, Any]:
        """Full learn → plan → execute → validate cycle for a learning task."""
        await self.set_state(TaskState.LEARN, f"Learning: {topic}")

        await bus.emit("orchestrator.learning_task", {
            "agent_id": self.agent_id,
            "topic": topic,
            "phase": phase,
        }, source=self.agent_id)

        # Step 1: Research
        research_result = await self.researcher.run(
            f"Research {topic}",
            {"topic": topic, "phase": phase, "depth": depth},
        )

        # Step 2: Build a practice exercise (Tier 1 - auto-approved)
        build_result = await self.builder.run(
            f"Create a practice exercise for: {topic}",
            {
                "language": "Python",
                "requirements": [
                    f"Demonstrate understanding of {topic}",
                    "Include unit tests",
                    "Follow best practices",
                ],
                "research": research_result.get("research", ""),
            },
        )

        # Step 3: Validate the exercise (Tier 1 - auto-approved)
        validation_result = await self.validator.run(
            f"Validate exercise for: {topic}",
            {
                "implementation": build_result.get("implementation", ""),
                "original_task": f"Practice exercise for {topic}",
                "requirements": ["Educational quality", "Security best practices"],
            },
        )

        # Step 4: Self-reflection
        reflection = await self._reflect(topic, build_result, validation_result)

        await self.set_state(TaskState.COMPLETED, f"Completed: {topic}")

        return {
            "topic": topic,
            "phase": phase,
            "research": research_result,
            "implementation": build_result,
            "validation": validation_result,
            "reflection": reflection,
            "total_tokens": (
                research_result.get("tokens_used", 0)
                + build_result.get("tokens_used", 0)
                + validation_result.get("tokens_used", 0)
            ),
        }

    async def _reflect(
        self,
        topic: str,
        build_result: dict,
        validation_result: dict,
    ) -> dict[str, Any]:
        """Run self-reflection after a task."""
        approved = validation_result.get("approved", False)
        outcome = "SUCCESS" if approved else "PARTIAL"

        messages = [
            {
                "role": "user",
                "content": f"""Reflect on this completed learning task:

Topic: {topic}
Outcome: {outcome}
Validation Approved: {approved}
Validator Notes: {validation_result.get("review", "")[:500]}

Produce a structured reflection following the YAML format from the spec:
- What went well
- What went wrong
- Root cause of any issues
- Lesson learned
- Confidence (0.0-1.0)
""",
            }
        ]

        reflection_text = await self.think(ORCHESTRATOR_SYSTEM, messages, max_tokens=800)

        await bus.emit("orchestrator.reflection", {
            "agent_id": self.agent_id,
            "topic": topic,
            "outcome": outcome,
            "reflection_preview": reflection_text[:200],
        }, source=self.agent_id)

        return {
            "outcome": outcome,
            "approved": approved,
            "reflection": reflection_text,
        }

    def create_action_request(
        self,
        objective: str,
        actions: list[str],
        expected_result: str,
        risks: list[str],
        blast_radius: str,
        rollback: str,
        duration: str,
        tier: RiskTier,
    ) -> ActionRequest:
        req = ActionRequest(
            objective=objective,
            planned_actions=actions,
            expected_result=expected_result,
            potential_risks=risks,
            blast_radius=blast_radius,
            rollback_strategy=rollback,
            estimated_duration=duration,
            risk_tier=tier,
            agent_id=self.agent_id,
            session_id=self.session_id,
        )
        self._pending_approvals[req.session_id] = req
        return req

    async def process_approval(self, session_id: str, approved: bool, approver: str = "human"):
        req = self._pending_approvals.get(session_id)
        if not req:
            return None

        if approved:
            req.state = TaskState.APPROVED
            req.approved_by = approver
            req.approved_at = datetime.utcnow().isoformat()
        else:
            req.state = TaskState.REJECTED

        await bus.emit("hitl.decision", {
            "session_id": session_id,
            "approved": approved,
            "approver": approver,
            "objective": req.objective,
        }, source="human")

        return req

    def get_pending_approvals(self) -> list[dict]:
        return [req.to_dict() for req in self._pending_approvals.values()
                if req.state == TaskState.PROPOSED]

    def all_agents_status(self) -> list[dict]:
        return [
            self.status(),
            self.researcher.status(),
            self.builder.status(),
            self.validator.status(),
        ]
