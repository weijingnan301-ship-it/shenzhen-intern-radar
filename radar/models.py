"""Core data structures."""

from __future__ import annotations

from dataclasses import asdict, dataclass, field


@dataclass
class Post:
    """One candidate post collected from a source feed."""

    source: str = "wechat"
    feed: str = ""
    title: str = ""
    link: str = ""
    summary: str = ""
    published: str | None = None
    guid: str | None = None

    # filled in by the keyword filter
    score: float = 0.0
    matched: list[str] = field(default_factory=list)

    def to_dict(self) -> dict:
        return asdict(self)

    def text(self) -> str:
        """Plain text used for keyword matching."""
        return f"{self.title}\n{self.summary}"
