"""Internal owner provisioning: no public signup, no password CLI arguments."""
import getpass
import os
import sys
from pathlib import Path
sys.path.insert(0,str(Path(__file__).resolve().parents[1]))
from commerce.merchant_accounts import MerchantAccounts


def main():
    service=MerchantAccounts(os.environ['COMMERCE_DATABASE_URL'])
    try:
        email=input('Owner email: ').strip()
        name=input('Organization name: ').strip()
        password=getpass.getpass('Password (at least 12 characters): ')
        if password != getpass.getpass('Confirm password: '):
            raise ValueError('Passwords do not match')
        identity=service.bootstrap_owner(email,password,name)
        print('Organization:',identity['organization_id'])
    finally:
        service.close()

if __name__=='__main__':
    main()
