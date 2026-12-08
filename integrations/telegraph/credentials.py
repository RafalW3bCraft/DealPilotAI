"""Identify a configured credential without storing its API key.

This identifies a key, not its Anjoman account owner. Different keys may share
an account, so the ledger's reservation ceiling is global.
"""
import hashlib
import re


def normalize_api_key(api_key):
    if not isinstance(api_key, str) or any(c in api_key for c in '\r\n'):
        raise ValueError('Invalid Anjoman API key configuration')
    key = api_key.strip()
    if not key or any(not 33 <= ord(c) <= 126 for c in key):
        raise ValueError('Invalid Anjoman API key configuration')
    return key


def credential_id(api_key):
    key = normalize_api_key(api_key)
    return hashlib.sha256(b'DealPilotAI:anjoman-credential:v1\0' + key.encode('ascii')).hexdigest()


def is_credential_id(value):
    return isinstance(value, str) and re.fullmatch(r'[0-9a-f]{64}', value) is not None
