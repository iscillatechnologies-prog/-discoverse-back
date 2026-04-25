"""Routes incoming user messages to the right agent."""
from __future__ import annotations
from app.agents.base import BaseAgent
from app.agents.research import ResearchAgent
from app.agents.builder import BuilderAgent
from app.agents.analyst import AnalystAgent
from app.agents.assistant import AssistantAgent

REGISTRY: dict[str, BaseAgent] = {
    "research": ResearchAgent(),
    "builder": BuilderAgent(),
    "analyst": AnalystAgent(),
    "assistant": AssistantAgent(),
}

RESEARCH_HINTS = ("research", "find", "look up", "investigate", "report on", "search the web", "market", "competitor")
BUILDER_HINTS = ("build", "code", "implement", "function", "script", "fix bug", "refactor", "api", "component")
ANALYST_HINTS = ("analyze", "analysis", "statistics", "csv", "chart", "plot", "calculate", "metric", "kpi")


def route(user_message: str, hint: str = "auto") -> BaseAgent:
    if hint != "auto" and hint in REGISTRY:
        return REGISTRY[hint]
    text = user_message.lower()
    if any(h in text for h in RESEARCH_HINTS):
        return REGISTRY["research"]
    if any(h in text for h in BUILDER_HINTS):
        return REGISTRY["builder"]
    if any(h in text for h in ANALYST_HINTS):
        return REGISTRY["analyst"]
    return REGISTRY["assistant"]
