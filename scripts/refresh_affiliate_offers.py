"""Explicit affiliate-only migration/worker. Never writes merchant stock or posts to social media."""
import argparse
import json
import os
from pathlib import Path
import sys
import time

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('command', choices=['migrate', 'once', 'loop'])
    parser.add_argument('--env-file', help='Explicit selected configuration file; never logged')
    args = parser.parse_args()
    if args.env_file:
        from dotenv import load_dotenv
        load_dotenv(args.env_file, override=False)
    from sqlalchemy import create_engine
    from sqlalchemy.engine import make_url
    from commerce.affiliate_offers import AffiliateOffers, migrate_affiliate_schema
    url = os.environ.get('COMMERCE_DATABASE_URL', '')
    if not url or make_url(url).database in {None, '', ':memory:'}:
        parser.error('Select a durable COMMERCE_DATABASE_URL explicitly')
    engine = create_engine(url, hide_parameters=True)
    if args.command == 'migrate':
        try:
            migrate_affiliate_schema(engine)
            print('Affiliate schema 010 applied. No products fetched or seeded.')
        finally:
            engine.dispose()
        return
    if (os.environ.get('ENABLE_AMAZON_CREATORS', '').lower() != 'true'
            or os.environ.get('ENABLE_EXTERNAL_AFFILIATE', '').lower() not in {'true', '1', 'yes'}):
        parser.error('Enable both Amazon Creators and the external affiliate lane after API access and site approval')
    from integrations.amazon.creators import AmazonCreators
    from integrations.amazon.refresh import refresh_once, topic_completion
    from ai.providers import FEATHERLESS_BASE_URL, FEATHERLESS_DEFAULT_MODEL, build_client
    required = ['AMAZON_CREATORS_CREDENTIAL_ID', 'AMAZON_CREATORS_CREDENTIAL_SECRET',
                'AMAZON_CREATORS_VERSION', 'AMAZON_AFFILIATE_ID', 'FEATHERLESS_API_KEY']
    missing = [key for key in required if not os.environ.get(key, '').strip()]
    if missing:
        parser.error('Missing configuration: ' + ', '.join(missing))
    try:
        topics = json.loads(os.environ.get('AMAZON_OFFER_TOPICS', '[]'))
        if (not isinstance(topics, list) or not 1 <= len(topics) <= 10
                or any(not isinstance(x, str) or not 1 <= len(x.strip()) <= 100 for x in topics)
                or len(set(topics)) != len(topics)):
            raise ValueError()
    except (TypeError, ValueError):
        parser.error('Set AMAZON_OFFER_TOPICS to a JSON list of one to ten distinct search topics')
    amazon = AmazonCreators(*(os.environ[key] for key in required[:4]),
                           marketplace=os.environ.get('AMAZON_CREATORS_MARKETPLACE', 'www.amazon.com'))
    model = os.environ.get('AI_MODEL', '').strip() or FEATHERLESS_DEFAULT_MODEL
    ai = build_client({'api_key': os.environ['FEATHERLESS_API_KEY'], 'base_url': FEATHERLESS_BASE_URL,
                       'timeout': 15, 'max_retries': 0})
    def complete(messages):
        return topic_completion(ai, model, messages)
    try:
        store = AffiliateOffers(engine)
        while True:
            result = refresh_once(store, amazon, topics=topics, complete=complete)
            print(json.dumps(result), flush=True)
            if args.command == 'once':
                if result['status'] not in {'OK', 'NOT_DUE'}:
                    raise SystemExit(1)
                break
            # Cleanup every minute; durable lease schedules the actual API/AI work every five hours.
            time.sleep(60)
    except KeyboardInterrupt:
        pass
    finally:
        ai.close()
        amazon.close()
        engine.dispose()


if __name__ == '__main__':
    main()
