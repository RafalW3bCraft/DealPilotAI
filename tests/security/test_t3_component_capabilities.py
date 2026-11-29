"""Compiler-decoded WIT release gate, not a live enclave attestation."""
import pytest
from scripts.verify_t3_capabilities import EXPECTED_IMPORTS, main, verify


def wit(imports=None, export='z:dealpilot-procurement/contracts@0.1.0'):
    entries = '\n'.join('  import ' + name + ';' for name in sorted(imports or EXPECTED_IMPORTS))
    return 'package root:component;\n\nworld root {\n' + entries + '\n  export ' + export + ';\n}\n'


def test_expected_compiled_world_passes():
    verify(wit())


@pytest.mark.parametrize('change', ['http', 'sockets', 'missing_kv', 'version', 'extra_export', 'extra_line'])
def test_network_unknown_or_changed_capabilities_fail(change):
    imports = set(EXPECTED_IMPORTS)
    if change == 'http':
        imports.add('host:interfaces/http@2.4.0')
    elif change == 'sockets':
        imports.add('wasi:sockets/tcp@0.2.6')
    elif change == 'missing_kv':
        imports.remove('host:interfaces/kv-store@2.4.0')
    decoded = wit(imports)
    if change == 'version':
        decoded = decoded.replace('procurement/contracts@0.1.0', 'procurement/contracts@0.2.0')
    elif change == 'extra_export':
        decoded = decoded.replace('\n}', '\n  export arbitrary;\n}')
    elif change == 'extra_line':
        decoded = decoded.replace('\n}', '\n  include malicious;\n}')
    with pytest.raises(ValueError):
        verify(decoded)


def test_raw_binary_missing_large_or_invalid_utf8_are_not_decoded_proof(tmp_path):
    path = tmp_path / 'interface.wit'
    assert main([]) == 1
    assert main([str(path)]) == 1
    for value in [b'\x00asm', b'x' * 1_048_577, b'\xff']:
        path.write_bytes(value)
        assert main([str(path)]) == 1
    path.write_text(wit())
    assert main([str(path)]) == 0
