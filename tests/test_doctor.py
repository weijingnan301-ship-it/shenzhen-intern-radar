import pytest

from radar import cli


def _write_config(tmp_path):
    path = tmp_path / "config.yaml"
    path.write_text(
        "feeds:\n  - name: 测试号\n    url: https://example.com/feed.xml\n    source: wechat\n",
        encoding="utf-8",
    )
    return path


def test_doctor_ok(tmp_path, monkeypatch, capsys):
    config = _write_config(tmp_path)
    monkeypatch.setattr(cli, "fetch_feed", lambda feed, timeout: [])
    monkeypatch.setenv("DEEPSEEK_API_KEY", "x")
    monkeypatch.setenv("FEISHU_WEBHOOK", "https://hook")

    assert cli.main(["doctor", "--config", str(config)]) == 0
    out = capsys.readouterr().out
    assert "[正常] 测试号: 0 条" in out
    assert "DEEPSEEK_API_KEY: 已设置" in out


def test_doctor_reports_failures(tmp_path, monkeypatch, capsys):
    config = _write_config(tmp_path)

    def boom(feed, timeout):
        raise RuntimeError("timeout")

    monkeypatch.setattr(cli, "fetch_feed", boom)
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.delenv("FEISHU_WEBHOOK", raising=False)

    assert cli.main(["doctor", "--config", str(config)]) == 1
    out = capsys.readouterr().out
    assert "[失败] 测试号: RuntimeError: timeout" in out
    assert "DEEPSEEK_API_KEY: 未设置" in out
