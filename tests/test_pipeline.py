from radar import pipeline
from radar.config import Config, FeedConfig
from radar.models import Post


def _cfg() -> Config:
    return Config(feeds=[FeedConfig(name="测试号", url="https://example.com/feed.xml")])


def test_run_keeps_only_shenzhen_jobs_and_applies_limit(monkeypatch):
    def fake_fetch(feed, timeout=30.0):
        return [
            Post(feed=feed.name, title="深圳 实习 招继任", link="https://e/x"),
            Post(feed=feed.name, title="北京 实习", link="https://e/y"),
        ]

    monkeypatch.setattr(pipeline, "fetch_feed", fake_fetch)

    hits = pipeline.run(_cfg())
    assert [p.title for p in hits] == ["深圳 实习 招继任"]

    assert pipeline.run(_cfg(), limit=0) == []


def test_collect_continues_on_feed_error(monkeypatch, capsys):
    def boom(feed, timeout=30.0):
        raise RuntimeError("boom")

    monkeypatch.setattr(pipeline, "fetch_feed", boom)

    assert pipeline.collect(_cfg()) == []
    assert "跳过 测试号" in capsys.readouterr().err


def test_no_feeds_returns_empty():
    assert pipeline.run(Config()) == []
