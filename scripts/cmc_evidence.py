"""Capture public fields from at most two authenticated CMC reads."""
import argparse
import json
import os
import sys
from datetime import datetime, timezone
from getpass import getpass
from pathlib import Path

from dotenv import dotenv_values

from integrations.coinmarketcap.client import UrllibTransport
from integrations.coinmarketcap.errors import CmcError
from integrations.coinmarketcap.market import MarketService


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--live", required=True, action="store_true",
                        help="allow up to two calls against your CMC plan")
    parser.add_argument("--env-file", type=Path, help="read only CMC_API_KEY from this file")
    args = parser.parse_args()
    if args.env_file:
        if not args.env_file.is_file():
            parser.error("env file does not exist")
        key = dotenv_values(args.env_file, interpolate=False).get("CMC_API_KEY")
    else:
        key = os.getenv("CMC_API_KEY")
    if not key and sys.stdin.isatty():
        key = getpass("CMC campaign key (hidden): ")
    try:
        service = MarketService(key, UrllibTransport())
        evidence = {
            "recorded_at_utc": datetime.now(timezone.utc).isoformat(),
            "endpoints": {
                "/v3/cryptocurrency/quotes/latest?id=1&convert=USD":
                    service.latest_usd_quote("BTC"),
                "/v1/global-metrics/quotes/latest": service.bitcoin_market_share(),
            },
        }
    except CmcError as error:
        print(f"Live capture incomplete: {error}", file=sys.stderr)
        return 1
    print(json.dumps(evidence, indent=2))
    return 0


if __name__ == "__main__":
    sys.exit(main())
