from config import Config


def _set_safe_config(monkeypatch, **values):
    defaults = {
        "DEMO_MODE": "true",
        "AI_PROVIDER": "",
        "OPENAI_API_KEY": "",
        "FEATHERLESS_API_KEY": "",
    }
    defaults.update(values)
    for key, value in defaults.items():
        monkeypatch.setenv(key, value)


def test_affiliate_link_generation_contains_tag(monkeypatch):
    monkeypatch.setenv("AMAZON_AFFILIATE_ID", "one4allmarket-21")
    cfg = Config()

    link = cfg.get_affiliate_link("https://www.amazon.com/dp/B0C1234567")

    assert "tag=one4allmarket-21" in link
    assert "/dp/B0C1234567" in link


def test_affiliate_link_invalid_url_returns_empty(monkeypatch):
    monkeypatch.setenv("AMAZON_AFFILIATE_ID", "one4allmarket-21")
    cfg = Config()

    assert cfg.get_affiliate_link("not-a-url") == ""


def test_explicit_ai_provider_takes_precedence(monkeypatch):
    _set_safe_config(
        monkeypatch,
        AI_PROVIDER="featherless",
        OPENAI_API_KEY="openai-test-key",
        FEATHERLESS_API_KEY="featherless-test-key",
    )
    assert Config().AI_PROVIDER == "featherless"


def test_selected_ai_provider_requires_its_key(monkeypatch):
    _set_safe_config(monkeypatch, AI_PROVIDER="openai")
    import pytest

    with pytest.raises(RuntimeError, match="OPENAI_API_KEY"):
        Config()


def test_invalid_ai_provider_is_rejected(monkeypatch):
    _set_safe_config(monkeypatch, AI_PROVIDER="unknown")
    import pytest

    with pytest.raises(RuntimeError, match="AI_PROVIDER"):
        Config()


def test_legacy_guest_cutover_requires_bounded_explicit_deadline(monkeypatch):
    import time
    import pytest
    _set_safe_config(monkeypatch, LEGACY_GUEST_CUTOVER_UNTIL='0')
    assert Config().LEGACY_GUEST_CUTOVER_UNTIL == 0
    valid = int(time.time()) + 600
    monkeypatch.setenv('LEGACY_GUEST_CUTOVER_UNTIL', str(valid))
    assert Config().LEGACY_GUEST_CUTOVER_UNTIL == valid
    for invalid in ['-1', 'not-a-timestamp', str(int(time.time()) + 8 * 86400)]:
        monkeypatch.setenv('LEGACY_GUEST_CUTOVER_UNTIL', invalid)
        with pytest.raises(RuntimeError, match='Legacy guest cutover'):
            Config()
