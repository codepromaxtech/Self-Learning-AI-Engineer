from enum import Enum
from dataclasses import dataclass, field
from datetime import datetime
from typing import Any
import uuid


class TaskState(str, Enum):
    IDLE = "IDLE"
    LEARN = "LEARN"
    PLAN = "PLAN"
    PROPOSED = "PROPOSED"
    WAITING_FOR_APPROVAL = "WAITING_FOR_APPROVAL"
    APPROVED = "APPROVED"
    REJECTED = "REJECTED"
    EXECUTING = "EXECUTING"
    VERIFYING = "VERIFYING"
    COMPLETED = "COMPLETED"
    FAILED = "FAILED"
    ROLLBACK = "ROLLBACK"


class RiskTier(int, Enum):
    READ_ONLY = 1
    LOW_RISK = 2
    MEDIUM_RISK = 3
    HIGH_RISK = 4
    CRITICAL = 5

    def label(self) -> str:
        return {
            1: "Read-Only",
            2: "Low-Risk",
            3: "Medium-Risk",
            4: "High-Risk",
            5: "Critical",
        }[self.value]

    def auto_approve(self) -> bool:
        return self.value == 1


@dataclass
class ActionRequest:
    objective: str
    planned_actions: list[str]
    expected_result: str
    potential_risks: list[str]
    blast_radius: str
    rollback_strategy: str
    estimated_duration: str
    risk_tier: RiskTier
    agent_id: str = field(default_factory=lambda: "agent-" + uuid.uuid4().hex[:8])
    session_id: str = field(default_factory=lambda: uuid.uuid4().hex)
    created_at: str = field(default_factory=lambda: datetime.utcnow().isoformat())
    state: TaskState = TaskState.PROPOSED
    approved_by: str = ""
    approved_at: str = ""

    def to_dict(self) -> dict[str, Any]:
        return {
            "objective": self.objective,
            "planned_actions": self.planned_actions,
            "expected_result": self.expected_result,
            "potential_risks": self.potential_risks,
            "blast_radius": self.blast_radius,
            "rollback_strategy": self.rollback_strategy,
            "estimated_duration": self.estimated_duration,
            "risk_tier": self.risk_tier.value,
            "risk_tier_label": self.risk_tier.label(),
            "agent_id": self.agent_id,
            "session_id": self.session_id,
            "created_at": self.created_at,
            "state": self.state.value,
            "approved_by": self.approved_by,
            "approved_at": self.approved_at,
            "auto_approve": self.risk_tier.auto_approve(),
        }
