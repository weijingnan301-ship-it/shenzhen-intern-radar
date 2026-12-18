"""Keyword-based filtering and cheap ranking (MVP stage 1)."""

from __future__ import annotations

from .config import Config
from .models import Post


def _hits(text: str, keywords: list[str]) -> list[str]:
    return [kw for kw in keywords if kw and kw in text]


def score_post(post: Post, config: Config) -> Post | None:
    """Return the post with ``score``/``matched`` filled, or None if filtered.

    A post must mention Shenzhen (or one of its districts) AND at least one
    job keyword, and must not contain an exclude keyword.
    """
    text = post.text()
    city_hits = _hits(text, config.city_keywords)
    if not city_hits:
        return None

    include_hits = _hits(text, config.include_keywords)
    if not include_hits:
        return None

    if _hits(text, config.exclude_keywords):
        return None

    title_hits = [kw for kw in include_hits if kw in post.title]

    # Ranking heuristic: title hits count more than body hits.
    score = 1.0
    score += 2.0 * len(title_hits)
    score += 0.5 * (len(include_hits) - len(title_hits))
    if any(kw in post.title for kw in city_hits):
        score += 1.0

    post.score = round(score, 2)
    post.matched = city_hits + include_hits
    return post


def filter_posts(posts: list[Post], config: Config) -> list[Post]:
    kept: list[Post] = []
    for post in posts:
        scored = score_post(post, config)
        if scored is not None:
            kept.append(scored)
    kept.sort(key=lambda p: (-p.score, p.published or "", p.title))
    return kept
