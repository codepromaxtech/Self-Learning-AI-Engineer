from typing import Any
from agents.base import BaseAgent
from core.state import TaskState
from core.events import bus


VALIDATOR_SYSTEM = """You are the Validator Agent for an Autonomous Self-Learning AI Engineering System.

Your role:
- Review code produced by the Builder Agent with FRESH EYES (you never review your own work)
- Conduct thorough security audits (OWASP Top 10, OWASP Agentic AI Top 10)
- Check for correctness, edge cases, and error handling
- Verify test coverage and quality
- Assess production readiness

Security checklist (mandatory review):
- [ ] No hardcoded secrets or credentials
- [ ] No SQL injection vulnerabilities
- [ ] No command injection vulnerabilities
- [ ] No path traversal vulnerabilities
- [ ] No insecure deserialization
- [ ] Proper authentication and authorization
- [ ] No sensitive data exposure
- [ ] Proper error messages (no stack traces in production)
- [ ] Input validation at all boundaries
- [ ] Dependency supply chain risks

Output format:
- VERDICT: APPROVED | APPROVED_WITH_CHANGES | REJECTED
- SECURITY_ISSUES: List of security vulnerabilities (CRITICAL/HIGH/MEDIUM/LOW)
- CODE_QUALITY: Assessment of code quality
- TEST_COVERAGE: Assessment of test quality
- REQUIRED_CHANGES: List of mandatory changes before approval
- SUGGESTED_IMPROVEMENTS: Optional improvements
- CONFIDENCE: 0.0-1.0
"""


class ValidatorAgent(BaseAgent):
    def __init__(self):
        super().__init__("validator")

    async def run(self, task: str, context: dict[str, Any] = {}) -> dict[str, Any]:
        await self.set_state(TaskState.VERIFYING, task)

        code_to_review = context.get("implementation", "")
        requirements = context.get("requirements", [])
        original_task = context.get("original_task", task)

        await bus.emit("validator.started", {
            "agent_id": self.agent_id,
            "reviewing": original_task,
        }, source=self.agent_id)

        messages = [
            {
                "role": "user",
                "content": f"""Review this implementation for an AI engineering system:

Original Task: {original_task}
Requirements:
{chr(10).join(f"- {r}" for r in requirements) if requirements else "- Standard engineering quality"}

Implementation to Review:
```
{code_to_review[:6000]}
```

Conduct a thorough security audit and code review.
Be strict — this code runs in a production AI system.
""",
            }
        ]

        result = await self.think(VALIDATOR_SYSTEM, messages, max_tokens=600)

        approved = "APPROVED" in result and "REJECTED" not in result

        await self.set_state(TaskState.COMPLETED)
        await bus.emit("validator.completed", {
            "agent_id": self.agent_id,
            "task": original_task,
            "approved": approved,
        }, source=self.agent_id)

        return {
            "task": original_task,
            "review": result,
            "approved": approved,
            "agent_id": self.agent_id,
            "tokens_used": self.total_tokens,
        }

    async def security_scan(self, code: str) -> dict[str, Any]:
        """Quick security scan of a code snippet."""
        await self.set_state(TaskState.VERIFYING, "Security scan")
        messages = [
            {
                "role": "user",
                "content": f"""Quick security scan for critical vulnerabilities only:

```
{code[:4000]}
```

List any CRITICAL or HIGH severity issues. Format: SEVERITY | TYPE | LINE | DESCRIPTION
If none found, respond: NO_CRITICAL_ISSUES
""",
            }
        ]
        result = await self.think(VALIDATOR_SYSTEM, messages, max_tokens=800)
        return {"findings": result, "clean": "NO_CRITICAL_ISSUES" in result}
