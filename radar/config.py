"""Configuration loaded from YAML."""

from __future__ import annotations

from dataclasses import dataclass, field
from pathlib import Path

import yaml

# Shenzhen + its districts / new areas. Keep this list short and obvious.
DEFAULT_CITY_KEYWORDS = [
    "深圳",
    "福田",
    "南山",
    "罗湖",
    "宝安",
    "龙岗",
    "龙华",
    "坪山",
    "光明",
    "盐田",
    "大鹏",
    "前海",
]

DEFAULT_INCLUDE_KEYWORDS = ["实习", "继任", "急招", "内推", "招聘"]
DEFAULT_EXCLUDE_KEYWORDS = ["已招满"]


@dataclass
class FeedConfig:
    name: str
    url: str
    source: str = "wechat"


@dataclass
class Config:
    city: str = "深圳"
    city_keywords: list[str] = field(default_factory=lambda: list(DEFAULT_CITY_KEYWORDS))
    include_keywords: list[str] = field(
        default_factory=lambda: list(DEFAULT_INCLUDE_KEYWORDS)
    )
    exclude_keywords: list[str] = field(
        default_factory=lambda: list(DEFAULT_EXCLUDE_KEYWORDS)
    )
    feeds: list[FeedConfig] = field(default_factory=list)
    timeout: float = 30.0


def load_config(path: str | Path) -> Config:
    """Load a YAML config file.

    Unknown keys are ignored; missing keys fall back to the defaults above.
    """
    raw = yaml.safe_load(Path(path).read_text(encoding="utf-8")) or {}
    if not isinstance(raw, dict):
        raise ValueError(f"config must be a mapping: {path}")

    feeds = [
        FeedConfig(
            name=str(item.get("name", item.get("url", ""))),
            url=str(item["url"]),
            source=str(item.get("source", "wechat")),
        )
        for item in raw.get("feeds", [])
        if isinstance(item, dict) and item.get("url")
    ]

    return Config(
        city=raw.get("city", "深圳"),
        city_keywords=list(raw.get("city_keywords") or DEFAULT_CITY_KEYWORDS),
        include_keywords=list(raw.get("include_keywords") or DEFAULT_INCLUDE_KEYWORDS),
        exclude_keywords=list(raw.get("exclude_keywords") or DEFAULT_EXCLUDE_KEYWORDS),
        feeds=feeds,
        timeout=float(raw.get("timeout", 30.0)),
    )
