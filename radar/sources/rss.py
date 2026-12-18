"""WeChat Official Account -> RSS reader.

Reads any RSS 2.0 / Atom feed (we-mp-rss, Wechat2RSS, RSSHub, ...) and
normalises entries into :class:`radar.models.Post` objects.
"""

from __future__ import annotations

import html
import re
import xml.etree.ElementTree as ET

import httpx

from ..config import FeedConfig
from ..models import Post

_ATOM = "{http://www.w3.org/2005/Atom}"
_CONTENT_NS = "{http://purl.org/rss/1.0/modules/content/}encoded"
_TAG_RE = re.compile(r"<[^>]+>")
_SPACE_RE = re.compile(r"\s+")

USER_AGENT = "shenzhen-intern-radar/0.1"


def strip_html(value: str | None) -> str:
    """Turn an HTML snippet into a one-line plain-text summary."""
    if not value:
        return ""
    text = _TAG_RE.sub(" ", value)
    text = html.unescape(text)
    return _SPACE_RE.sub(" ", text).strip()


def _first_text(element: ET.Element, tags: tuple[str, ...]) -> str:
    for tag in tags:
        found = element.findtext(tag)
        if found:
            return found
    return ""


def parse_feed(xml_text: str, feed: FeedConfig) -> list[Post]:
    """Parse RSS 2.0 or Atom XML into Posts."""
    root = ET.fromstring(xml_text)
    posts: list[Post] = []

    if root.tag == "rss" or root.find("channel") is not None:
        channel = root.find("channel")
        if channel is None:
            return posts
        for item in channel.findall("item"):
            title = _first_text(item, ("title",))
            link = _first_text(item, ("link",))
            description = _first_text(item, ("description", _CONTENT_NS + "encoded"))
            posts.append(
                Post(
                    source=feed.source,
                    feed=feed.name,
                    title=strip_html(title),
                    link=link.strip(),
                    summary=strip_html(description),
                    published=_first_text(item, ("pubDate", "published", "updated")) or None,
                    guid=_first_text(item, ("guid", "id")) or None,
                )
            )
    elif root.tag == _ATOM + "feed":
        for entry in root.findall(_ATOM + "entry"):
            link_el = entry.find(_ATOM + "link")
            link = link_el.get("href", "") if link_el is not None else ""
            posts.append(
                Post(
                    source=feed.source,
                    feed=feed.name,
                    title=strip_html(entry.findtext(_ATOM + "title")),
                    link=link,
                    summary=strip_html(
                        entry.findtext(_ATOM + "summary")
                        or entry.findtext(_ATOM + "content")
                    ),
                    published=entry.findtext(_ATOM + "published")
                    or entry.findtext(_ATOM + "updated")
                    or None,
                    guid=entry.findtext(_ATOM + "id") or None,
                )
            )

    return posts


def fetch_feed(
    feed: FeedConfig,
    timeout: float = 30.0,
    client: httpx.Client | None = None,
) -> list[Post]:
    """Download and parse one feed."""
    owns_client = client is None
    if client is None:
        client = httpx.Client(
            timeout=timeout, follow_redirects=True, headers={"User-Agent": USER_AGENT}
        )
    try:
        response = client.get(feed.url)
        response.raise_for_status()
        return parse_feed(response.text, feed)
    finally:
        if owns_client:
            client.close()
