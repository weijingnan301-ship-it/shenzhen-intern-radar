"""Command line entry point."""

from __future__ import annotations

import argparse
import json
import os
import sys

from dotenv import load_dotenv

from .analysis import analyze_posts
from .config import Config, load_config
from .digest import build_digest
from .llm import llm_from_env
from .notify import NotifyError, feishu_webhook_from_env, send_feishu
from .pipeline import run
from .sources.rss import fetch_feed
from .state import load_seen, post_key, save_seen, split_new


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

    push = sub.add_parser("push", help="抓取 → 过滤 → LLM 分析 → 飞书推送")
    push.add_argument("--config", default="config.yaml", help="配置文件路径")
    push.add_argument("--limit", type=int, default=None, help="只推送前 N 条")
    push.add_argument("--dry-run", action="store_true", help="只打印 digest，不发送飞书")
    push.add_argument(
        "--state",
        default="data/seen.json",
        help="已推送的链接记录，避免每天重复推送（默认 data/seen.json）",
    )

    doctor = sub.add_parser("doctor", help="体检：检查 feeds 是否可达、密钥是否已配置")
    doctor.add_argument("--config", default="config.yaml", help="配置文件路径")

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


def _diagnose(config: Config) -> int:
    """Check feed reachability and environment; never calls the LLM or Feishu."""
    load_dotenv()
    ok = True
    print(f"feeds：{len(config.feeds)} 个")
    for feed in config.feeds:
        try:
            posts = fetch_feed(feed, timeout=min(config.timeout, 15.0))
        except Exception as exc:  # noqa: BLE001 - report any fetch failure
            ok = False
            print(f"  [失败] {feed.name}: {type(exc).__name__}: {exc}")
            continue
        print(f"  [正常] {feed.name}: {len(posts)} 条")
    for var in ("DEEPSEEK_API_KEY", "FEISHU_WEBHOOK"):
        value = os.environ.get(var, "").strip()
        print(f"{var}: {'已设置' if value else '未设置'}")
        if not value:
            ok = False
    return 0 if ok else 1


def main(argv: list[str] | None = None) -> int:
    args = _build_parser().parse_args(argv)

    config = _load_config(args.config)
    if config is None:
        return 2

    if args.command == "doctor":
        return _diagnose(config)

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

    if args.command == "push":
        llm = llm_from_env()
        if llm is None:
            print(
                "没有找到 DEEPSEEK_API_KEY：请把 .env.example 复制为 .env 并填入 key 后再运行。",
                file=sys.stderr,
            )
            return 2
        results = analyze_posts(hits, llm.chat_json)
        seen = load_seen(args.state)
        new_results, skipped = split_new(results, seen)
        if not new_results:
            print(
                f"没有新的命中（已跳过 {len(skipped)} 条已推送过的），不重复推送。"
            )
            return 0
        digest = build_digest(new_results)
        if args.dry_run:
            print(digest)
            return 0
        webhook = feishu_webhook_from_env()
        if not webhook:
            print(
                "没有找到 FEISHU_WEBHOOK：请在 .env 中填入飞书机器人 webhook。",
                file=sys.stderr,
            )
            return 2
        try:
            send_feishu(webhook, digest)
        except NotifyError as exc:
            print(f"飞书推送失败：{exc}", file=sys.stderr)
            return 1

        # Only remember posts after Feishu accepted them, so a failed send is retried.
        seen.update(post_key(item) for item in new_results)
        save_seen(seen, args.state)
        print(f"已推送 {len(new_results)} 条到飞书（跳过 {len(skipped)} 条已推送过的）。")
        return 0

    return 0


if __name__ == "__main__":
    raise SystemExit(main())
