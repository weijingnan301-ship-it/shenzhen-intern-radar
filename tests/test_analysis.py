from radar.analysis import (
    DIMENSIONS,
    PostAnalysis,
    analysis_from_llm,
    analyze_posts,
    build_user_prompt,
    risk_hits,
    total_score,
)
from radar.models import Post


def make_post(
    title: str = "深圳南山 招继任 运营实习 急招",
    summary: str = "岗位职责：协助运营。联系 hr@example.com",
) -> Post:
    return Post(feed="测试号", title=title, link="https://example.com/1", summary=summary)


LLM_DATA = {
    "company": "示例科技",
    "role": "运营实习生",
    "location": "深圳南山",
    "salary": "150元/天",
    "urgency": "急招",
    "contact": "hr@example.com",
    "is_internship": True,
    "is_succession": True,
    "scores": {"company": 4, "salary": 3, "location": 5, "urgency": 4},
    "trust": {"level": "B", "reasons": ["公众号招聘帖"]},
    "summary": "深圳南山运营实习急招继任",
}


def test_total_score_weighted():
    assert total_score({"company": 4, "salary": 3, "location": 5, "urgency": 4}) == 3.95
    assert total_score({}) == 2.0


def test_analysis_from_llm_maps_fields():
    analysis = analysis_from_llm(make_post(), LLM_DATA)
    assert isinstance(analysis, PostAnalysis)
    assert analysis.company == "示例科技"
    assert analysis.role == "运营实习生"
    assert analysis.scores == {"company": 4.0, "salary": 3.0, "location": 5.0, "urgency": 4.0}
    assert analysis.total == 3.95
    assert analysis.trust_level == "B"
    assert analysis.is_internship and analysis.is_succession
    assert set(analysis.scores) == set(DIMENSIONS)


def test_risk_keyword_overrides_trust_to_c():
    post = make_post(summary="需要先交 押金 500 元")
    analysis = analysis_from_llm(post, LLM_DATA)
    assert analysis.trust_level == "C"
    assert any("押金" in reason for reason in analysis.trust_reasons)
    assert "押金" in risk_hits(post.text())


def test_missing_fields_default_and_scores_clamped():
    analysis = analysis_from_llm(make_post(), {"scores": {"company": 99, "salary": "bad"}})
    assert analysis.company == "未知"
    assert analysis.trust_level == "B"
    assert analysis.scores["company"] == 5.0
    assert analysis.scores["salary"] == 2.0
    assert analysis.scores["location"] == 2.0


def test_level_a_requires_verifiable_company_and_contact():
    post = make_post(summary="联系 hr@example.com")
    data = dict(LLM_DATA, trust={"level": "A", "reasons": ["信息完整"]})
    assert analysis_from_llm(post, data).trust_level == "A"

    data_no_contact = dict(data, contact="")
    assert analysis_from_llm(make_post(), data_no_contact).trust_level == "B"


def test_analyze_posts_skips_failure_and_sorts():
    posts = [make_post(title="A 深圳 实习"), make_post(title="B 深圳 实习")]

    def chat(system: str, user: str) -> dict:
        if "A 深圳" in user:
            raise RuntimeError("boom")
        return LLM_DATA

    results = analyze_posts(posts, chat)
    assert len(results) == 1
    assert results[0].title == "B 深圳 实习"


def test_build_user_prompt_includes_post_fields():
    prompt = build_user_prompt(make_post())
    assert "深圳南山 招继任 运营实习 急招" in prompt
    assert "测试号" in prompt
    assert "hr@example.com" in prompt
