"""AI boundary and refresh contract tests. No API or model network calls."""
import pytest

from integrations.amazon.creators import AmazonUnavailable
from integrations.amazon.refresh import refresh_once, select_topic
from tests.commerce.test_affiliate_offers import cache, offer


@pytest.mark.parametrize('body', ['{"topic":"invented"}', '{"topic":"desk lamp","price":1}',
    '{"topic":"desk lamp","topic":"desk lamp"}', '[["topic","desk lamp"]]', 'Not JSON', '{}'])
def test_ai_cannot_invent_topics_fields_or_claim_a_product(body):
    with pytest.raises(AmazonUnavailable, match='AI_UNAVAILABLE'):
        select_topic(['desk lamp'], lambda messages: body)


def test_successful_refresh_is_bounded_and_does_not_send_amazon_data_to_ai(tmp_path):
    store, now = cache(tmp_path)
    calls = []
    class Client:
        def search(self, topic):
            calls.append(topic)
            return [offer(now[0])]
    def complete(messages):
        assert 'Fixture desk lamp' not in str(messages)
        return '{"topic":"desk lamp"}'
    assert refresh_once(store, Client(), topics=['desk lamp'], complete=complete) == {'status': 'OK', 'published': 1}
    assert refresh_once(store, Client(), topics=['desk lamp'], complete=complete)['status'] == 'NOT_DUE'
    assert calls == ['desk lamp']
    assert store.active()[0]['source'] == 'AMAZON_AFFILIATE'


def test_ai_failure_does_not_publish_products_or_query_amazon(tmp_path):
    store, _ = cache(tmp_path)
    class Client:
        def search(self, topic):
            raise AssertionError('Invalid AI output must stop before fetching')
    assert refresh_once(store, Client(), topics=['desk lamp'], complete=lambda _: 'invalid')['status'] == 'AI_UNAVAILABLE'
    assert store.active() == []


def test_qwen3_topic_request_disables_thinking_and_stays_bounded():
    from types import SimpleNamespace
    from integrations.amazon.refresh import topic_completion
    seen = []
    def create(**kwargs):
        seen.append(kwargs)
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content='{"topic":"desk lamp"}'))])
    client = SimpleNamespace(chat=SimpleNamespace(completions=SimpleNamespace(create=create)))
    assert topic_completion(client, 'Qwen/Qwen3-8B', []) == '{"topic":"desk lamp"}'
    assert seen[0]['max_tokens'] == 256
    assert seen[0]['extra_body'] == {'chat_template_kwargs': {'enable_thinking': False}}
