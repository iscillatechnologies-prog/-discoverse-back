"""Personal Assistant: conversational, memory-aware, fast model."""
from __future__ import annotations
from typing import AsyncIterator
from app.agents.base import BaseAgent, AgentContext, AgentEvent
from app.core.config import get_settings


class AssistantAgent(BaseAgent):
    name = "assistant"
    description = "General-purpose conversational assistant with memory recall."
    default_model = get_settings().model_assistant
    system_prompt = (
        "You are the Personal Assistant for Discoverse AI. "
        "Respond conversationally, remember user context, and proactively suggest next steps. "
        "Be concise unless asked otherwise."
    )

    async def run(self, ctx: AgentContext) -> AsyncIterator[AgentEvent]:
        yield AgentEvent("plan", {"steps": [{"id": "respond", "label": "Generate response"}]})
        yield AgentEvent("step", {"id": "respond", "status": "running"})
        async for delta in self._llm_stream(ctx):
            yield AgentEvent("delta", {"text": delta})
        yield AgentEvent("step", {"id": "respond", "status": "done"})
        yield AgentEvent("done", {"summary": "Reply ready"})
