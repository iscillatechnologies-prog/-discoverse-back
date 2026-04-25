"""Chat streaming endpoint (SSE)."""
import json
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sse_starlette.sse import EventSourceResponse
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db import Conversation, Message, get_session
from app.core.security import get_current_user
from app.agents.orchestrator import route, REGISTRY
from app.agents.base import AgentContext
from app.memory.working import push_message, get_history
from app.memory.longterm import recall

router = APIRouter(prefix="/api/chat", tags=["chat"])


class ChatIn(BaseModel):
    conversation_id: str | None = None
    message: str
    agent: str = "auto"
    model: str | None = None


@router.post("/stream")
async def chat_stream(
    data: ChatIn,
    user=Depends(get_current_user),
    db: AsyncSession = Depends(get_session),
):
    user_id = user["sub"]

    # Ensure conversation exists
    if data.conversation_id:
        conv = await db.get(Conversation, data.conversation_id)
        if not conv or conv.user_id != user_id:
            raise HTTPException(404, "Conversation not found")
    else:
        conv = Conversation(user_id=user_id, agent=data.agent, model=data.model, title=data.message[:60])
        db.add(conv)
        await db.flush()
    await db.commit()

    # Persist user message
    db.add(Message(conversation_id=conv.id, user_id=user_id, role="user", content=data.message))
    await db.commit()
    await push_message(conv.id, "user", data.message)

    agent = route(data.message, data.agent)
    history = await get_history(conv.id)
    memories = await recall(user_id)
    ctx = AgentContext(
        user_id=user_id, conversation_id=conv.id,
        user_message=data.message, history=history,
        memories=memories, model=data.model,
    )

    async def event_gen():
        yield {"event": "meta", "data": json.dumps({
            "conversation_id": conv.id,
            "agent": agent.name,
            "model": ctx.model or agent.default_model,
        })}
        full_assistant = ""
        async for ev in agent.run(ctx):
            yield {"event": ev.type, "data": json.dumps(ev.data)}
            if ev.type == "delta":
                full_assistant += ev.data.get("text", "")
        # Persist assistant message
        if full_assistant:
            async with type(db)(bind=db.bind) as db2:
                db2.add(Message(
                    conversation_id=conv.id, user_id=user_id,
                    role="assistant", content=full_assistant,
                    agent=agent.name, model=ctx.model or agent.default_model,
                ))
                await db2.commit()
            await push_message(conv.id, "assistant", full_assistant)

    return EventSourceResponse(event_gen())


@router.get("/agents")
async def list_agents():
    return [{"name": a.name, "description": a.description, "default_model": a.default_model} for a in REGISTRY.values()]
