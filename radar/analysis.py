"""Stage 2: LLM structured extraction + four-dimension scoring + trust grading."""

from __future__ import annotations

import sys
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

from .models import Post

DIMENSIONS = ("company", "salary", "location", "urgency")
DIMENSION_LABELS = {
    "company": "公司",
    "salary": "薪资",
    "location": "地点",
    "urgency": "急迫度",
}
WEIGHTS = {"company": 0.35, "salary": 0.25, "location": 0.20, "urgency": 0.20}

# 规则兜底：命中这些词，可信度直接降为 C（疑似诈骗 / 违规收费）
RISK_KEYWORDS = [
    "押金",
    "培训费",
    "报名费",
    "先交钱",
    "先缴费",
    "转账",
    "刷单",
    "高薪无门槛",
    "零门槛",
    "身份证号",
    "银行卡号",
    "验证码",
]

SYSTEM_PROMPT = """你是一个中文招聘信息结构化与筛选助手。
输入是一条来自公众号的招聘/继任帖。请只输出一个 JSON 对象，不要输出任何其他文字。

字段要求：
- company: 公司/机构名称，没写就填 "未知"
- role: 岗位名称
- location: 工作地点（尽量精确到区）
- salary: 薪资/津贴，没写就填 "未知"
- urgency: "急招" | "常规" | "未知"
- contact: 联系方式（邮箱/微信/链接），没有就填 ""
- is_internship: true/false
- is_succession: true/false
- scores: {"company": 0-5, "salary": 0-5, "location": 0-5, "urgency": 0-5}
    company = 公司平台/知名度；salary = 薪资吸引力；location = 深圳通勤便利；urgency = 急迫度（急招/继任越高）
    信息不足的维度给 2 分
- trust: {"level": "A|B|C", "reasons": ["中文简短理由"]}
    A = 信息完整且可核验（公司名 + 联系方式等）
    B = 正常公众号招聘/继任帖，但无法完全核验
    C = 可疑（要押金/培训费/转账、联系方式异常等）
- summary: 30 字以内的中文一句话摘要
"""

USER_TEMPLATE = """标题：{title}
来源公众号：{feed}
发布时间：{published}

正文：
{body}
"""

ChatFn = Callable[[str, str], dict[str, Any]]


@dataclass
class PostAnalysis:
    link: str = ""
    title: str = ""
    company: str = "未知"
    role: str = ""
    location: str = ""
    salary: str = "未知"
    urgency: str = ""
    contact: str = ""
    is_internship: bool = False
    is_succession: bool = False
    scores: dict[str, float] = field(default_factory=dict)
    total: float = 0.0
    trust_level: str = "B"
    trust_reasons: list[str] = field(default_factory=list)
    summary: str = ""
    raw: dict[str, Any] = field(default_factory=dict)

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)


def _clamp(value: Any, default: float = 2.0) -> float:
    try:
        number = float(value)
    except (TypeError, ValueError):
        return default
    return max(0.0, min(5.0, number))


def total_score(scores: dict[str, Any]) -> float:
    """Weighted total, 0–5. Missing dimensions default to 2 (neutral)."""
    total = sum(WEIGHTS[key] * _clamp(scores.get(key)) for key in DIMENSIONS)
    return round(total, 2)


def risk_hits(text: str) -> list[str]:
    return [word for word in RISK_KEYWORDS if word in text]


def build_user_prompt(post: Post) -> str:
    return USER_TEMPLATE.format(
        title=post.title,
        feed=post.feed or "未知",
        published=post.published or "未知",
        body=(post.summary or "")[:2000],
    )


def analysis_from_llm(post: Post, data: dict[str, Any]) -> PostAnalysis:
    raw_scores = data.get("scores") if isinstance(data.get("scores"), dict) else {}
    scores = {key: _clamp(raw_scores.get(key)) for key in DIMENSIONS}

    trust = data.get("trust") if isinstance(data.get("trust"), dict) else {}
    level = str(trust.get("level", "B")).upper()
    if level not in ("A", "B", "C"):
        level = "B"
    reasons = [str(item) for item in (trust.get("reasons") or []) if str(item).strip()]

    analysis = PostAnalysis(
        link=post.link,
        title=post.title,
        company=str(data.get("company") or "未知"),
        role=str(data.get("role") or ""),
        location=str(data.get("location") or ""),
        salary=str(data.get("salary") or "未知"),
        urgency=str(data.get("urgency") or "未知"),
        contact=str(data.get("contact") or ""),
        is_internship=bool(data.get("is_internship", False)),
        is_succession=bool(data.get("is_succession", False)),
        scores=scores,
        total=total_score(scores),
        trust_level=level,
        trust_reasons=reasons,
        summary=str(data.get("summary") or ""),
        raw=data,
    )

    # 规则兜底：命中风险词 → 直接 C；没有可核验要素 → 不能给 A。
    hits = risk_hits(post.text())
    if hits:
        analysis.trust_level = "C"
        analysis.trust_reasons = ["命中风险词：" + "、".join(hits)] + reasons
    elif analysis.trust_level == "A" and not (
        analysis.company not in ("", "未知") and analysis.contact.strip()
    ):
        analysis.trust_level = "B"
        analysis.trust_reasons = reasons + ["缺少可核验要素（公司名+联系方式），降为 B"]

    return analysis


def analyze_post(post: Post, chat: ChatFn) -> PostAnalysis:
    data = chat(SYSTEM_PROMPT, build_user_prompt(post))
    return analysis_from_llm(post, data)


def analyze_posts(posts: list[Post], chat: ChatFn) -> list[PostAnalysis]:
    results: list[PostAnalysis] = []
    for post in posts:
        try:
            results.append(analyze_post(post, chat))
        except Exception as exc:  # noqa: BLE001 - one bad post must not kill the run
            print(f"[warn] LLM 分析失败 {post.link or post.title}: {exc}", file=sys.stderr)
    results.sort(key=lambda item: (-item.total, item.title))
    return results
