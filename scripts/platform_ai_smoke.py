"""One real model call against an isolated synthetic database catalog.

Never creates live merchant inventory, payments, or production records. Requires
explicit --live. Output contains verification metadata, never credentials.
"""
import argparse
import json
import logging
import os
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('--live', action='store_true', required=True)
    parser.add_argument('--env-file', help='Optional ignored environment file; values stay in this process')
    args = parser.parse_args()
    if args.env_file:
        from dotenv import load_dotenv
        load_dotenv(args.env_file, override=False)
    from ai.agent import AIShoppingService
    from commerce.merchant_directory import MerchantDirectory
    from commerce.merchant_catalog import MerchantCatalog
    from commerce.published_catalog import PublishedCatalog
    logging.disable(logging.CRITICAL)
    key = os.environ.get('FEATHERLESS_API_KEY', '')
    if not key:
        parser.error('Set FEATHERLESS_API_KEY privately before running the smoke test')
    config = SimpleNamespace(AI_PROVIDER='featherless', FEATHERLESS_API_KEY=key, OPENAI_API_KEY='',
        AI_MODEL=os.environ.get('AI_MODEL') or 'Qwen/Qwen3-8B', AI_RESPONSE_FORMAT='prompt',
        AI_MAX_RETRIES=0, AI_TIMEOUT_SECONDS=25, MAX_CART_TOTAL='500.00')
    with tempfile.TemporaryDirectory(prefix='dealpilot-platform-ai-check-') as temporary:
        directory = MerchantDirectory('sqlite:///' + str(Path(temporary) / 'test.db'))
        try:
            directory.bootstrap_platform_owner('isolated-owner')
            organization = directory.apply('isolated-merchant', 'Isolated test fixture', 'isolated-test')
            directory.decide('isolated-owner', organization, 'approved', 'Synthetic isolated fixture only')
            MerchantCatalog(directory.catalog_accounts('isolated-merchant', organization)).create('isolated-merchant', {
                'sku': 'TEST-LAMP', 'title': 'Desk lamp', 'description': 'A compact desk lamp for reading',
                'price': '12.50', 'currency': 'USD', 'stock': 1, 'category': 'Lighting', 'version': 1,
                'source': 'MERCHANT', 'rights_evidence': 'Synthetic isolated fixture only', 'active': True,
            })
            result = AIShoppingService(config, PublishedCatalog(directory, 'isolated-test')).recommend(
                'A desk lamp under $20', actor_id='isolated-shopper')
            valid = not result.fallback and bool(result.items) and all(
                item.sku == 'TEST-LAMP' and item.price == '12.50' and item.currency == 'USD'
                for item in result.items)
            print(json.dumps({'verified': valid, 'model': config.AI_MODEL, 'provider': result.provider,
                'fallback': result.fallback, 'skus': [item.sku for item in result.items],
                'environment': 'isolated synthetic catalog; real model API; no production writes'}))
            return 0 if valid else 1
        finally:
            directory.close()


if __name__ == '__main__':
    raise SystemExit(main())
