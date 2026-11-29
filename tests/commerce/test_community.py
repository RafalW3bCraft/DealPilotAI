import pytest

from commerce.community import Community
from commerce.merchant_directory import MerchantDirectory


def test_board_scoping_ownership_reports_and_moderation(tmp_path):
    directory = MerchantDirectory(f'sqlite:///{tmp_path}/platform.db')
    directory.bootstrap_platform_owner('moderator')
    community = Community(directory)
    try:
        thread = community.create_thread('author', 'buying-help', 'Choosing a service', '<script>untrusted</script>')
        reply = community.reply('respondent', 'buying-help', thread['id'], 'Ask the merchant about scope')
        assert community.threads('merchant-updates') == []
        with pytest.raises(PermissionError):
            community.thread('merchant-updates', thread['id'])
        with pytest.raises(PermissionError):
            community.delete('stranger', 'reply', reply['id'])
        community.report('reporter', 'thread', thread['id'])
        community.report('reporter', 'thread', thread['id'])
        assert len(community.reports('moderator')) == 1
        with pytest.raises(PermissionError):
            community.moderate('author', 'thread', thread['id'], True, 'hide')
        community.moderate('moderator', 'thread', thread['id'], True, 'Investigating report')
        assert community.threads('buying-help') == []
        with pytest.raises(PermissionError):
            community.thread('buying-help', thread['id'])
        community.moderate('moderator', 'thread', thread['id'], False, 'Reviewed')
        community.delete('author', 'thread', thread['id'])
        assert community.thread('buying-help', thread['id'])['text'] == '[deleted]'
    finally:
        directory.close()
