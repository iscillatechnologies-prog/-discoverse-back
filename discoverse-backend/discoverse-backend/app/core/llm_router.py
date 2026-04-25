"""Multi-provider LLM router with streaming support.

Supports: OpenAI (gpt-5*), Google Gemini, Anthropic Claude.
Each provider returns an async iterator of text chunks.
"""
from __future__ import annotations
import asyncio
import json
from typing import AsyncIterator, Literal
import httpx
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("llm")

Provider = Literal["openai", "google", "anthropic"]


def provider_for_model(model: str) -> Provider:
    m = model.lower()
    if m.startswith("gpt") or m.startswith("o1") or m.startswith("o3"):
        return "openai"
    if m.startswith("gemini"):
        return "google"
    if m.startswith("claude"):
        return "anthropic"
    return "openai"


async def stream_completion(
    *,
    model: str,
    messages: list[dict],
    system: str | None = None,
    temperature: float = 0.7,
    max_tokens: int = 4096,
) -> AsyncIterator[str]:
    """Yield text chunks from the chosen provider."""
    settings = get_settings()
    provider = provider_for_model(model)
    logger.info("llm.stream", model=model, provider=provider)

    if provider == "openai":
        async for chunk in _stream_openai(model, messages, system, temperature, max_tokens, settings.openai_api_key):
            yield chunk
    elif provider == "google":
        async for chunk in _stream_google(model, messages, system, temperature, max_tokens, settings.google_api_key):
            yield chunk
    elif provider == "anthropic":
        async for chunk in _stream_anthropic(model, messages, system, temperature, max_tokens, settings.anthropic_api_key):
            yield chunk


async def _stream_openai(model, messages, system, temperature, max_tokens, api_key):
    if not api_key:
        raise RuntimeError("OPENAI_API_KEY not configured")
    payload_messages = []
    if system:
        payload_messages.append({"role": "system", "content": system})
    payload_messages.extend(messages)
    headers = {"Authorization": f"Bearer {api_key}", "Content-Type": "application/json"}
    body = {
        "model": model,
        "messages": payload_messages,
        "temperature": temperature,
        "max_tokens": max_tokens,
        "stream": True,
    }
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream("POST", "https://api.openai.com/v1/chat/completions", json=body, headers=headers) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                data = line[6:]
                if data == "[DONE]":
                    return
                try:
                    obj = json.loads(data)
                    delta = obj["choices"][0]["delta"].get("content", "")
                    if delta:
                        yield delta
                except (KeyError, json.JSONDecodeError):
                    continue


async def _stream_google(model, messages, system, temperature, max_tokens, api_key):
    if not api_key:
        raise RuntimeError("GOOGLE_API_KEY not configured")
    contents = []
    for m in messages:
        role = "user" if m["role"] == "user" else "model"
        contents.append({"role": role, "parts": [{"text": m["content"]}]})
    body = {
        "contents": contents,
        "generationConfig": {"temperature": temperature, "maxOutputTokens": max_tokens},
    }
    if system:
        body["systemInstruction"] = {"parts": [{"text": system}]}
    url = f"https://generativelanguage.googleapis.com/v1beta/models/{model}:streamGenerateContent?alt=sse&key={api_key}"
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream("POST", url, json=body) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                try:
                    obj = json.loads(line[6:])
                    for cand in obj.get("candidates", []):
                        for part in cand.get("content", {}).get("parts", []):
                            text = part.get("text", "")
                            if text:
                                yield text
                except json.JSONDecodeError:
                    continue


async def _stream_anthropic(model, messages, system, temperature, max_tokens, api_key):
    if not api_key:
        raise RuntimeError("ANTHROPIC_API_KEY not configured")
    headers = {
        "x-api-key": api_key,
        "anthropic-version": "2023-06-01",
        "content-type": "application/json",
    }
    body = {
        "model": model,
        "messages": messages,
        "max_tokens": max_tokens,
        "temperature": temperature,
        "stream": True,
    }
    if system:
        body["system"] = system
    async with httpx.AsyncClient(timeout=120) as client:
        async with client.stream("POST", "https://api.anthropic.com/v1/messages", json=body, headers=headers) as resp:
            resp.raise_for_status()
            async for line in resp.aiter_lines():
                if not line or not line.startswith("data: "):
                    continue
                try:
                    obj = json.loads(line[6:])
                    if obj.get("type") == "content_block_delta":
                        text = obj.get("delta", {}).get("text", "")
                        if text:
                            yield text
                except json.JSONDecodeError:
                    continue
