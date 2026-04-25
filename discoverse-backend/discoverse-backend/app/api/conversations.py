"""Conversation + message + memory CRUD."""
from fastapi import APIRouter, Depends, HTTPException
from pydantic import BaseModel
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db import Conversation, Message, Memory, get_session
from app.core.security import get_current_user

router = APIRouter(prefix="/api", tags=["conversations"])


@router.get("/conversations")
async def list_conversations(user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    rows = (await db.execute(
        select(Conversation).where(Conversation.user_id == user["sub"]).order_by(desc(Conversation.updated_at))
    )).scalars().all()
    return [{
        "id": c.id, "title": c.title, "agent": c.agent,
        "model": c.model, "updated_at": c.updated_at.isoformat(),
    } for c in rows]


@router.get("/conversations/{cid}/messages")
async def list_messages(cid: str, user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    conv = await db.get(Conversation, cid)
    if not conv or conv.user_id != user["sub"]:
        raise HTTPException(404)
    rows = (await db.execute(
        select(Message).where(Message.conversation_id == cid).order_by(Message.created_at)
    )).scalars().all()
    return [{
        "id": m.id, "role": m.role, "content": m.content,
        "agent": m.agent, "model": m.model, "actions": m.actions,
        "created_at": m.created_at.isoformat(),
    } for m in rows]


@router.delete("/conversations/{cid}")
async def delete_conversation(cid: str, user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    conv = await db.get(Conversation, cid)
    if not conv or conv.user_id != user["sub"]:
        raise HTTPException(404)
    await db.delete(conv)
    await db.commit()
    return {"ok": True}


class MemoryIn(BaseModel):
    content: str
    kind: str = "note"


@router.get("/memories")
async def list_memories(user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    rows = (await db.execute(
        select(Memory).where(Memory.user_id == user["sub"]).order_by(desc(Memory.created_at))
    )).scalars().all()
    return [{"id": m.id, "kind": m.kind, "content": m.content, "created_at": m.created_at.isoformat()} for m in rows]


@router.post("/memories")
async def create_memory(data: MemoryIn, user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    m = Memory(user_id=user["sub"], content=data.content, kind=data.kind)
    db.add(m)
    await db.commit()
    return {"id": m.id}


@router.delete("/memories/{mid}")
async def delete_memory(mid: str, user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    m = await db.get(Memory, mid)
    if not m or m.user_id != user["sub"]:
        raise HTTPException(404)
    await db.delete(m)
    await db.commit()
    return {"ok": True}
