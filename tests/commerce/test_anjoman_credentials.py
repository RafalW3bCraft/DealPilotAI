"""Credential identity is stable without persisting or returning key material."""
import hashlib

import pytest

from integrations.telegraph.credentials import credential_id, is_credential_id, normalize_api_key


def test_digest_is_domain_separated_and_uses_normalized_key():
    expected = hashlib.sha256(b'DealPilotAI:anjoman-credential:v1\0fake-key').hexdigest()
    assert credential_id('  fake-key  ') == credential_id('fake-key') == expected
    assert credential_id('fake-key') != hashlib.sha256(b'fake-key').hexdigest()
    assert credential_id('other-key') != expected
    assert is_credential_id(expected)
    assert normalize_api_key('  fake-key  ') == 'fake-key'


@pytest.mark.parametrize('key', [None, True, '', ' ', 'x\ny', 'x\ry', 'x\ty', 'x y', '\u00e9', 'x\x00y'])
def test_invalid_keys_fail_without_echoing_key_material(key):
    with pytest.raises(ValueError, match='^Invalid Anjoman API key configuration$'):
        credential_id(key)


@pytest.mark.parametrize('value', [None, True, '', 'x' * 64, 'A' * 64, 'a' * 63, 'a' * 65, 'a' * 64 + '\n'])
def test_digest_validation_rejects_noncanonical_values(value):
    assert not is_credential_id(value)
