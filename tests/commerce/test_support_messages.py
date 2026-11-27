import pytest

from commerce.merchant_directory import MerchantDirectory
from commerce.support_messages import SupportMessages


def test_private_support_is_tenant_scoped_retry_safe_and_tracks_unread(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    directory.bootstrap_platform_owner('admin')
    org = directory.apply('merchant', 'Store', 'real-store')
    directory.decide('admin', org, 'approved', 'Reviewed')
    support = SupportMessages(directory)
    try:
        conversation = support.open('shopper', 'real-store', 'open-key')
        assert support.open('shopper', 'real-store', 'open-key')['id'] == conversation['id']
        message = support.send('shopper', conversation['id'], 'message-1', 'A private question')
        assert support.send('shopper', conversation['id'], 'message-1', 'A private question')['id'] == message['id']
        with pytest.raises(ValueError):
            support.send('shopper', conversation['id'], 'message-1', 'Changed payload')
        assert support.list_for('merchant')[0]['unread'] == 1
        assert support.messages('merchant', conversation['id'])[0]['text'] == 'A private question'
        support.mark_read('merchant', conversation['id'], message['id'])
        assert support.list_for('merchant')[0]['unread'] == 0
        for operation in [lambda: support.messages('stranger', conversation['id']),
                          lambda: support.send('stranger', conversation['id'], 'attack', 'leak'),
                          lambda: support.mark_read('stranger', conversation['id'], message['id'])]:
            with pytest.raises(PermissionError):
                operation()
        assert support.list_for('stranger') == []
        support.close_conversation('shopper', conversation['id'])
        with pytest.raises(ValueError):
            support.send('merchant', conversation['id'], 'message-2', 'Closed')
    finally:
        directory.close()
