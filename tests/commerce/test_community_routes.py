from tests.commerce.test_platform_routes import platform, actor_client, post  # noqa: F401


def test_public_discussions_escape_content_and_enforce_account_ownership(platform):
    app, directory = platform
    shopper = actor_client(app, 'shopper')
    other = actor_client(app, 'merchant')
    anonymous = app.test_client()
    assert anonymous.get('/community').status_code == 200
    assert post(anonymous, '/api/community/buying-help/threads', {'title': 'Question', 'text': 'Hello'}).status_code == 401
    result = post(shopper, '/api/community/buying-help/threads',
                  {'title': 'Service question', 'text': '<script>window.attacked=true</script>'})
    assert result.status_code == 201
    identifier = result.json['id']
    page = anonymous.get(f'/community/buying-help/{identifier}')
    assert page.status_code == 200
    assert "object-src 'none'" in page.headers['Content-Security-Policy']
    assert "'unsafe-inline'" not in page.headers['Content-Security-Policy']
    assert page.headers['Cache-Control'] == 'no-store'
    assert b'&lt;script&gt;' in page.data
    assert b'<script>window.attacked' not in page.data
    assert anonymous.get(f'/community/merchant-updates/{identifier}').status_code == 403
    assert post(other, f'/api/community/thread/{identifier}/delete', {}).status_code == 403
    assert post(other, f'/api/community/thread/{identifier}/report', {}).status_code == 200
    assert other.get('/owner/moderation').status_code == 403
    owner = actor_client(app, 'owner')
    assert owner.get('/owner/moderation').status_code == 200
    assert post(owner, f'/api/owner/community/thread/{identifier}/moderate',
                {'hidden': True, 'reason': 'Report review'}).status_code == 200
    assert anonymous.get(f'/community/buying-help/{identifier}').status_code == 403


def test_private_messenger_rejects_outsiders_and_message_context_forgery(platform):
    app, directory = platform
    org = directory.apply('merchant', 'Real Store', 'real-store')
    directory.decide('owner', org, 'approved', 'Reviewed')
    shopper = actor_client(app, 'shopper')
    merchant = actor_client(app, 'merchant')
    owner = actor_client(app, 'owner')
    result = post(shopper, '/api/stores/real-store/support', {'request_key': 'conversation-1'})
    assert result.status_code == 201
    identifier = result.json['id']
    endpoint = f'/api/support/{identifier}/messages'
    assert post(shopper, endpoint, {'client_key': 'message-1', 'text': 'A private question'}).status_code == 201
    assert merchant.get(endpoint).json['messages'][0]['text'] == 'A private question'
    assert owner.get(endpoint).status_code == 403
    assert owner.get('/messenger?conversation=' + identifier).status_code == 403
    assert merchant.get('/messenger?conversation=' + identifier).status_code == 200
    assert post(shopper, '/api/stores/real-store/support',
                {'request_key': 'forged', 'order_id': 'someone-elses-order'}).status_code == 400
    message_id = merchant.get(endpoint).json['messages'][0]['id']
    assert post(merchant, f'/api/support/{identifier}/report',
                {'message_id': message_id, 'reason': 'Please review'}).status_code == 200
    assert b'A private question' in owner.get('/owner/moderation').data
    assert post(shopper, f'/api/support/{identifier}/close', {}).status_code == 200
    assert post(merchant, endpoint, {'client_key': 'message-2', 'text': 'Closed'}).status_code == 400
