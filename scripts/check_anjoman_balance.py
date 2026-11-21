#!/usr/bin/env python3
"""Check Anjoman account escrow without initiating a purchase."""
import os
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT))

from dotenv import dotenv_values
from integrations.telegraph.anjoman_balance import AnjomanBalanceClient, BalanceError


def main():
    # Environment overrides project-local ignored .env; neither is printed.
    key = os.environ.get('TELEGRAPH_API_KEY') or dotenv_values(ROOT / '.env').get('TELEGRAPH_API_KEY')
    try:
        balance = AnjomanBalanceClient(key).get_balance()
    except BalanceError as error:
        print(f'Balance check failed: {error}', file=sys.stderr)
        return 1
    print(f'Available: {balance.effective} USDC')
    print(f'Escrow: {balance.escrow} USDC')
    print(f'Outstanding debt: {balance.debt} USDC')
    print('Read-only check; no purchase or payment was made.')
    return 0


if __name__ == '__main__':
    raise SystemExit(main())
