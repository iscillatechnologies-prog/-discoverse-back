"""Playwright-based browser automation."""
from __future__ import annotations
import asyncio
from urllib.parse import quote_plus
from bs4 import BeautifulSoup
from playwright.async_api import async_playwright
from app.core.config import get_settings
from app.core.logging import get_logger

logger = get_logger("browser")
_lock = asyncio.Lock()


async def search_web(query: str, max_results: int = 5) -> list[dict]:
    """DuckDuckGo HTML search (no API key required)."""
    settings = get_settings()
    url = f"https://duckduckgo.com/html/?q={quote_plus(query)}"
    async with _lock:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.playwright_headless)
            try:
                page = await browser.new_page()
                await page.goto(url, timeout=settings.playwright_timeout, wait_until="domcontentloaded")
                html = await page.content()
            finally:
                await browser.close()
    soup = BeautifulSoup(html, "lxml")
    out: list[dict] = []
    for r in soup.select(".result")[:max_results]:
        a = r.select_one(".result__a")
        snip = r.select_one(".result__snippet")
        if a and a.get("href"):
            out.append({
                "title": a.get_text(strip=True),
                "url": a["href"],
                "snippet": snip.get_text(strip=True) if snip else "",
            })
    return out


async def fetch_page_text(url: str) -> str:
    """Render a page and return cleaned visible text."""
    settings = get_settings()
    async with _lock:
        async with async_playwright() as p:
            browser = await p.chromium.launch(headless=settings.playwright_headless)
            try:
                page = await browser.new_page()
                await page.goto(url, timeout=settings.playwright_timeout, wait_until="domcontentloaded")
                html = await page.content()
            finally:
                await browser.close()
    soup = BeautifulSoup(html, "lxml")
    for tag in soup(["script", "style", "noscript", "svg", "footer", "nav"]):
        tag.decompose()
    return soup.get_text(separator="\n", strip=True)
