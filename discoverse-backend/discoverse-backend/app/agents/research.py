"""Research Agent: web search, page extraction, synthesis into a report."""
from __future__ import annotations
from typing import AsyncIterator
from app.agents.base import BaseAgent, AgentContext, AgentEvent
from app.tools.browser import search_web, fetch_page_text
from app.tools.artifacts import generate_pdf_report
from app.core.config import get_settings


class ResearchAgent(BaseAgent):
    name = "research"
    description = "Web research, multi-source synthesis, structured reports."
    default_model = get_settings().model_research
    system_prompt = (
        "You are the Research Agent for Discoverse AI. "
        "You receive raw web sources and synthesize them into a structured, "
        "fact-grounded report with citations. Use Markdown headings."
    )

    async def run(self, ctx: AgentContext) -> AsyncIterator[AgentEvent]:
        yield AgentEvent("plan", {"steps": [
            {"id": "search", "label": "Search the web"},
            {"id": "fetch", "label": "Fetch top sources"},
            {"id": "synthesize", "label": "Synthesize report"},
            {"id": "artifact", "label": "Generate PDF"},
        ]})

        # 1. Search
        yield AgentEvent("step", {"id": "search", "status": "running"})
        results = await search_web(ctx.user_message, max_results=5)
        yield AgentEvent("tool", {"name": "browser.search", "results": results})
        yield AgentEvent("step", {"id": "search", "status": "done"})

        # 2. Fetch
        yield AgentEvent("step", {"id": "fetch", "status": "running"})
        sources: list[dict] = []
        for r in results[:3]:
            try:
                text = await fetch_page_text(r["url"])
                sources.append({"url": r["url"], "title": r.get("title", ""), "text": text[:6000]})
                yield AgentEvent("tool", {"name": "browser.fetch", "url": r["url"], "chars": len(text)})
            except Exception as e:
                yield AgentEvent("tool", {"name": "browser.fetch", "url": r["url"], "error": str(e)})
        yield AgentEvent("step", {"id": "fetch", "status": "done"})

        # 3. Synthesize via LLM
        yield AgentEvent("step", {"id": "synthesize", "status": "running"})
        sources_block = "\n\n".join(
            f"[{i+1}] {s['title']}\nURL: {s['url']}\n{s['text']}" for i, s in enumerate(sources)
        )
        sub_ctx = AgentContext(
            user_id=ctx.user_id,
            conversation_id=ctx.conversation_id,
            user_message=f"Goal: {ctx.user_message}\n\nSources:\n{sources_block}\n\nWrite the report now.",
            history=[],
            model=ctx.model,
        )
        full_text = ""
        async for delta in self._llm_stream(sub_ctx):
            full_text += delta
            yield AgentEvent("delta", {"text": delta})
        yield AgentEvent("step", {"id": "synthesize", "status": "done"})

        # 4. Artifact
        yield AgentEvent("step", {"id": "artifact", "status": "running"})
        try:
            artifact = await generate_pdf_report(
                title=f"Research: {ctx.user_message[:60]}",
                body_md=full_text,
                user_id=ctx.user_id,
                conversation_id=ctx.conversation_id,
            )
            yield AgentEvent("artifact", artifact)
        except Exception as e:
            yield AgentEvent("error", {"stage": "artifact", "message": str(e)})
        yield AgentEvent("step", {"id": "artifact", "status": "done"})

        yield AgentEvent("done", {"summary": "Research complete"})
