import pytest

from radar.analysis import PostAnalysis
from radar.digest import build_digest
from radar.notify import NotifyError, send_feishu


def make_analysis(**overrides):
    data = dict(
        link="https://example.com/1",
        title="深圳南山 招继任",
        company="示例科技",
        role="运营实习生",
        location="深圳南山",
        salary="150元/天",
        total=3.95,
        trust_level="B",
        trust_reasons=["公众号招聘帖"],
        summary="摘要",
    )
    data.update(overrides)
    return PostAnalysis(**data)


def test_build_digest_empty():
    assert "今天没有新的命中" in build_digest([])


def test_build_digest_contains_items():
    text = build_digest([make_analysis()])
    assert "深圳实习/继任雷达 · 今日 1 条" in text
    assert "3.95/5 · 可信度 B" in text
    assert "示例科技" in text
    assert "https://example.com/1" in text
    assert "公众号招聘帖" in text


class _Resp:
    def __init__(self, payload):
        self.payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self.payload


def test_send_feishu_posts_text_payload(monkeypatch):
    calls = {}

    def fake_post(url, json=None, timeout=None):
        calls["url"] = url
        calls["json"] = json
        return _Resp({"code": 0, "msg": "success"})

    monkeypatch.setattr("radar.notify.httpx.post", fake_post)
    send_feishu("https://open.feishu.cn/open-apis/bot/v2/hook/xxx", "hello")
    assert calls["json"]["msg_type"] == "text"
    assert calls["json"]["content"]["text"] == "hello"


def test_send_feishu_raises_on_error_code(monkeypatch):
    monkeypatch.setattr(
        "radar.notify.httpx.post", lambda *a, **k: _Resp({"code": 19001, "msg": "bad"})
    )
    with pytest.raises(NotifyError):
        send_feishu("https://x", "hi")
