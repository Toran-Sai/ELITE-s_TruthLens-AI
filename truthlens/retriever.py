import asyncio
from typing import Any
from urllib.parse import quote

import httpx
from bs4 import BeautifulSoup
from ddgs import DDGS

from .schemas import HEADERS, ExtractedClaim
from .security import domain_authority, is_safe_public_url


async def fetch_wiki_summary(http: httpx.AsyncClient, entity_title: str) -> dict[str, Any] | None:
    if not entity_title:
        return None
    slug = quote(entity_title.strip().replace(" ", "_"))
    try:
        r = await http.get(
            f"https://en.wikipedia.org/api/rest_v1/page/summary/{slug}",
            headers=HEADERS,
            timeout=2.5,
            follow_redirects=True,
        )
        if r.status_code == 200:
            data = r.json()
            extract = data.get("extract", "").strip()
            page_url = data.get("content_urls", {}).get("desktop", {}).get(
                "page", f"https://en.wikipedia.org/wiki/{slug}"
            )
            if extract:
                return {
                    "url": page_url,
                    "authority": 1.0,
                    "evidence_text": f"[Wikipedia: {data.get('title', entity_title)}] {extract}",
                }
    except Exception:
        pass
    return None


async def fetch_user_citation(http: httpx.AsyncClient, url: str) -> dict[str, Any] | None:
    if not is_safe_public_url(url):
        return None
    try:
        r = await http.get(url, headers=HEADERS, timeout=3.0, follow_redirects=True)
        if r.status_code == 200 and "text/html" in r.headers.get("content-type", ""):
            soup = BeautifulSoup(r.text, "html.parser")
            text = " ".join(p.get_text(" ", strip=True) for p in soup.find_all("p")[:5])[:1200]
            if text:
                return {"url": url, "authority": domain_authority(url), "evidence_text": text}
    except Exception:
        pass
    return None


async def fetch_wiki_search(http: httpx.AsyncClient, query: str) -> list[dict[str, Any]]:
    # Full-text search catches sub-facts that aren't in the article lead summary
    try:
        r = await http.get(
            "https://en.wikipedia.org/w/api.php",
            params={
                "action": "query",
                "list": "search",
                "srsearch": query,
                "format": "json",
                "srlimit": 2,
            },
            headers=HEADERS,
            timeout=2.5,
        )
        hits = r.json().get("query", {}).get("search", [])
        results = []
        for h in hits:
            slug = quote(h["title"].replace(" ", "_"))
            snippet = BeautifulSoup(h.get("snippet", ""), "html.parser").get_text(" ", strip=True)
            if snippet:
                results.append({
                    "url": f"https://en.wikipedia.org/wiki/{slug}",
                    "authority": 1.0,
                    "evidence_text": f"[Wikipedia Search: {h['title']}] {snippet}",
                })
        return results
    except Exception:
        return []


async def gather_evidence_for_claim(
    http: httpx.AsyncClient,
    claim: ExtractedClaim,
    search_semaphore: asyncio.Semaphore,
) -> dict[str, Any]:
    sources: dict[str, dict[str, Any]] = {}

    tasks = [
        fetch_wiki_summary(http, claim.primary_entity),
        fetch_wiki_search(http, claim.search_query),
        *[fetch_user_citation(http, u) for u in claim.cited_urls],
    ]
    results = await asyncio.gather(*tasks)

    if results[0]:
        sources[results[0]["url"]] = results[0]
    for hit in results[1]:
        if hit["url"] not in sources:
            sources[hit["url"]] = hit
    for hit in results[2:]:
        if hit:
            sources[hit["url"]] = hit

    def _ddg_search(q: str):
        with DDGS(timeout=4) as ddgs:
            return list(ddgs.text(q, max_results=3))

    # Throttle concurrent DDG calls to avoid burst rate limits
    async with search_semaphore:
        try:
            web_hits = await asyncio.to_thread(_ddg_search, claim.search_query)
        except Exception:
            web_hits = []

    for hit in web_hits:
        url = hit.get("href") or hit.get("url")
        snippet = (hit.get("body") or "").strip()
        title = (hit.get("title") or "").strip()
        if url and snippet and url not in sources:
            sources[url] = {
                "url": url,
                "authority": domain_authority(url),
                "evidence_text": f"[{title}] {snippet}" if title else snippet,
            }

    ranked = sorted(sources.values(), key=lambda x: x["authority"], reverse=True)[:4]
    return {"claim": claim, "sources": ranked}