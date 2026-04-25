"""Artifact listing + download."""
import os
from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import FileResponse
from sqlalchemy import select, desc
from sqlalchemy.ext.asyncio import AsyncSession
from app.models.db import Artifact, get_session
from app.core.security import get_current_user

router = APIRouter(prefix="/api/artifacts", tags=["artifacts"])


@router.get("")
async def list_artifacts(user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    rows = (await db.execute(
        select(Artifact).where(Artifact.user_id == user["sub"]).order_by(desc(Artifact.created_at))
    )).scalars().all()
    return [{
        "id": a.id, "name": a.name, "mime_type": a.mime_type,
        "size_bytes": a.size_bytes, "created_at": a.created_at.isoformat(),
    } for a in rows]


@router.get("/{aid}/download")
async def download(aid: str, user=Depends(get_current_user), db: AsyncSession = Depends(get_session)):
    a = await db.get(Artifact, aid)
    if not a or a.user_id != user["sub"]:
        raise HTTPException(404)
    if not os.path.exists(a.storage_path):
        raise HTTPException(410, "Artifact file missing")
    return FileResponse(a.storage_path, media_type=a.mime_type, filename=a.name)
