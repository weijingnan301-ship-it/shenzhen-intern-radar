import pytest

from radar import cli
from radar.analysis import PostAnalysis
from radar.state import load_seen


def _write_config(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(
        "feeds:\n  - name: 测试号\n    url: https://example.com/feed.xml\n    source: wechat\n",
        encoding="utf-8",
    )
    return path


def _wire(monkeypatch, results):
    class _FakeLLM:
        def chat_json(self, system, user):
            return {}

    monkeypatch.setattr(cli, "run", lambda config, limit=None: ["hit"])
    monkeypatch.setattr(cli, "llm_from_env", lambda: _FakeLLM())
    monkeypatch.setattr(cli, "analyze_posts", lambda hits, chat: results)
    monkeypatch.setattr(cli, "feishu_webhook_from_env", lambda: "https://hook")


def test_push_dedup_roundtrip(tmp_path, monkeypatch, capsys):
    config = _write_config(tmp_path)
    state = tmp_path / "seen.json"
    sent = []
    _wire(monkeypatch, [PostAnalysis(link="https://x/1", title="深圳南山 招继任")])
    monkeypatch.setattr(cli, "send_feishu", lambda webhook, text: sent.append(text))

    assert cli.main(["push", "--config", str(config), "--state", str(state)]) == 0
    assert len(sent) == 1
    assert load_seen(state) == {"https://x/1"}

    assert cli.main(["push", "--config", str(config), "--state", str(state)]) == 0
    assert len(sent) == 1
    assert "没有新的命中" in capsys.readouterr().out


def test_push_failed_send_does_not_mark_seen(tmp_path, monkeypatch):
    config = _write_config(tmp_path)
    state = tmp_path / "seen.json"
    _wire(monkeypatch, [PostAnalysis(link="https://x/1", title="深圳南山 招继任")])

    def boom(webhook, text):
        raise cli.NotifyError("boom")

    monkeypatch.setattr(cli, "send_feishu", boom)
    assert cli.main(["push", "--config", str(config), "--state", str(state)]) == 1
    assert load_seen(state) == set()


def test_push_dry_run_does_not_write_state(tmp_path, monkeypatch):
    config = _write_config(tmp_path)
    state = tmp_path / "seen.json"
    _wire(monkeypatch, [PostAnalysis(link="https://x/1", title="深圳南山 招继任")])
    sent = []
    monkeypatch.setattr(cli, "send_feishu", lambda webhook, text: sent.append(text))

    assert (
        cli.main(["push", "--config", str(config), "--state", str(state), "--dry-run"])
        == 0
    )
    assert sent == []
    assert not state.exists()
