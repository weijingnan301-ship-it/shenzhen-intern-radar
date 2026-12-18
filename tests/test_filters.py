from radar.config import Config
from radar.filters import filter_posts, score_post
from radar.models import Post


def make_post(title: str, summary: str = "") -> Post:
    return Post(feed="测试", title=title, link="https://example.com/p", summary=summary)


def test_score_post_requires_shenzhen_and_job_keyword():
    assert score_post(make_post("北京某公司招实习生"), Config()) is None
    assert score_post(make_post("深圳周末读书会"), Config()) is None


def test_score_post_matches_shenzhen_job():
    post = score_post(make_post("深圳南山 招继任 互联网运营实习 急招"), Config())
    assert post is not None
    assert post.score > 0
    assert "深圳" in post.matched
    assert "继任" in post.matched
    assert "急招" in post.matched


def test_score_post_excludes_full_posts():
    assert score_post(make_post("深圳福田 法务实习 已招满"), Config()) is None


def test_title_hit_scores_higher_than_body_hit():
    title_hit = score_post(make_post("深圳 实习 继任"), Config())
    body_hit = score_post(make_post("深圳 招聘信息", "急招继任"), Config())
    assert title_hit is not None and body_hit is not None
    assert title_hit.score > body_hit.score


def test_filter_posts_sorts_by_score_and_skips_misses():
    posts = [
        make_post("北京 招实习生"),
        make_post("深圳 招聘信息", "急招继任"),
        make_post("深圳南山 招继任 互联网运营实习 急招"),
    ]
    kept = filter_posts(posts, Config())
    assert len(kept) == 2
    assert kept[0].title == "深圳南山 招继任 互联网运营实习 急招"
