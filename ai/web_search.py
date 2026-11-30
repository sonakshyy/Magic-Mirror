# """
# ai/web_search.py — Robust real-time web content fetcher.

# Search pipeline (tried in order until context is obtained):

#   1. DuckDuckGo HTML search  — scrape result snippets directly from the
#                                DDG HTML page (most reliable, no API key)
#   2. Fetch top page bodies   — get URLs from DDG, fetch each page,
#                                extract meaningful text paragraphs
#   3. Google HTML search      — fallback SERP scrape if DDG fails

# Returns a plain-text context string (never raises).
# """
# from __future__ import annotations

# import logging
# import re
# import time
# from urllib.parse import quote_plus, unquote, urlparse

# import requests

# logger = logging.getLogger(__name__)

# # ── Config ────────────────────────────────────────────────────────────────────
# _HEADERS = {
#     "User-Agent": (
#         "Mozilla/5.0 (X11; Linux x86_64) "
#         "AppleWebKit/537.36 (KHTML, like Gecko) "
#         "Chrome/124.0.0.0 Safari/537.36"
#     ),
#     "Accept-Language": "en-IN,en-US;q=0.9,en;q=0.8,hi;q=0.7",
#     "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
# }
# _TIMEOUT        = 8     # per-request timeout (seconds)
# _MAX_PAGE_CHARS = 2500  # chars to keep per fetched page
# _MAX_PAGES      = 3     # max pages to fetch for body content

# try:
#     from bs4 import BeautifulSoup
#     _BS4_OK = True
# except ImportError:
#     _BS4_OK = False
#     logger.warning("beautifulsoup4 not installed — falling back to regex extraction")


# # ═════════════════════════════════════════════════════════════════════════════
# # Public entry point
# # ═════════════════════════════════════════════════════════════════════════════

# def search_snippets(query: str, num_results: int = 5) -> str:
#     """
#     Return rich text context for *query*. Never raises.
#     Logs how many chars were retrieved so you can confirm real data is flowing.
#     """
#     # 1. DDG HTML snippets (fast, no page fetch needed)
#     ctx = _ddg_html_snippets(query)
#     if ctx:
#         logger.info("DDG HTML snippets: %d chars for '%s'", len(ctx), query[:40])
#         return ctx

#     # 2. Fetch body of top result pages
#     ctx = _fetch_top_pages(query, num_results)
#     if ctx:
#         logger.info("Page-body context: %d chars for '%s'", len(ctx), query[:40])
#         return ctx

#     # 3. Google SERP fallback
#     ctx = _google_serp_snippets(query)
#     if ctx:
#         logger.info("Google SERP snippets: %d chars for '%s'", len(ctx), query[:40])
#         return ctx

#     logger.warning("All search strategies returned empty for: '%s'", query[:50])
#     return ""


# # ═════════════════════════════════════════════════════════════════════════════
# # Strategy 1 — DuckDuckGo HTML search snippets
# # ═════════════════════════════════════════════════════════════════════════════

# def _ddg_html_snippets(query: str) -> str:
#     """
#     Fetch https://html.duckduckgo.com/html/?q=... and extract:
#       - result titles
#       - result snippets (the description lines under each result)
#     Returns numbered context string.
#     """
#     url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
#     try:
#         resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
#         if resp.status_code != 200:
#             logger.debug("DDG HTML status %d", resp.status_code)
#             return ""
#     except Exception as exc:
#         logger.debug("DDG HTML request failed: %s", exc)
#         return ""

#     html = resp.text

#     if _BS4_OK:
#         return _ddg_bs4_parse(html)
#     else:
#         return _ddg_regex_parse(html)


# def _ddg_bs4_parse(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")
#     items: list[str] = []

#     # DDG HTML result structure:
#     # <div class="result results_links results_links_deep web-result">
#     #   <h2 class="result__title"><a class="result__a" href="...">Title</a></h2>
#     #   <a class="result__snippet">Snippet text here</a>
#     # </div>
#     for result_div in soup.select("div.result.results_links_deep"):
#         title_tag   = result_div.select_one("a.result__a")
#         snippet_tag = result_div.select_one("a.result__snippet")

#         title   = title_tag.get_text(strip=True)   if title_tag   else ""
#         snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

#         if snippet and len(snippet) > 20:
#             entry = f"{title}: {snippet}" if title else snippet
#             items.append(entry)

#         if len(items) >= 6:
#             break

#     if not items:
#         # Try alternate selectors (DDG sometimes changes class names)
#         for span in soup.select(".result__body, .result-snippet, span.result__snippet"):
#             text = span.get_text(strip=True)
#             if text and len(text) > 20:
#                 items.append(text)
#             if len(items) >= 6:
#                 break

#     if not items:
#         logger.debug("DDG BS4 parse: no items found")
#         return ""

#     return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


# def _ddg_regex_parse(html: str) -> str:
#     """Regex-based fallback parser for DDG HTML."""
#     # Extract snippet text between class="result__snippet" tags
#     snippets = re.findall(
#         r'class="result__snippet"[^>]*>(.*?)</a>',
#         html, re.DOTALL | re.IGNORECASE
#     )
#     items = []
#     for raw in snippets:
#         text = re.sub(r'<[^>]+>', '', raw).strip()
#         text = _decode_entities(text)
#         if text and len(text) > 20:
#             items.append(text)
#         if len(items) >= 6:
#             break

#     if not items:
#         return ""
#     return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


# # ═════════════════════════════════════════════════════════════════════════════
# # Strategy 2 — Fetch body of top result pages
# # ═════════════════════════════════════════════════════════════════════════════

# def _fetch_top_pages(query: str, n: int = 5) -> str:
#     urls = _get_urls_from_ddg(query, n)
#     if not urls:
#         return ""

#     parts: list[str] = []
#     for url in urls[:_MAX_PAGES]:
#         text = _extract_page_text(url)
#         if text:
#             parts.append(text)
#         time.sleep(0.4)

#     return "\n\n---\n\n".join(parts)


# def _get_urls_from_ddg(query: str, n: int) -> list[str]:
#     """Extract actual result URLs from DDG HTML page."""
#     url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
#     try:
#         resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
#         if resp.status_code != 200:
#             return []
#     except Exception as exc:
#         logger.debug("DDG URL fetch failed: %s", exc)
#         return []

#     urls: list[str] = []
#     if _BS4_OK:
#         soup = BeautifulSoup(resp.text, "html.parser")
#         for a in soup.select("a.result__a"):
#             href = a.get("href", "")
#             real = _extract_real_url(href)
#             if real and _is_fetchable(real):
#                 urls.append(real)
#             if len(urls) >= n:
#                 break
#     else:
#         # Regex: DDG wraps URLs in uddg= param or as direct hrefs
#         for href in re.findall(r'href="([^"]+)"', resp.text):
#             real = _extract_real_url(href)
#             if real and _is_fetchable(real):
#                 urls.append(real)
#             if len(urls) >= n:
#                 break

#     logger.debug("Extracted %d fetchable URLs from DDG", len(urls))
#     return urls


# def _extract_real_url(href: str) -> str:
#     """
#     DDG sometimes uses redirect URLs like:
#       //duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com&rut=...
#     Extract the real destination URL.
#     """
#     if not href:
#         return ""
#     # Direct absolute URL
#     if href.startswith("http"):
#         return href
#     # DDG redirect format
#     m = re.search(r'uddg=([^&]+)', href)
#     if m:
#         return unquote(m.group(1))
#     return ""


# def _extract_page_text(url: str) -> str:
#     """Fetch a URL and return clean text content. Returns "" on failure."""
#     try:
#         resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT, allow_redirects=True)
#         if resp.status_code != 200:
#             return ""
#         ctype = resp.headers.get("Content-Type", "")
#         if "text" not in ctype:
#             return ""

#         html = resp.text
#         if _BS4_OK:
#             text = _bs4_page_text(html)
#         else:
#             text = _regex_page_text(html)

#         # Clean up whitespace
#         text = re.sub(r'[ \t]{2,}', ' ', text)
#         text = re.sub(r'\n{3,}', '\n\n', text).strip()
#         text = text[:_MAX_PAGE_CHARS]

#         if len(text) < 100:
#             return ""
#         logger.debug("Fetched %s → %d chars", url[:60], len(text))
#         return text

#     except Exception as exc:
#         logger.debug("Page fetch failed (%s): %s", url[:50], exc)
#         return ""


# def _bs4_page_text(html: str) -> str:
#     soup = BeautifulSoup(html, "html.parser")
#     # Remove noise
#     for tag in soup(["script", "style", "nav", "header", "footer",
#                       "aside", "form", "noscript", "iframe", "ads"]):
#         tag.decompose()
#     # Prefer content areas
#     for sel in ["article", "main", '[role="main"]',
#                  ".article-body", ".post-content", "#content", ".content"]:
#         el = soup.select_one(sel)
#         if el:
#             return el.get_text(separator="\n", strip=True)
#     return soup.get_text(separator="\n", strip=True)


# def _regex_page_text(html: str) -> str:
#     html = re.sub(r'<(script|style|nav|header|footer)[^>]*>.*?</\1>',
#                   ' ', html, flags=re.DOTALL | re.IGNORECASE)
#     html = re.sub(r'<[^>]+>', ' ', html)
#     return _decode_entities(html)


# # ═════════════════════════════════════════════════════════════════════════════
# # Strategy 3 — Google SERP fallback
# # ═════════════════════════════════════════════════════════════════════════════

# def _google_serp_snippets(query: str) -> str:
#     """Scrape Google search result snippets as a last resort."""
#     url = f"https://www.google.com/search?q={quote_plus(query)}&hl=en&num=8"
#     try:
#         resp = requests.get(url, headers=_HEADERS, timeout=_TIMEOUT)
#         if resp.status_code != 200:
#             return ""
#     except Exception as exc:
#         logger.debug("Google SERP failed: %s", exc)
#         return ""

#     if not _BS4_OK:
#         return ""

#     soup = BeautifulSoup(resp.text, "html.parser")
#     items: list[str] = []

#     # Multiple selectors since Google rotates class names
#     selectors = [
#         "div.VwiC3b",          # current snippet div
#         "span.hgKElc",         # featured snippet
#         "div.s3v9rd",          # older format
#         "div[data-sncf]",      # another variant
#         "div.BNeawe",          # mobile-style results
#     ]

#     for sel in selectors:
#         for el in soup.select(sel):
#             text = el.get_text(strip=True)
#             if text and len(text) > 30 and text not in items:
#                 items.append(text)
#             if len(items) >= 6:
#                 break
#         if len(items) >= 3:
#             break

#     if not items:
#         return ""
#     return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


# # ═════════════════════════════════════════════════════════════════════════════
# # Helpers
# # ═════════════════════════════════════════════════════════════════════════════

# def _is_fetchable(url: str) -> bool:
#     skip = (
#         "youtube.com", "youtu.be", "twitter.com", "x.com",
#         "instagram.com", "facebook.com", "tiktok.com",
#         ".pdf", ".jpg", ".png", ".gif", ".mp4", ".mp3",
#         "accounts.google", "duckduckgo.com",
#     )
#     u = url.lower()
#     return url.startswith("http") and not any(s in u for s in skip)


# def _decode_entities(text: str) -> str:
#     for ent, ch in [
#         ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
#         ("&nbsp;", " "), ("&#39;", "'"), ("&quot;", '"'),
#         ("&#x27;", "'"), ("&#x2F;", "/"),
#     ]:
#         text = text.replace(ent, ch)
#     return text

"""
ai/web_search.py — Robust real-time web content fetcher.

Search pipeline (tried in order until context is obtained):

  0. Google Custom Search API  — official JSON API; requires GOOGLE_API_KEY
                                 and GOOGLE_CX in .env (most reliable when
                                 configured). Extracted and adapted from the
                                 external reference implementation.
  1. DDG Instant Answers API   — lightweight JSON endpoint; no API key, no
                                 HTML scraping, fast and stable.
  2. DuckDuckGo HTML search    — scrape result snippets directly from the
                                 DDG HTML page (reliable, no API key).
  3. Fetch top page bodies     — get URLs from DDG, fetch each page,
                                 extract meaningful text paragraphs.
  4. Google HTML search        — fallback SERP scrape if all above fail.

Returns a plain-text context string (never raises).

Environment variables (optional — add to .env to unlock Strategy 0):
  GOOGLE_API_KEY   — Google Cloud API key with Custom Search JSON API enabled.
  GOOGLE_CX        — Programmable Search Engine ID (cx).

Both are optional. If absent, Strategy 0 is silently skipped.
"""
from __future__ import annotations

import logging
import os
import re
import time
from functools import lru_cache
from urllib.parse import quote_plus, unquote, urlparse

import requests

logger = logging.getLogger(__name__)

# ── Config ────────────────────────────────────────────────────────────────────
_HEADERS = {
    "User-Agent": (
        "Mozilla/5.0 (X11; Linux x86_64) "
        "AppleWebKit/537.36 (KHTML, like Gecko) "
        "Chrome/124.0.0.0 Safari/537.36"
    ),
    "Accept-Language": "en-IN,en-US;q=0.9,en;q=0.8,hi;q=0.7",
    "Accept": "text/html,application/xhtml+xml,application/xml;q=0.9,*/*;q=0.8",
}

# ── Timeouts (seconds) ────────────────────────────────────────────────────────
# Increased to 10s for API calls (extracted from external reference code).
# Scraping targets keep the original 8s to fail fast.
_API_TIMEOUT     = 10   # official API calls  (from external reference: timeout=10)
_SCRAPE_TIMEOUT  = 8    # HTML scraping calls (original value preserved)

_MAX_PAGE_CHARS = 2500  # chars to keep per fetched page
_MAX_PAGES      = 3     # max pages to fetch for body content

# ── Simple in-process TTL cache ───────────────────────────────────────────────
# Avoids duplicate network hits when the pipeline retries the same query
# (e.g. GENERAL confidence-gate fallback immediately after REALTIME routing).
_CACHE_TTL  = 60        # seconds
_cache: dict[str, tuple[float, str]] = {}   # key → (timestamp, context)


def _cache_get(key: str) -> str | None:
    entry = _cache.get(key)
    if entry and (time.monotonic() - entry[0]) < _CACHE_TTL:
        logger.debug("Cache hit for query '%s'", key[:40])
        return entry[1]
    return None


def _cache_set(key: str, value: str) -> None:
    _cache[key] = (time.monotonic(), value)


# ── Google API credentials (read once at module load) ─────────────────────────
# Extracted from external reference code: os.getenv("GOOGLE_API_KEY") pattern.
_GOOGLE_API_KEY = os.getenv("GOOGLE_API_KEY", "")
_GOOGLE_CX      = os.getenv("GOOGLE_CX", "")

try:
    from bs4 import BeautifulSoup
    _BS4_OK = True
except ImportError:
    _BS4_OK = False
    logger.warning("beautifulsoup4 not installed — falling back to regex extraction")


# ═════════════════════════════════════════════════════════════════════════════
# Public entry point
# ═════════════════════════════════════════════════════════════════════════════

def search_snippets(query: str, num_results: int = 5) -> str:
    """
    Return rich text context for *query*. Never raises.
    Logs how many chars were retrieved and which strategy succeeded.

    Signature is unchanged from original — pipeline.py calls this directly.
    """
    cache_key = f"{query.lower().strip()}:{num_results}"
    cached = _cache_get(cache_key)
    if cached:
        return cached

    clean_query = _preprocess_query(query)

    # ── Strategy 0: Google Custom Search API (NEW — from external reference) ──
    ctx = _google_api_search(clean_query, num_results)
    if ctx:
        logger.info("Google API: %d chars for '%s'", len(ctx), query[:40])
        _cache_set(cache_key, ctx)
        return ctx

    # ── Strategy 1: DDG Instant Answers API (NEW — JSON, no scraping) ─────────
    ctx = _ddg_instant_answers(clean_query)
    if ctx:
        logger.info("DDG Instant Answers: %d chars for '%s'", len(ctx), query[:40])
        _cache_set(cache_key, ctx)
        return ctx

    # ── Strategy 2: DDG HTML snippets (original — preserved) ──────────────────
    ctx = _ddg_html_snippets(clean_query)
    if ctx:
        logger.info("DDG HTML snippets: %d chars for '%s'", len(ctx), query[:40])
        _cache_set(cache_key, ctx)
        return ctx

    # ── Strategy 3: Fetch body of top result pages (original — preserved) ─────
    ctx = _fetch_top_pages(clean_query, num_results)
    if ctx:
        logger.info("Page-body context: %d chars for '%s'", len(ctx), query[:40])
        _cache_set(cache_key, ctx)
        return ctx

    # ── Strategy 4: Google SERP fallback (original — preserved) ───────────────
    ctx = _google_serp_snippets(clean_query)
    if ctx:
        logger.info("Google SERP snippets: %d chars for '%s'", len(ctx), query[:40])
        _cache_set(cache_key, ctx)
        return ctx

    logger.warning("All search strategies returned empty for: '%s'", query[:50])
    return ""


# ═════════════════════════════════════════════════════════════════════════════
# Query preprocessor  (NEW)
# ═════════════════════════════════════════════════════════════════════════════

def _preprocess_query(query: str) -> str:
    """
    Normalise the raw query for better search accuracy.

    Applies sequential pattern stripping to remove leading conversational
    filler that hurts keyword matching without adding search value.
    Falls back to the original query if stripping removes too much.
    Preserves Hindi/Hinglish terms unchanged.
    """
    q = query.strip()

    # Sequential filler patterns, applied in order (most specific first).
    # Pattern 5 cleans up leftover verb fragments like "is the …" produced
    # when patterns 0–4 strip "can you tell me what" off the front.
    _FILLER = [
        r'^can you (please\s+)?',
        r'^please\s+',
        r'^tell me (about|what|who|when|where|how|why)?\s*',
        r'^(what\'?s?|who\'?s?|when|where|how|why)\s+(is|are|was|were)\s+(the|a|an)\s+',
        r'^(what\'?s?|who\'?s?)\s+(is|are|was|were)\s+',
        r'^(is|are|was|were)\s+(the|a|an)\s+',   # clean up leftover verb artifacts
    ]

    for pattern in _FILLER:
        q = re.sub(pattern, '', q, flags=re.IGNORECASE).strip()

    q = re.sub(r'\s{2,}', ' ', q).strip()
    # Fall back to original only if the result is meaninglessly short (<5 chars)
    return q if len(q) >= 5 else query.strip()


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 0 — Google Custom Search API  (NEW — extracted from external code)
# ═════════════════════════════════════════════════════════════════════════════

def _google_api_search(query: str, num_results: int = 5) -> str:
    """
    Call the Google Custom Search JSON API and return a context string.

    Logic extracted and adapted from the external reference implementation's
    google_search() + format_search_results() functions.

    Requires GOOGLE_API_KEY and GOOGLE_CX in .env.
    Silently skipped (returns "") if either key is missing.

    Key improvements over HTML scraping:
      - Official JSON API — not affected by HTML class-name changes.
      - raise_for_status() ensures non-200 responses are caught immediately
        (pattern taken directly from the external reference code).
      - timeout=10 seconds (from external reference: timeout=10).
      - Returns title + snippet + source for richer context.
    """
    if not _GOOGLE_API_KEY or not _GOOGLE_CX:
        return ""  # silently skip — keys not configured

    try:
        resp = requests.get(
            "https://www.googleapis.com/customsearch/v1",
            params={
                "key": _GOOGLE_API_KEY,
                "cx":  _GOOGLE_CX,
                "q":   query,
                "num": min(num_results, 10),
            },
            timeout=_API_TIMEOUT,   # 10s from external reference
        )
        resp.raise_for_status()     # raise_for_status() from external reference

        items = resp.json().get("items", [])
        if not items:
            return ""

        # Format adapted from external reference's format_search_results()
        # but returns a context string (not a display string) compatible with
        # synthesize_from_context() in groq_client.py.
        parts: list[str] = []
        seen: set[str] = set()      # deduplication (NEW)

        for i, item in enumerate(items[:num_results], 1):
            title   = item.get("title", "").strip()
            snippet = item.get("snippet", "").strip().replace("\n", " ")
            source  = item.get("displayLink", "")

            # Skip near-duplicate snippets (dedup — NEW)
            sig = snippet[:60].lower()
            if sig in seen or len(snippet) < 20:
                continue
            seen.add(sig)

            entry = f"{i}. {title}: {snippet}" if title else f"{i}. {snippet}"
            if source:
                entry += f" [{source}]"
            parts.append(entry)

        return "\n\n".join(parts) if parts else ""

    except requests.exceptions.HTTPError as exc:
        logger.warning("Google API HTTP error: %s", exc)
        return ""
    except requests.exceptions.RequestException as exc:
        logger.debug("Google API request failed: %s", exc)
        return ""
    except Exception as exc:
        logger.debug("Google API unexpected error: %s", exc)
        return ""


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 1 — DuckDuckGo Instant Answers API  (NEW)
# ═════════════════════════════════════════════════════════════════════════════

def _ddg_instant_answers(query: str) -> str:
    """
    Query the DDG Instant Answers JSON API.

    No API key, no HTML scraping — returns structured JSON.
    Works best for factual / knowledge-base queries.
    Does NOT replace web snippets for news/current-events queries.
    """
    try:
        resp = requests.get(
            "https://api.duckduckgo.com/",
            params={
                "q":       query,
                "format":  "json",
                "no_html": "1",
                "skip_disambig": "1",
            },
            headers=_HEADERS,
            timeout=_API_TIMEOUT,
        )
        resp.raise_for_status()
        data = resp.json()
    except Exception as exc:
        logger.debug("DDG Instant Answers failed: %s", exc)
        return ""

    parts: list[str] = []

    # Abstract (Wikipedia-style summary)
    abstract = data.get("AbstractText", "").strip()
    if abstract and len(abstract) > 40:
        source = data.get("AbstractSource", "")
        parts.append(f"{abstract} [{source}]" if source else abstract)

    # Answer (direct fact — e.g. "42" for "the answer to life")
    answer = data.get("Answer", "").strip()
    if answer and len(answer) > 5 and answer not in parts:
        parts.append(answer)

    # Definition
    definition = data.get("Definition", "").strip()
    if definition and len(definition) > 30 and definition not in parts:
        def_src = data.get("DefinitionSource", "")
        parts.append(f"{definition} [{def_src}]" if def_src else definition)

    # Related topics (used only when abstract is empty — gives extra context)
    if not abstract:
        for topic in data.get("RelatedTopics", [])[:3]:
            text = topic.get("Text", "").strip() if isinstance(topic, dict) else ""
            if text and len(text) > 30:
                parts.append(text)

    if not parts:
        return ""

    return "\n\n".join(f"{i+1}. {p}" for i, p in enumerate(parts))


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 2 — DuckDuckGo HTML search snippets  (original — preserved)
# ═════════════════════════════════════════════════════════════════════════════

def _ddg_html_snippets(query: str) -> str:
    """
    Fetch https://html.duckduckgo.com/html/?q=... and extract:
      - result titles
      - result snippets (the description lines under each result)
    Returns numbered context string.
    """
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_SCRAPE_TIMEOUT)
        if resp.status_code != 200:
            logger.debug("DDG HTML status %d", resp.status_code)
            return ""
    except Exception as exc:
        logger.debug("DDG HTML request failed: %s", exc)
        return ""

    html = resp.text

    if _BS4_OK:
        return _ddg_bs4_parse(html)
    else:
        return _ddg_regex_parse(html)


def _ddg_bs4_parse(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    items: list[str] = []

    for result_div in soup.select("div.result.results_links_deep"):
        title_tag   = result_div.select_one("a.result__a")
        snippet_tag = result_div.select_one("a.result__snippet")

        title   = title_tag.get_text(strip=True)   if title_tag   else ""
        snippet = snippet_tag.get_text(strip=True) if snippet_tag else ""

        if snippet and len(snippet) > 20:
            entry = f"{title}: {snippet}" if title else snippet
            items.append(entry)

        if len(items) >= 6:
            break

    if not items:
        for span in soup.select(".result__body, .result-snippet, span.result__snippet"):
            text = span.get_text(strip=True)
            if text and len(text) > 20:
                items.append(text)
            if len(items) >= 6:
                break

    if not items:
        logger.debug("DDG BS4 parse: no items found")
        return ""

    return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


def _ddg_regex_parse(html: str) -> str:
    """Regex-based fallback parser for DDG HTML."""
    snippets = re.findall(
        r'class="result__snippet"[^>]*>(.*?)</a>',
        html, re.DOTALL | re.IGNORECASE
    )
    items = []
    for raw in snippets:
        text = re.sub(r'<[^>]+>', '', raw).strip()
        text = _decode_entities(text)
        if text and len(text) > 20:
            items.append(text)
        if len(items) >= 6:
            break

    if not items:
        return ""
    return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 3 — Fetch body of top result pages  (original — preserved)
# ═════════════════════════════════════════════════════════════════════════════

def _fetch_top_pages(query: str, n: int = 5) -> str:
    urls = _get_urls_from_ddg(query, n)
    if not urls:
        return ""

    parts: list[str] = []
    for url in urls[:_MAX_PAGES]:
        text = _extract_page_text(url)
        if text:
            parts.append(text)
        time.sleep(0.4)

    return "\n\n---\n\n".join(parts)


def _get_urls_from_ddg(query: str, n: int) -> list[str]:
    """Extract actual result URLs from DDG HTML page."""
    url = f"https://html.duckduckgo.com/html/?q={quote_plus(query)}"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_SCRAPE_TIMEOUT)
        if resp.status_code != 200:
            return []
    except Exception as exc:
        logger.debug("DDG URL fetch failed: %s", exc)
        return []

    urls: list[str] = []
    if _BS4_OK:
        soup = BeautifulSoup(resp.text, "html.parser")
        for a in soup.select("a.result__a"):
            href = a.get("href", "")
            real = _extract_real_url(href)
            if real and _is_fetchable(real):
                urls.append(real)
            if len(urls) >= n:
                break
    else:
        for href in re.findall(r'href="([^"]+)"', resp.text):
            real = _extract_real_url(href)
            if real and _is_fetchable(real):
                urls.append(real)
            if len(urls) >= n:
                break

    logger.debug("Extracted %d fetchable URLs from DDG", len(urls))
    return urls


def _extract_real_url(href: str) -> str:
    """
    DDG sometimes uses redirect URLs like:
      //duckduckgo.com/l/?uddg=https%3A%2F%2Fexample.com&rut=...
    Extract the real destination URL.
    """
    if not href:
        return ""
    if href.startswith("http"):
        return href
    m = re.search(r'uddg=([^&]+)', href)
    if m:
        return unquote(m.group(1))
    return ""


def _extract_page_text(url: str) -> str:
    """Fetch a URL and return clean text content. Returns "" on failure."""
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_SCRAPE_TIMEOUT, allow_redirects=True)
        if resp.status_code != 200:
            return ""
        ctype = resp.headers.get("Content-Type", "")
        if "text" not in ctype:
            return ""

        html = resp.text
        if _BS4_OK:
            text = _bs4_page_text(html)
        else:
            text = _regex_page_text(html)

        text = re.sub(r'[ \t]{2,}', ' ', text)
        text = re.sub(r'\n{3,}', '\n\n', text).strip()
        text = text[:_MAX_PAGE_CHARS]

        if len(text) < 100:
            return ""
        logger.debug("Fetched %s → %d chars", url[:60], len(text))
        return text

    except Exception as exc:
        logger.debug("Page fetch failed (%s): %s", url[:50], exc)
        return ""


def _bs4_page_text(html: str) -> str:
    soup = BeautifulSoup(html, "html.parser")
    for tag in soup(["script", "style", "nav", "header", "footer",
                      "aside", "form", "noscript", "iframe", "ads"]):
        tag.decompose()
    for sel in ["article", "main", '[role="main"]',
                 ".article-body", ".post-content", "#content", ".content"]:
        el = soup.select_one(sel)
        if el:
            return el.get_text(separator="\n", strip=True)
    return soup.get_text(separator="\n", strip=True)


def _regex_page_text(html: str) -> str:
    html = re.sub(r'<(script|style|nav|header|footer)[^>]*>.*?</\1>',
                  ' ', html, flags=re.DOTALL | re.IGNORECASE)
    html = re.sub(r'<[^>]+>', ' ', html)
    return _decode_entities(html)


# ═════════════════════════════════════════════════════════════════════════════
# Strategy 4 — Google SERP fallback  (original — preserved)
# ═════════════════════════════════════════════════════════════════════════════

def _google_serp_snippets(query: str) -> str:
    """Scrape Google search result snippets as a last resort."""
    url = f"https://www.google.com/search?q={quote_plus(query)}&hl=en&num=8"
    try:
        resp = requests.get(url, headers=_HEADERS, timeout=_SCRAPE_TIMEOUT)
        if resp.status_code != 200:
            return ""
    except Exception as exc:
        logger.debug("Google SERP failed: %s", exc)
        return ""

    if not _BS4_OK:
        return ""

    soup = BeautifulSoup(resp.text, "html.parser")
    items: list[str] = []

    selectors = [
        "div.VwiC3b",
        "span.hgKElc",
        "div.s3v9rd",
        "div[data-sncf]",
        "div.BNeawe",
    ]

    for sel in selectors:
        for el in soup.select(sel):
            text = el.get_text(strip=True)
            if text and len(text) > 30 and text not in items:
                items.append(text)
            if len(items) >= 6:
                break
        if len(items) >= 3:
            break

    if not items:
        return ""
    return "\n\n".join(f"{i+1}. {item}" for i, item in enumerate(items))


# ═════════════════════════════════════════════════════════════════════════════
# Helpers  (original — preserved)
# ═════════════════════════════════════════════════════════════════════════════

def _is_fetchable(url: str) -> bool:
    skip = (
        "youtube.com", "youtu.be", "twitter.com", "x.com",
        "instagram.com", "facebook.com", "tiktok.com",
        ".pdf", ".jpg", ".png", ".gif", ".mp4", ".mp3",
        "accounts.google", "duckduckgo.com",
    )
    u = url.lower()
    return url.startswith("http") and not any(s in u for s in skip)


def _decode_entities(text: str) -> str:
    for ent, ch in [
        ("&amp;", "&"), ("&lt;", "<"), ("&gt;", ">"),
        ("&nbsp;", " "), ("&#39;", "'"), ("&quot;", '"'),
        ("&#x27;", "'"), ("&#x2F;", "/"),
    ]:
        text = text.replace(ent, ch)
    return text
