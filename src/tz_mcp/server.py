"""MCP server: unofficial read-only access to tz.de, the
Münchner tz — the Munich tabloid (Ippen group), the Munich
household name — via its official RSS feeds (no key, no
login) and article pages (full text from the
server-rendered <article> paragraphs)."""
from __future__ import annotations

import json
import sys
from datetime import datetime, timezone

from mcp.server.fastmcp import FastMCP

from . import domain as _dom
from . import http as _http

INSTRUCTIONS = """\
Unofficial read-only MCP server for tz.de, the Münchner tz
— the Munich tabloid (Ippen group), the Munich household
name — via its official RSS feeds (no key, no login) and
article pages. The latest news (the main feed, 40 items,
newest first), news by section (politik, sport, muenchen,
bayern, deutschland, welt, wirtschaft, stars, tv, digital,
gesundheit, reise, geld, meinung, verbraucher, auto — the
sixteen section feeds, 40 items each, reise 27), keyword
search across the main + section feeds (title + teaser +
section + author), news by author (the feeds' dc:creator
field), the sections directory, and full article text (the
server-rendered <article> paragraphs — a Wissen article
sampled 32 paragraphs / ~900 words, a Stars article 10
paragraphs / ~350 words — with the Von byline, the
share-widget JavaScript blob and promo paragraphs filtered
out; the teaser comes from the page's meta description).
Feed items carry an author (dc:creator, on 13 of the 40
main-feed items) and an image (media:thumbnail, 1200x675,
on all items); they carry no category, so the section comes
from the link path. No JSON-LD articleBody exists on tz.de
pages; the date comes from the <time datetime> tag. No video
pages were found in any feed. No paywalled article could be
sampled (no "tz+" marker and no dataLayer isPaywallContent
flag on either sampled article) — a paywalled page, if one
appears, returns paywalled=true with the teaser only, never
fabricated text. Built by Mohammad Abbasi \
(mohammad-abbasi-sh) — https://almanibama.ir · https://mabbasi.ir \
— Germany MCP factory.\
"""


_SOURCE = "tz.de"
_DISCLAIMER = "Unofficial read-only data from tz.de's public RSS feeds and article pages; verify on the site before acting on it."


def _envelope() -> dict:
    return {
        "fetched_at": datetime.now(timezone.utc).isoformat(),
        "source": _SOURCE,
        "disclaimer": _DISCLAIMER,
    }


def _ok(payload: dict) -> str:
    return json.dumps({**_envelope(), **payload}, ensure_ascii=False)


def _err(e: Exception) -> str:
    return _ok({"error": str(e)})


mcp = FastMCP("tz-mcp", instructions=INSTRUCTIONS)


def _feed_items(url: str) -> dict:
    parsed = _dom.parse_rss(_http.fetch_feed(url))
    merged = _dom.dedupe_sort(parsed["items"])
    return {
        "feed_title": parsed["feed_title"],
        "total_results": len(merged),
        "items": merged,
    }


def _feed_page(url: str, limit: int) -> dict:
    data = _feed_items(url)
    return {
        "feed_title": data["feed_title"],
        "total_results": data["total_results"],
        "count": min(limit, data["total_results"]),
        "items": data["items"][:limit],
    }


def _search_all_feeds() -> list:
    all_items: list = []
    for url in _dom.SEARCH_FEEDS:
        all_items.extend(_feed_items(url)["items"])
    return _dom.dedupe_sort(all_items)


@mcp.tool()
def tz_latest(limit: int = 10) -> str:
    """Top tz.de news (the official main RSS feed, 40 items),
    newest first. limit: 1..40 (default 10). Every item carries
    a title, a per-article link for tz_get_article, a teaser,
    the section (from the link path: politik, sport, muenchen,
    bayern, deutschland, welt, wirtschaft, stars, tv, digital,
    gesundheit, reise, geld, meinung, verbraucher, auto), the
    author (dc:creator — empty on about two thirds of the
    items), an image URL (media:thumbnail, 1200x675) and
    publish time. The feed carries no category."""
    try:
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.MAIN_FEED, lim)
    except (_http.TzError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def tz_section(section: str, limit: int = 10) -> str:
    """Latest tz.de news from one section (the official
    section RSS feed, 40 items — reise 27).
    section: "politik", "sport", "muenchen", "bayern",
    "deutschland", "welt", "wirtschaft", "stars", "tv",
    "digital", "gesundheit", "reise", "geld", "meinung",
    "verbraucher" or "auto". wetter is NOT a section (its
    feed returns HTTP 200 but carries 0 items).
    limit: 1..40 (default 10). Same item shape as
    tz_latest."""
    try:
        if not (section or "").strip():
            return _ok({"error": "section must not be empty"})
        key = _dom.validate_section(section)
        lim = _dom.validate_limit(limit)
        out = _feed_page(_dom.SECTION_FEEDS[key], lim)
        out["section"] = _dom.SECTION_LABELS[key]
    except (_http.TzError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def tz_search_news(query: str, limit: int = 10) -> str:
    """Search tz.de news by keyword (title + teaser + section
    + author) across the official main RSS feed and the sixteen
    section feeds. query: free text, e.g. "München" or
    "Bayern". limit: 1..40 (default 10). Newest first,
    de-duplicated by link."""
    try:
        if not (query or "").strip():
            return _ok({"error": "query must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.search_items(merged, query.strip())
        out = {
            "query": query.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.TzError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def tz_by_author(author: str, limit: int = 10) -> str:
    """Latest tz.de news by one author (the feeds'
    dc:creator field) across the official main RSS feed and the
    sixteen section feeds. author: free text, e.g. "Timo Keck"
    (substring match, case-insensitive). limit: 1..40
    (default 10). Newest first, de-duplicated by link. About
    two thirds of the feed items carry no author, so those
    never match."""
    try:
        if not (author or "").strip():
            return _ok({"error": "author must not be empty"})
        lim = _dom.validate_limit(limit)
        merged = _search_all_feeds()
        found = _dom.filter_by_author(merged, author.strip())
        out = {
            "author": author.strip(),
            "total_results": len(found),
            "count": min(lim, len(found)),
            "items": found[:lim],
        }
    except (_http.TzError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def tz_sections() -> str:
    """The tz.de sections with their official RSS feed URLs
    — politik, sport, muenchen, bayern, deutschland, welt,
    wirtschaft, stars, tv, digital, gesundheit, reise, geld,
    meinung, verbraucher, auto. Use tz_section to read one section's
    stories. (Static directory: the feeds carry no category
    data to derive this from live.)"""
    out = {
        "total_results": len(_dom.sections_directory()),
        "count": len(_dom.sections_directory()),
        "sections": _dom.sections_directory(),
    }
    return _ok(out)


@mcp.tool()
def tz_get_article(url: str) -> str:
    """Full text of one tz.de article page (the
    server-rendered <article> paragraphs — the Von byline,
    the share-widget JavaScript blob and promo paragraphs are
    filtered out; the teaser comes from the page's meta
    description). url: a tz.de article URL, e.g. from tz_latest
    (/wissen/<slug>-zr-<id>.html). Returns title,
    publish time, author ("" on agency pieces without a byline),
    section, body text and its word count. tz.de pages carry
    no JSON-LD articleBody. A paywalled page, if one appears,
    returns paywalled=true with the teaser only — never
    fabricated text. Feed URLs, the home page and off-site links
    are refused. Nothing is ever fabricated."""
    try:
        if not (url or "").strip():
            return _ok({"error": "url must not be empty"})
        url = url.strip()
        article = _dom.parse_article(_http.fetch_article(url), url)
        note = ""
        if article["paywalled"]:
            note = (
                "This article is paywalled (tz+): only the "
                "teaser is available, the full text is not."
            )
        out = {
            "url": url,
            "title": article["title"],
            "author": article["author"],
            "published": article["published"],
            "section": article["section"],
            "kind": article["kind"],
            "teaser_only": article["teaser_only"],
            "paywalled": article["paywalled"],
            "word_count": article["word_count"],
            "body": article["body"],
            "description": article["description"],
            "note": note,
        }
    except (_http.TzError, ValueError) as e:
        return _err(e)
    return _ok(out)


@mcp.tool()
def tz_health() -> str:
    """Check whether the tz.de RSS feed is reachable right now.

    Returns status ok (HTTP 200), blocked (HTTP 403/429 — bot wall
    or rate limit) or error, plus the HTTP status and the probed
    URL. One polite request; it does not fetch any listings."""
    return _ok(_http.health_check())


def main() -> None:
    mcp.run()


if __name__ == "__main__":
    sys.exit(main())
