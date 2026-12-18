"""Feishu (Lark) custom-bot webhook notification."""

from __future__ import annotations

import os

import httpx
from dotenv import load_dotenv

TIMEOUT = 30.0


class NotifyError(RuntimeError):
    """Raised when the webhook rejects the message or the request fails."""


def send_feishu(webhook: str, text: str, timeout: float = TIMEOUT) -> None:
    """Send a plain-text message to a Feishu custom-bot webhook."""
    payload = {"msg_type": "text", "content": {"text": text}}
    try:
        response = httpx.post(webhook, json=payload, timeout=timeout)
        response.raise_for_status()
        data = response.json()
    except httpx.HTTPError as exc:
        raise NotifyError(f"飞书请求失败: {exc}") from exc
    except ValueError as exc:
        raise NotifyError("飞书返回不是 JSON") from exc

    # 飞书自定义机器人的成功返回通常是 {"code": 0, "msg": "success", ...}
    code = data.get("code", data.get("StatusCode", 0)) if isinstance(data, dict) else None
    if code not in (0, None):
        raise NotifyError(f"飞书返回错误: {data}")


def feishu_webhook_from_env() -> str | None:
    load_dotenv()
    webhook = os.environ.get("FEISHU_WEBHOOK", "").strip()
    return webhook or None
