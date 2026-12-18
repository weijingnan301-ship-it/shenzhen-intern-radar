from pathlib import Path

from radar.config import FeedConfig
from radar.sources.rss import parse_feed, strip_html

FIXTURE = Path(__file__).parent / "fixtures" / "sample_feed.xml"

ATOM = """<?xml version="1.0" encoding="UTF-8"?>
<feed xmlns="http://www.w3.org/2005/Atom">
  <title>Atom 测试</title>
  <entry>
    <title>深圳 继任 实习</title>
    <link href="https://example.com/atom/1"/>
    <summary>深圳南山区，急招继任。</summary>
    <published>2026-12-18T10:00:00+08:00</published>
    <id>atom-1</id>
  </entry>
</feed>
"""


def test_strip_html_removes_tags_and_collapses_space():
    assert strip_html("<p>hello <b>world</b></p>\n  x") == "hello world x"
    assert strip_html(None) == ""


def test_parse_rss_feed():
    feed = FeedConfig(name="测试招聘号", url="https://example.com/feed.xml")
    posts = parse_feed(FIXTURE.read_text(encoding="utf-8"), feed)

    assert len(posts) == 4
    first = posts[0]
    assert first.title == "深圳南山 招继任 互联网运营实习 急招"
    assert first.link == "https://example.com/posts/1"
    assert first.feed == "测试招聘号"
    assert first.source == "wechat"
    assert first.guid == "https://example.com/posts/1"
    assert first.published.startswith("Thu, 18 Dec 2026")
    assert "急招" in first.summary
    assert "<p>" not in first.summary


def test_parse_atom_feed():
    feed = FeedConfig(name="atom", url="https://example.com/atom.xml")
    posts = parse_feed(ATOM, feed)

    assert len(posts) == 1
    assert posts[0].title == "深圳 继任 实习"
    assert posts[0].link == "https://example.com/atom/1"
    assert posts[0].published == "2026-12-18T10:00:00+08:00"
    assert "急招" in posts[0].summary
