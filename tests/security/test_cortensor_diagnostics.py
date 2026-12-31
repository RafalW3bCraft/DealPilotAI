"""SDK diagnosis must not expose credentials, prompts, or model private reasoning."""
from integrations.cortensor.advisor import safe_sdk_diagnostics


def test_sdk_metadata_only_exports_known_status_labels():
    observed = safe_sdk_diagnostics('completed', {
        'tool_loop_termination_reason': 'finalization_contract_missing',
        'adaptive.finalization_status': '{"status":"blocked","reasoning":"private text",'
            '"blocking_reason":"private customer record"}',
        'prompt': 'private prompt', 'api_key': 'private credential', 'trace': 'private tool arguments'})
    assert observed == {'run_state': 'completed', 'termination_reason': 'finalization_contract_missing',
                        'finalization_status': 'blocked'}
    assert 'private' not in str(observed)


def test_malformed_or_unexpected_sdk_metadata_cannot_inject_diagnostics():
    assert safe_sdk_diagnostics('private credential', {'termination_reason': 'private prompt',
        'adaptive.finalization_status': {'status': 'private reasoning'}}) == {
            'run_state': 'unknown', 'termination_reason': 'unknown', 'finalization_status': 'unknown'}
    for metadata in [None, [], {'adaptive.finalization_status': 'not json'},
                     {'adaptive.finalization_status': 'x' * 8193},
                     {'adaptive.finalization_status': '[' * 2500 + '0' + ']' * 2500},
                     {'termination_reason': {}, 'adaptive.finalization_status': {'status': []}}]:
        assert safe_sdk_diagnostics(None, metadata)['finalization_status'] == 'unknown'
