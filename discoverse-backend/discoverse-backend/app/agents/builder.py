"""Builder Agent: code generation + sandboxed execution + verification."""
from __future__ import annotations
import re
from typing import AsyncIterator
from app.agents.base import BaseAgent, AgentContext, AgentEvent
from app.tools.sandbox import run_python
from app.core.config import get_settings


CODE_BLOCK_RE = re.compile(r"```(?:python)?\n(.*?)```", re.DOTALL)


class BuilderAgent(BaseAgent):
    name = "builder"
    description = "Generates and verifies code in a sandboxed Docker container."
    default_model = get_settings().model_builder
    system_prompt = (
        "You are the Builder Agent for Discoverse AI. "
        "Produce clean, runnable Python code blocks. Always wrap code in ```python ``` fences. "
        "After generation, the runtime will execute your code in a sandbox and you may be "
        "asked to fix errors. Be concise."
    )

    async def run(self, ctx: AgentContext) -> AsyncIterator[AgentEvent]:
        yield AgentEvent("plan", {"steps": [
            {"id": "generate", "label": "Generate code"},
            {"id": "execute", "label": "Run in sandbox"},
            {"id": "verify", "label": "Verify output"},
        ]})

        # Generate
        yield AgentEvent("step", {"id": "generate", "status": "running"})
        full = ""
        async for delta in self._llm_stream(ctx):
            full += delta
            yield AgentEvent("delta", {"text": delta})
        yield AgentEvent("step", {"id": "generate", "status": "done"})

        # Extract first code block
        m = CODE_BLOCK_RE.search(full)
        if not m:
            yield AgentEvent("done", {"summary": "No code block produced"})
            return
        code = m.group(1)

        # Execute
        yield AgentEvent("step", {"id": "execute", "status": "running"})
        result = await run_python(code)
        yield AgentEvent("tool", {"name": "sandbox.python", **result})
        yield AgentEvent("step", {"id": "execute", "status": "done"})

        # Verify
        yield AgentEvent("step", {"id": "verify", "status": "running"})
        ok = result.get("exit_code") == 0
        yield AgentEvent("step", {"id": "verify", "status": "done" if ok else "error"})

        yield AgentEvent("done", {"summary": "Build complete" if ok else "Build failed", "ok": ok})
