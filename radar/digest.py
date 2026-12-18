"""Plain-text daily digest built from Stage-2 analyses."""

from __future__ import annotations

from .analysis import PostAnalysis

DEFAULT_HEADING = "深圳实习/继任雷达 · 今日"


def build_digest(
    analyses: list[PostAnalysis], heading: str = DEFAULT_HEADING
) -> str:
    if not analyses:
        return f"{heading}\n今天没有新的命中。"

    lines = [f"{heading} {len(analyses)} 条", ""]
    for i, item in enumerate(analyses, 1):
        lines.append(
            f"{i}. [{item.total:.2f}/5 · 可信度 {item.trust_level}] {item.title}"
        )
        meta = " · ".join(
            part for part in (item.company, item.role, item.location, item.salary) if part
        )
        if meta:
            lines.append(f"   {meta}")
        if item.summary:
            lines.append(f"   {item.summary}")
        if item.trust_reasons:
            lines.append(f"   可信度理由：{'；'.join(item.trust_reasons)}")
        if item.link:
            lines.append(f"   {item.link}")
        lines.append("")

    return "\n".join(lines).rstrip() + "\n"
