"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys

from .analysis import analyze_posts
from .config import Config, load_config
from .llm import llm_from_env
from .pipeline import run


def _build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(
        prog="radar", description="深圳实习/继任工作机会监控 (MVP)"
    )
    sub = parser.add_subparsers(dest="command", required=True)

    fetch = sub.add_parser("fetch", help="抓取所有公众号 RSS，关键词过滤后输出")
    fetch.add_argument("--config", default="config.yaml", help="配置文件路径")
    fetch.add_argument("--json", action="store_true", help="输出 JSON")
    fetch.add_argument("--limit", type=int, default=None, help="只输出前 N 条")

    analyze = sub.add_parser(
        "analyze", help="抓取 → 过滤 → DeepSeek 结构化 + 四维打分 + 可信度"
    )
    analyze.add_argument("--config", default="config.yaml", help="配置文件路径")
    analyze.add_argument("--json", action="store_true", help="输出 JSON")
    analyze.add_argument("--limit", type=int, default=None, help="只分析前 N 条")

    return parser


def _load_config(path: str) -> Config | None:
    try:
        config = load_config(path)
    except FileNotFoundError:
        print(
            f"找不到配置文件：{path}\n"
            "请把 config.example.yaml 复制为 config.yaml，并填入 RSS 地址。",
            file=sys.stderr,
        )
        return None
    if not config.feeds:
        print(
            "没有配置任何 feeds：请把 config.example.yaml 复制为 config.yaml，并填入 RSS 地址。",
            file=sys.stderr,
        )
        return None
    return config


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    config = _load_config(args.config)
    if config is None:
        return 2

    hits = run(config, limit=args.limit)

    if args.command == "fetch":
        if args.json:
            print(json.dumps([p.to_dict() for p in hits], ensure_ascii=False, indent=2))
        else:
            print(f"共 {len(hits)} 条命中：\n")
            for i, post in enumerate(hits, 1):
                print(f"{i}. [{post.score}] {post.title}")
                print(f"   {post.feed} · {post.published or ''}")
                print(f"   {post.link}")
                print()
        return 0

    if args.command == "analyze":
        llm = llm_from_env()
        if llm is None:
            print(
                "没有找到 DEEPSEEK_API_KEY：请把 .env.example 复制为 .env 并填入 key 后再运行。",
                file=sys.stderr,
            )
            return 2
        results = analyze_posts(hits, llm.chat_json)
        if args.json:
            print(json.dumps([r.to_dict() for r in results], ensure_ascii=False, indent=2))
        else:
            print(f"共分析 {len(results)} 条：\n")
            for i, item in enumerate(results, 1):
                print(
                    f"{i}. [{item.total:.2f}/5 · 可信度 {item.trust_level}] {item.title}"
                )
                print(
                    f"   {item.company} · {item.role} · {item.location} · {item.salary}"
                )
                if item.summary:
                    print(f"   {item.summary}")
                if item.trust_reasons:
                    print(f"   可信度理由：{'；'.join(item.trust_reasons)}")
                print(f"   {item.link}")
                print()
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
