"""
Base Agent — uses Ollama (local, self-hosted) for all LLM reasoning.
Ollama exposes an OpenAI-compatible API at http://localhost:11434/v1
"""
import asyncio
import uuid
from abc import ABC, abstractmethod
from datetime import datetime
from typing import Any
import httpx
import json

from config import settings
from core.events import bus, Event
from core.state import TaskState


class OllamaClient:
    """Lightweight async client for Ollama's OpenAI-compatible API."""

    def __init__(self, base_url: str = "http://localhost:11434", model: str = "qwen2.5-coder:7b"):
        self.base_url = base_url.rstrip("/")
        self.model = model

    async def chat(
        self,
        messages: list[dict],
        system: str = "",
        max_tokens: int = 2048,
        temperature: float = 0.3,
    ) -> dict:
        """Call Ollama chat via streaming — no full-response timeout on slow CPU."""
        payload = {
            "model": self.model,
            "messages": [{"role": "system", "content": system}] + messages if system else messages,
            "stream": True,
            "options": {
                "num_predict": max_tokens,
                "temperature": temperature,
                "num_ctx": 2048,
            },
        }

        chunks = []
        prompt_tokens = 0
        eval_tokens = 0

        # read=None: no per-chunk timeout — prompt eval on CPU takes minutes before first token
        # connect=30: fail fast if Ollama is not reachable at all
        async with httpx.AsyncClient(timeout=httpx.Timeout(connect=30, read=None, write=30, pool=30)) as client:
            async with client.stream("POST", f"{self.base_url}/api/chat", json=payload) as resp:
                resp.raise_for_status()
                async for line in resp.aiter_lines():
                    if not line:
                        continue
                    try:
                        data = json.loads(line)
                    except json.JSONDecodeError:
                        continue
                    token = data.get("message", {}).get("content", "")
                    chunks.append(token)
                    if data.get("done"):
                        prompt_tokens = data.get("prompt_eval_count", 0)
                        eval_tokens = data.get("eval_count", len(chunks))
                        break

        content = "".join(chunks)
        return {
            "content": content,
            "input_tokens": prompt_tokens or len(str(payload)) // 4,
            "output_tokens": eval_tokens or len(content) // 4,
            "model": self.model,
        }

    async def is_available(self) -> bool:
        try:
            async with httpx.AsyncClient(timeout=5) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                return resp.status_code == 200
        except Exception:
            return False

    async def list_models(self) -> list[str]:
        try:
            async with httpx.AsyncClient(timeout=10) as client:
                resp = await client.get(f"{self.base_url}/api/tags")
                data = resp.json()
                return [m["name"] for m in data.get("models", [])]
        except Exception:
            return []


class BaseAgent(ABC):
    def __init__(self, agent_type: str, model: str = "qwen2.5-coder:7b"):
        self.agent_id = f"{agent_type}-{uuid.uuid4().hex[:8]}"
        self.agent_type = agent_type
        self.state = TaskState.IDLE
        self.current_task: str = ""
        self.total_tokens: int = 0
        self.total_cost: float = 0.0  # $0 — fully local
        self.session_id: str = uuid.uuid4().hex
        self.llm = OllamaClient(model=model)

    async def set_state(self, state: TaskState, task: str = ""):
        self.state = state
        if task:
            self.current_task = task
        await bus.emit("agent.state_changed", {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "state": state.value,
            "task": self.current_task,
            "timestamp": datetime.utcnow().isoformat(),
        }, source=self.agent_id)

    async def think(self, system: str, messages: list[dict], max_tokens: int = 2048) -> str:
        """Send a prompt to the local Ollama model and return the response text."""
        await self.set_state(TaskState.EXECUTING, self.current_task)

        result = await self.llm.chat(
            messages=messages,
            system=system,
            max_tokens=max_tokens,
        )

        tokens = result["input_tokens"] + result["output_tokens"]
        self.total_tokens += tokens

        await bus.emit("agent.tokens_used", {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "tokens": tokens,
            "cost_usd": 0.0,  # Local model = free
            "total_tokens": self.total_tokens,
            "total_cost_usd": 0.0,
            "model": result.get("model", "ollama"),
        }, source=self.agent_id)

        return result["content"]

    async def log_activity(self, summary: str, tokens: int = 0):
        await bus.emit("agent.activity", {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "state": self.state.value,
            "task": self.current_task,
            "summary": summary,
            "tokens": tokens,
            "timestamp": datetime.utcnow().isoformat(),
        }, source=self.agent_id)

    @abstractmethod
    async def run(self, task: str, context: dict[str, Any] = {}) -> dict[str, Any]:
        pass

    def status(self) -> dict[str, Any]:
        return {
            "agent_id": self.agent_id,
            "agent_type": self.agent_type,
            "state": self.state.value,
            "current_task": self.current_task,
            "total_tokens": self.total_tokens,
            "total_cost_usd": 0.0,
            "session_id": self.session_id,
            "model": self.llm.model,
        }
