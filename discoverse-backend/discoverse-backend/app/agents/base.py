"""Base agent contract: Plan -> Execute -> Verify -> Improve."""
from __future__ import annotations
from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import AsyncIterator, Any
from app.core.llm_router import stream_completion
from app.core.logging import get_logger

logger = get_logger("agent")


@dataclass
class AgentEvent:
    type: str  # "plan" | "step" | "tool" | "delta" | "artifact" | "done" | "error"
    data: dict[str, Any] = field(default_factory=dict)


@dataclass
class AgentContext:
    user_id: str
    conversation_id: str
    user_message: str
    history: list[dict]
    memories: list[str] = field(default_factory=list)
    model: str | None = None


class BaseAgent(ABC):
    name: str = "base"
    description: str = ""
    default_model: str = "gpt-5-mini"
    system_prompt: str = "You are a helpful AI agent."

    @abstractmethod
    async def run(self, ctx: AgentContext) -> AsyncIterator[AgentEvent]:
        ...

    async def _llm_stream(self, ctx: AgentContext, system: str | None = None) -> AsyncIterator[str]:
        model = ctx.model or self.default_model
        messages = list(ctx.history) + [{"role": "user", "content": ctx.user_message}]
        sys_prompt = system or self.system_prompt
        if ctx.memories:
            sys_prompt += "\n\nRelevant memories:\n" + "\n".join(f"- {m}" for m in ctx.memories)
        async for chunk in stream_completion(
            model=model,
            messages=messages,
            system=sys_prompt,
        ):
            yield chunk
