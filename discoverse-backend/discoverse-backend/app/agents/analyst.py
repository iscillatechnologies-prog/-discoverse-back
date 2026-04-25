"""Analyst Agent: data analysis + chart generation."""
from __future__ import annotations
from typing import AsyncIterator
from app.agents.base import BaseAgent, AgentContext, AgentEvent
from app.tools.artifacts import generate_csv, generate_chart
from app.core.config import get_settings


class AnalystAgent(BaseAgent):
    name = "analyst"
    description = "Quantitative analysis, summary statistics, charts, CSV exports."
    default_model = get_settings().model_analyst
    system_prompt = (
        "You are the Analyst Agent for Discoverse AI. "
        "Produce structured insights, tables in Markdown, and clearly state assumptions. "
        "When asked for data, return CSV-formatted blocks fenced as ```csv ... ```."
    )

    async def run(self, ctx: AgentContext) -> AsyncIterator[AgentEvent]:
        yield AgentEvent("plan", {"steps": [
            {"id": "analyze", "label": "Run analysis"},
            {"id": "chart", "label": "Generate chart"},
        ]})

        yield AgentEvent("step", {"id": "analyze", "status": "running"})
        full = ""
        async for delta in self._llm_stream(ctx):
            full += delta
            yield AgentEvent("delta", {"text": delta})
        yield AgentEvent("step", {"id": "analyze", "status": "done"})

        # Try to extract CSV and chart
        yield AgentEvent("step", {"id": "chart", "status": "running"})
        try:
            import re
            m = re.search(r"```csv\n(.*?)```", full, re.DOTALL)
            if m:
                csv_text = m.group(1)
                csv_artifact = await generate_csv(csv_text, ctx.user_id, ctx.conversation_id)
                yield AgentEvent("artifact", csv_artifact)
                chart_artifact = await generate_chart(csv_text, ctx.user_id, ctx.conversation_id)
                yield AgentEvent("artifact", chart_artifact)
        except Exception as e:
            yield AgentEvent("error", {"stage": "chart", "message": str(e)})
        yield AgentEvent("step", {"id": "chart", "status": "done"})

        yield AgentEvent("done", {"summary": "Analysis complete"})
