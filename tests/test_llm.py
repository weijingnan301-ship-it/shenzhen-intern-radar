from radar.llm import DeepSeekClient, llm_from_env


class _FakeResponse:
    def __init__(self, payload):
        self._payload = payload

    def raise_for_status(self):
        return None

    def json(self):
        return self._payload


def test_llm_from_env_without_key(monkeypatch, tmp_path):
    monkeypatch.delenv("DEEPSEEK_API_KEY", raising=False)
    monkeypatch.chdir(tmp_path)
    assert llm_from_env() is None


def test_llm_from_env_with_key(monkeypatch, tmp_path):
    monkeypatch.chdir(tmp_path)
    monkeypatch.setenv("DEEPSEEK_API_KEY", "sk-test")
    client = llm_from_env()
    assert isinstance(client, DeepSeekClient)
    assert client.api_key == "sk-test"


def test_chat_json_parses_content(monkeypatch):
    def fake_post(url, headers=None, json=None, timeout=None):
        assert url.endswith("/chat/completions")
        assert headers["Authorization"] == "Bearer sk-test"
        return _FakeResponse(
            {"choices": [{"message": {"content": '{"company": "示例"}'}}]}
        )

    monkeypatch.setattr("radar.llm.httpx.post", fake_post)
    client = DeepSeekClient("sk-test")
    assert client.chat_json("system", "user") == {"company": "示例"}
