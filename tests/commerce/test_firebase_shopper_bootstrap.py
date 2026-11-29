"""Local Admin SDK initialization; no real Firebase user is created."""
import pytest

pytest.importorskip('firebase_admin')

from commerce.firebase_shopper_bootstrap import FirebaseShopperRuntime


def test_initializes_real_admin_sdk_with_explicit_project_and_durable_storage(tmp_path):
    runtime = FirebaseShopperRuntime('test-project', f'sqlite:///{tmp_path}/shopper.db')
    try:
        assert runtime.app.project_id == 'test-project'
        assert runtime.sessions.project_id == 'test-project'
        assert runtime.store.resolve_verified_subject('firebase', 'test-project', 'local-uid')
    finally:
        runtime.close()


def test_invalid_project_and_in_memory_storage_fail_closed(tmp_path):
    with pytest.raises(ValueError):
        FirebaseShopperRuntime('', f'sqlite:///{tmp_path}/shopper.db')
    with pytest.raises(ValueError):
        FirebaseShopperRuntime('test-project', 'sqlite:///:memory:')
