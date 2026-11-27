from concurrent.futures import ThreadPoolExecutor

from commerce.request_limits import SharedRequestLimits


def test_limit_is_shared_atomic_and_expires(tmp_path):
    clock = [1000]
    url = f'sqlite:///{tmp_path}/quotas.db'
    store = SharedRequestLimits(url, clock=lambda: clock[0])
    other = SharedRequestLimits(url, clock=lambda: clock[0])
    try:
        with ThreadPoolExecutor(max_workers=6) as pool:
            allowed = list(pool.map(lambda n: (store if n % 2 else other).allow(
                'inference', 'same-actor', limit=3, window=60), range(12)))
        assert allowed.count(True) == 3
        assert other.allow('inference', 'different-actor', limit=3, window=60)
        clock[0] += 60
        assert other.allow('inference', 'same-actor', limit=3, window=60)
    finally:
        store.close()
        other.close()
