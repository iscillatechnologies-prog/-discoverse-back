"""Weaviate-backed long-term semantic memory."""
from __future__ import annotations
from typing import Any
import weaviate
from weaviate.classes.config import Configure, Property, DataType
from weaviate.classes.query import Filter
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("memory")
_client: weaviate.WeaviateClient | None = None
COLLECTION = "Memory"


def _connect() -> weaviate.WeaviateClient:
    global _client
    if _client and _client.is_connected():
        return _client
    settings = get_settings()
    if settings.weaviate_api_key:
        _client = weaviate.connect_to_custom(
            http_host=settings.weaviate_url.replace("http://", "").replace("https://", "").split(":")[0],
            http_port=int(settings.weaviate_url.rsplit(":", 1)[-1]) if ":" in settings.weaviate_url.split("://", 1)[-1] else 80,
            http_secure=settings.weaviate_url.startswith("https"),
            grpc_host=settings.weaviate_url.replace("http://", "").replace("https://", "").split(":")[0],
            grpc_port=50051,
            grpc_secure=settings.weaviate_url.startswith("https"),
            auth_credentials=weaviate.auth.AuthApiKey(settings.weaviate_api_key),
        )
    else:
        _client = weaviate.connect_to_local(
            host=settings.weaviate_url.replace("http://", "").replace("https://", "").split(":")[0],
        )
    _ensure_schema(_client)
    return _client


def _ensure_schema(client: weaviate.WeaviateClient) -> None:
    if client.collections.exists(COLLECTION):
        return
    client.collections.create(
        name=COLLECTION,
        vectorizer_config=Configure.Vectorizer.text2vec_contextionary() if False else Configure.Vectorizer.none(),
        properties=[
            Property(name="user_id", data_type=DataType.TEXT),
            Property(name="kind", data_type=DataType.TEXT),
            Property(name="content", data_type=DataType.TEXT),
        ],
    )


async def add_memory(user_id: str, content: str, kind: str = "note", vector: list[float] | None = None) -> None:
    try:
        client = _connect()
        col = client.collections.get(COLLECTION)
        col.data.insert(properties={"user_id": user_id, "kind": kind, "content": content}, vector=vector)
    except Exception as e:
        logger.warning("memory.add.failed", error=str(e))


async def recall(user_id: str, query_vector: list[float] | None = None, limit: int = 5) -> list[str]:
    try:
        client = _connect()
        col = client.collections.get(COLLECTION)
        flt = Filter.by_property("user_id").equal(user_id)
        if query_vector:
            res = col.query.near_vector(near_vector=query_vector, limit=limit, filters=flt)
        else:
            res = col.query.fetch_objects(limit=limit, filters=flt)
        return [o.properties.get("content", "") for o in res.objects]
    except Exception as e:
        logger.warning("memory.recall.failed", error=str(e))
        return []
