from radar.analysis import PostAnalysis
from radar.state import load_seen, post_key, save_seen, split_new


def _item(link: str, title: str = "深圳实习") -> PostAnalysis:
    return PostAnalysis(link=link, title=title)


def test_load_seen_missing_and_corrupt(tmp_path):
    missing = tmp_path / "nope.json"
    assert load_seen(missing) == set()
    bad = tmp_path / "bad.json"
    bad.write_text("{not json", encoding="utf-8")
    assert load_seen(bad) == set()


def test_save_and_load_roundtrip(tmp_path):
    path = tmp_path / "nested" / "seen.json"
    save_seen(["b", "a", "a"], path)
    assert load_seen(path) == {"a", "b"}


def test_post_key_prefers_link_then_title():
    assert post_key(_item("https://x/1", "t")) == "https://x/1"
    assert post_key(_item("", "标题 A")) == "title:标题 A"


def test_split_new_preserves_order():
    items = [_item("https://x/1"), _item("https://x/2"), _item("https://x/3")]
    new, old = split_new(items, {"https://x/2"})
    assert [i.link for i in new] == ["https://x/1", "https://x/3"]
    assert [i.link for i in old] == ["https://x/2"]
