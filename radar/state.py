"""Persistent seen-state so the daily push doesn't repeat old posts."""

from __future__ import annotations

import json
from pathlib import Path
from typing import Iterable

from .analysis import PostAnalysis

DEFAULT_STATE_PATH = Path("data/seen.json")


def post_key(item: PostAnalysis) -> str:
    """Stable identity for an analysed post: link if present, else its title."""
    link = (item.link or "").strip()
    if link:
        return link
    return "title:" + (item.title or "").strip()


def load_seen(path: str | Path = DEFAULT_STATE_PATH) -> set[str]:
    """Read the seen-key set; a missing or corrupt file means "nothing seen"."""
    file = Path(path)
    try:
        data = json.loads(file.read_text(encoding="utf-8"))
    except (FileNotFoundError, OSError, json.JSONDecodeError):
        return set()
    if isinstance(data, dict):
        data = data.get("seen", [])
    if not isinstance(data, list):
        return set()
    return {str(x) for x in data}


def save_seen(seen: Iterable[str], path: str | Path = DEFAULT_STATE_PATH) -> None:
    file = Path(path)
    file.parent.mkdir(parents=True, exist_ok=True)
    payload = sorted(set(seen))
    file.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2), encoding="utf-8"
    )


def split_new(
    analyses: list[PostAnalysis], seen: set[str]
) -> tuple[list[PostAnalysis], list[PostAnalysis]]:
    """Return (new, already_seen), preserving order."""
    new: list[PostAnalysis] = []
    old: list[PostAnalysis] = []
    for item in analyses:
        (old if post_key(item) in seen else new).append(item)
    return new, old
