"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import sys

from .config import load_config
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
    return parser


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    if args.command == "fetch":
        try:
            config = load_config(args.config)
        except FileNotFoundError:
            print(
                f"找不到配置文件：{args.config}\n"
                "请把 config.example.yaml 复制为 config.yaml，并填入 RSS 地址。",
                file=sys.stderr,
            )
            return 2
        if not config.feeds:
            print(
                "没有配置任何 feeds：请把 config.example.yaml 复制为 config.yaml，并填入 RSS 地址。",
                file=sys.stderr,
            )
            return 2

        hits = run(config, limit=args.limit)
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

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
