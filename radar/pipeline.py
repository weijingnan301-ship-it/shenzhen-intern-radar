"""Stage-1 pipeline: fetch RSS feeds -> keyword filter."""

from __future__ import annotations

import sys

from .config import Config
from .filters import filter_posts
from .models import Post
from .sources.rss import fetch_feed


def collect(config: Config) -> list[Post]:
    posts: list[Post] = []
    for feed in config.feeds:
        try:
            posts.extend(fetch_feed(feed, timeout=config.timeout))
        except Exception as exc:  # noqa: BLE001 - one bad feed must not kill the run
            print(f"[warn] 跳过 {feed.name}: {exc}", file=sys.stderr)
    return posts


def run(config: Config, limit: int | None = None) -> list[Post]:
    kept = filter_posts(collect(config), config)
    if limit is not None:
        kept = kept[:limit]
    return kept
