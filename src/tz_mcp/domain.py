"""Domain logic: shape tz.de's official RSS feeds and article pages
into compact dicts (stdlib only).

Data source: the official tz RSS feeds (no
key, no login) — main feed https://www.tz.de/rssfeed.rdf
(40 items, newest first, channel title "tz - tz") and the
sixteen section feeds https://www.tz.de/<section>/rssfeed.rdf
(40 items each — reise 27: politik, sport, muenchen, bayern,
deutschland, welt, wirtschaft, stars, tv, digital,
gesundheit, reise, geld, meinung, verbraucher, auto) — plus
article pages, whose full text comes from the server-rendered
<article> paragraphs (verified live 2026-12-04: a Wissen
article yields 32 body paragraphs / ~900 words, a Stars
article 10 body paragraphs / ~350 words).

Honest limitations (verified live 2026-12-04):
- The feeds carry NO <category> tags — the section is derived
  from the link path (/politik/, /sport/fussball/, ...).
- Feed items DO carry an author (dc:creator, on 13 of the 40
  main-feed items) and an image (media:thumbnail, 1200x675,
  on all 40) — both are exposed on the item.
- Article pages carry NO JSON-LD articleBody (only a WebPage
  block on both sampled pages) — the body is read from the
  <article> paragraphs. The chrome paragraphs are dropped:
  the "Von: ..." / "Von ..." byline (kept as the author —
  "Von: Timo Keck" at the top on one page, "Von Gretchen
  Reynolds." at the bottom on the other), the
  "KommentareDruckenTeilen..." share-widget JavaScript blob
  (which on tz is MERGED into the first <p> together with the
  image caption and the lede — the whole paragraph is dropped;
  the teaser comes from the page's meta description instead),
  a washingtonpost.com "Qualitäts-Ticket" promo paragraph
  and a newsletter promo paragraph ("Unser Newsletter
  versorgt Sie jeden Abend ..."). The cooperation credit
  ("Dieser Artikel entstand in Kooperation mit ..." /
  "Dieser Artikel war zuerst ... in englischer Sprache bei
  der Washingtonpost.com erschienen ...") is real article
  text and is kept. One sampled paragraph carries an inline
  gallery promo fragment ("Fotostrecke ansehen") inside
  otherwise real text — it is left as-is rather than
  surgically edited.
- The date comes from the <time datetime="...Z"> tag (ISO,
  UTC); tz pages carry NO "Stand:" date line.
- Paywall (defensive, unverified): no "tz+" marker and no
  dataLayer "isPaywallContent" flag appeared on either
  sampled article; the feeds carry no premium flag — no
  paywalled article could be sampled. The paywall branch
  (marker + empty body -> paywalled=true + teaser) is
  implemented + unit-tested with a synthetic fixture; a page
  with no usable body and no marker raises ValueError, never
  a fabricated paywall claim.
- No video pages were found in any feed (all 40 main-feed
  links end in .html) — there is no video branch.
- NOT a section: /wetter/rssfeed.rdf returns HTTP 200 but
  carries 0 items — it is not exposed as a section.
"""
from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET
from datetime import datetime, timezone
from email.utils import parsedate_to_datetime
from urllib.parse import urlparse
from zoneinfo import ZoneInfo

BASE = "https://www.tz.de"
MAIN_FEED = f"{BASE}/rssfeed.rdf"
SECTION_FEEDS = {
    "politik": f"{BASE}/politik/rssfeed.rdf",
    "sport": f"{BASE}/sport/rssfeed.rdf",
    "muenchen": f"{BASE}/muenchen/rssfeed.rdf",
    "bayern": f"{BASE}/bayern/rssfeed.rdf",
    "deutschland": f"{BASE}/deutschland/rssfeed.rdf",
    "welt": f"{BASE}/welt/rssfeed.rdf",
    "wirtschaft": f"{BASE}/wirtschaft/rssfeed.rdf",
    "stars": f"{BASE}/stars/rssfeed.rdf",
    "tv": f"{BASE}/tv/rssfeed.rdf",
    "digital": f"{BASE}/digital/rssfeed.rdf",
    "gesundheit": f"{BASE}/gesundheit/rssfeed.rdf",
    "reise": f"{BASE}/reise/rssfeed.rdf",
    "geld": f"{BASE}/geld/rssfeed.rdf",
    "meinung": f"{BASE}/meinung/rssfeed.rdf",
    "verbraucher": f"{BASE}/verbraucher/rssfeed.rdf",
    "auto": f"{BASE}/auto/rssfeed.rdf",
}
SECTION_LABELS = {
    "politik": "Politik",
    "sport": "Sport",
    "muenchen": "München",
    "bayern": "Bayern",
    "deutschland": "Deutschland",
    "welt": "Welt",
    "wirtschaft": "Wirtschaft",
    "stars": "Stars",
    "tv": "TV",
    "digital": "Digital",
    "gesundheit": "Gesundheit",
    "reise": "Reise",
    "geld": "Geld",
    "meinung": "Meinung",
    "verbraucher": "Verbraucher",
    "auto": "Auto",
}
SECTIONS = tuple(SECTION_FEEDS)
# Umlaut spelling accepted as an alias for the ASCII slug.
_SECTION_ALIASES = {"münchen": "muenchen"}
# Feeds searched by tz_search_news / tz_by_author: main +
# all section feeds (17 x 40 items — reise 27; section feeds
# carry distinct items — the main feed overlaps politik by
# only 5 of 40).
SEARCH_FEEDS = (MAIN_FEED, *SECTION_FEEDS.values())
BERLIN_TZ = ZoneInfo("Europe/Berlin")


def validate_limit(limit: int) -> int:
    """Clamp/validate the page size (feeds carry 40 items)."""
    if not 1 <= limit <= 40:
        raise ValueError(f"limit out of range: {limit} (expected 1..40)")
    return limit


def validate_section(section: str) -> str:
    """Section slug, case-insensitively: politik, sport,
    muenchen, bayern, deutschland, welt, wirtschaft, stars,
    tv, digital, gesundheit, reise, geld, meinung,
    verbraucher or auto. wetter is NOT a section: its feed
    returns HTTP 200 but carries 0 items (verified live
    2026-12-04). The umlaut spelling "München" is accepted
    as an alias for "muenchen"."""
    key = (section or "").strip().casefold()
    key = _SECTION_ALIASES.get(key, key)
    if key not in SECTION_FEEDS:
        raise ValueError(
            "unknown section: "
            f"{section!r} (expected one of {', '.join(SECTIONS)})"
        )
    return key


_TAG_RE = re.compile(r"<[^>]+>")


def _strip_tags(raw: str) -> str:
    text = _TAG_RE.sub("", raw)
    text = html.unescape(text)
    return re.sub(r"\s+", " ", text).strip()


def _rfc822(date_text: str) -> str | None:
    if not date_text:
        return None
    try:
        dt = parsedate_to_datetime(date_text.strip())
        if dt is None:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=timezone.utc)
        return dt.astimezone(timezone.utc).isoformat()
    except (ValueError, TypeError):
        return None


def _german_datetime(date_text: str) -> str | None:
    """'03.12.2026, 11:18 Uhr' or '2026-12-03 11:18' (Europe/
    Berlin) or an ISO datetime such as '2026-12-04T10:37:49Z'
    (the <time datetime> form on tz pages) -> UTC ISO string."""
    if not date_text:
        return None
    text = date_text.strip()
    if "T" in text:
        try:
            dt = datetime.fromisoformat(text.replace("Z", "+00:00"))
        except ValueError:
            return None
        if dt.tzinfo is None:
            dt = dt.replace(tzinfo=BERLIN_TZ)
        return dt.astimezone(timezone.utc).isoformat()
    for fmt in ("%d.%m.%Y, %H:%M Uhr", "%Y-%m-%d %H:%M"):
        try:
            dt = datetime.strptime(text, fmt)
        except ValueError:
            continue
        return dt.replace(tzinfo=BERLIN_TZ).astimezone(timezone.utc).isoformat()
    return None


def _local(tag: str) -> str:
    return tag.rsplit("}", 1)[-1]


def canonical_link(link: str) -> str:
    """Strip tracking query params from a feed link."""
    parsed = urlparse(link)
    return f"{parsed.scheme}://{parsed.netloc}{parsed.path}"


def _section_from_link(link: str) -> str:
    """First path segment of a tz.de article URL, e.g.
    'politik' for /politik/ukraine-....html, 'sport' for
    /sport/fussball/... — '' when there is no segment
    (e.g. the channel's home-page link)."""
    parts = [p for p in urlparse(link).path.split("/") if p]
    if not parts:
        return ""
    return parts[0].casefold()


def compact_item(item: ET.Element) -> dict | None:
    """One RSS <item>: title, canonical link, teaser (the plain-
    text description), publish time, section (from the link
    path), author (dc:creator, "" when absent) and image_url
    (media:thumbnail, "" when absent).

    Returns None for off-site links (none seen in the feeds as
    of 2026-12-04 — all 40 sampled links are tz.de — but
    the guard stays) and for the channel's own home-page link.
    """
    link = ""
    for child in item:
        if _local(child.tag) == "link" and (child.text or "").strip():
            link = canonical_link(child.text.strip())
            break
    if not link.startswith("https://www.tz.de/"):
        return None
    if urlparse(link).path.rstrip("/") in ("", "/index.html"):
        return None
    title = ""
    description = ""
    published = None
    author = ""
    image_url = ""
    for child in item:
        name = _local(child.tag)
        if name == "title":
            title = html.unescape((child.text or "").strip())
        elif name == "description":
            description = _strip_tags(child.text or "")
        elif name == "pubDate":
            published = _rfc822(child.text or "")
        elif name == "creator":
            author = html.unescape((child.text or "").strip())
        elif name == "thumbnail":
            image_url = (child.get("url") or "").strip()
    if not title:
        title = description
    return {
        "title": title,
        "link": link,
        "description": description,
        "published": published,
        "section": _section_from_link(link),
        "author": author,
        "image_url": image_url,
    }


def parse_rss(xml_text: str) -> dict:
    """Parse a tz.de RSS feed into {feed_title, count, items}.
    Raises ValueError on malformed XML or a non-RSS document."""
    try:
        root = ET.fromstring(xml_text)
    except ET.ParseError as e:
        raise ValueError(f"invalid RSS XML: {e}") from e
    if _local(root.tag) != "rss":
        raise ValueError("unexpected feed shape: no <rss> element")
    channel = root.find("channel")
    if channel is None:
        raise ValueError("unexpected feed shape: no <channel> element")
    title_elem = channel.find("title")
    feed_title = (
        html.unescape((title_elem.text or "").strip())
        if title_elem is not None
        else ""
    )
    items = []
    for item in channel.findall("item"):
        compacted = compact_item(item)
        if compacted is not None:
            items.append(compacted)
    return {
        "feed_title": feed_title,
        "count": len(items),
        "items": items,
    }


def sections_directory() -> list:
    """The sections with their official feed URLs — static (the
    feeds carry no category data to derive this from live)."""
    return [
        {
            "slug": slug,
            "label": SECTION_LABELS[slug],
            "feed": SECTION_FEEDS[slug],
        }
        for slug in SECTIONS
    ]


_H1_RE = re.compile(r"<h1[^>]*>(.*?)</h1>", re.S | re.I)
_TIME_RE = re.compile(r'<time[^>]*datetime="([^"]+)"', re.I)
_ARTICLE_OPEN_RE = re.compile(r"<article\b[^>]*>", re.S | re.I)
_META_DESC_RE = re.compile(
    r'<meta[^>]*name="description"[^>]*content="([^"]*)"',
    re.S | re.I,
)
_META_DESC_RE2 = re.compile(
    r'<meta[^>]*content="([^"]*)"[^>]*name="description"',
    re.S | re.I,
)
# Paywall markers (defensive — none seen on any sampled
# article: no "tz+" marker and no dataLayer
# "isPaywallContent" flag on either sampled page). The marker
# is the flag key + ":true" (no leading quote — the key is
# dotted, so the quote precedes "de.ippen-digital", not
# "isPaywallContent"). The bare word "Paywall" is NOT a
# marker: it appears in the dataLayer key name even on free
# pages.
_PAYWALL_MARKERS = ('isPaywallContent":true', "tz+", "idjs-Paywall")
# The share-widget JavaScript blob lives inside a <p> — it starts
# with this and contains "function(a,b)". On tz it is MERGED
# into the first <p> together with the image caption and the
# lede, so the whole paragraph is dropped (the teaser comes
# from the page's meta description instead).
_JS_BLOB_PREFIX = "KommentareDruckenTeilen"
# Promo paragraphs that live inside <article> on some pages.
_PROMO_PREFIXES = (
    "Unser Newsletter versorgt Sie",
    "Ihr Qualitäts-Ticket der",
)


def _article_block(html_text: str) -> str:
    """The <article> block, found by depth-counting <article>
    tags. Returns "" when there is no such block."""
    m = _ARTICLE_OPEN_RE.search(html_text)
    if not m:
        return ""
    start = m.start()
    depth = 0
    for mm in re.finditer(r"</?article\b", html_text[start:]):
        if mm.group(0) == "<article":
            depth += 1
        else:
            depth -= 1
            if depth == 0:
                return html_text[start:start + mm.end()]
    return html_text[start:]


def _ssr_body(html_text: str) -> tuple[str, str, str | None]:
    """Body text from the page's <article> paragraphs, in
    document order, plus the byline author and the Stand date
    (tz pages carry no Stand line — the date comes from the
    <time datetime> tag, read in parse_article).

    Drops the chrome paragraphs: "Von: <author>" or
    "Von <author>." (kept as the author — "Von: Timo Keck"
    at the top on one sampled page, "Von Gretchen Reynolds."
    at the bottom on the other), the
    "KommentareDruckenTeilen..." share-widget JavaScript blob
    (merged into the first <p> together with the caption and
    the lede — the whole paragraph is dropped) and promo
    paragraphs ("Unser Newsletter versorgt Sie jeden Abend
    ...", "Ihr Qualitäts-Ticket der washingtonpost.com ...").
    De-duplicates identical paragraphs. Returns (body, author,
    published_iso).

    Raises ValueError when no usable body paragraphs are found.
    """
    block = _article_block(html_text)
    if not block:
        raise ValueError(
            "no article text found on this page (no <article> block)"
        )
    paras: list[str] = []
    seen: set[str] = set()
    author = ""
    published = None
    for pm in re.finditer(r"<p[^>]*>(.*?)</p>", block, re.S | re.I):
        text = _strip_tags(pm.group(1))
        if not text:
            continue
        if text.startswith("Stand:"):
            parsed = _german_datetime(text[len("Stand:"):].strip())
            if parsed and not published:
                published = parsed
            continue
        if text.startswith("Von:"):
            if not author:
                author = text[len("Von:"):].strip().rstrip(".")
            continue
        if text.startswith("Von ") and len(text) < 60:
            # "Von Gretchen Reynolds." — byline at the end.
            if not author:
                author = text[len("Von "):].strip().rstrip(".")
            continue
        if text.startswith(_JS_BLOB_PREFIX) or "function(a,b)" in text:
            continue  # share-widget JS blob, not article text
        if any(text.startswith(p) for p in _PROMO_PREFIXES):
            continue  # promo paragraph inside <article>, not text
        if text in seen:
            continue  # repeated paragraph
        seen.add(text)
        paras.append(text)
    body = "\n\n".join(paras).strip()
    if not body:
        raise ValueError(
            "no article text found on this page (the <article> body is "
            "empty after filtering)"
        )
    return body, author, published


def _meta_description(html_text: str) -> str:
    for rx in (_META_DESC_RE, _META_DESC_RE2):
        m = rx.search(html_text)
        if m:
            return html.unescape(m.group(1)).strip()
    return ""


def parse_article(html_text: str, url: str = "") -> dict:
    """Extract the article from a tz.de page.

    The body comes from the <article> paragraphs (the Von
    byline, the share-widget JS blob — merged into the first
    <p> with the caption and lede, so the whole paragraph is
    dropped — and promo paragraphs are filtered out); the
    headline is the <h1>, the date the <time datetime> tag
    (ISO, UTC — tz pages carry no Stand line), the author the
    Von line ("" on agency pieces without a byline), the
    teaser the page's meta description (the lede paragraph
    is dropped with the share-widget blob). Returns
    {title, description, body, author, published, section,
    word_count, teaser_only, kind, paywalled}. Raises ValueError
    when no usable text is found and the page shows no paywall
    marker. A paywalled page (marker + empty body) returns
    paywalled=true with the teaser only, never fabricated text.
    """
    article_html = _article_block(html_text) or html_text
    h1 = _H1_RE.search(article_html)
    title = _strip_tags(h1.group(1)) if h1 else ""
    if not title:
        title_match = re.search(
            r"<title[^>]*>(.*?)</title>", html_text, re.S | re.I
        )
        if title_match:
            title = _strip_tags(title_match.group(1))
            title = re.sub(r"\s*\|\s*tz\.de.*$", "", title)
    try:
        body, author, published = _ssr_body(html_text)
    except ValueError:
        if any(m in html_text for m in _PAYWALL_MARKERS):
            teaser = _meta_description(html_text)
            return {
                "title": title,
                "description": teaser,
                "body": "",
                "author": "",
                "published": None,
                "section": _section_from_link(url),
                "word_count": 0,
                "teaser_only": True,
                "kind": "article",
                "paywalled": True,
            }
        raise
    if not published:
        time_m = _TIME_RE.search(article_html) or _TIME_RE.search(html_text)
        if time_m:
            published = _german_datetime(time_m.group(1)) or _rfc822(
                time_m.group(1)
            )
    # The teaser is the meta description (the lede paragraph
    # is dropped together with the share-widget blob it is
    # merged into); fall back to the first body paragraph.
    description = _meta_description(html_text) or (
        body.split("\n\n", 1)[0] if body else ""
    )
    return {
        "title": title,
        "description": description,
        "body": body,
        "author": author,
        "published": published,
        "section": _section_from_link(url),
        "word_count": len(body.split()),
        "teaser_only": False,
        "kind": "article",
        "paywalled": False,
    }


def search_items(items: list, query: str) -> list:
    """Case-insensitive substring match over title + description
    + section + author."""
    q = (query or "").strip().casefold()
    if not q:
        raise ValueError("query must not be empty")
    return [
        it for it in items
        if q in (it.get("title") or "").casefold()
        or q in (it.get("description") or "").casefold()
        or q in (it.get("section") or "").casefold()
        or q in (it.get("author") or "").casefold()
    ]


def filter_by_author(items: list, author: str) -> list:
    """Case-insensitive substring match over the dc:creator
    author field."""
    q = (author or "").strip().casefold()
    if not q:
        raise ValueError("author must not be empty")
    return [
        it for it in items
        if q in (it.get("author") or "").casefold()
    ]


def dedupe_sort(items: list) -> list:
    """De-duplicate by canonical link, newest first (empty publish
    time sorts last)."""
    seen: dict[str, dict] = {}
    order: list[dict] = []
    for it in items:
        if it["link"] not in seen:
            seen[it["link"]] = it
            order.append(it)
    order.sort(key=lambda it: it.get("published") or "", reverse=True)
    return order
