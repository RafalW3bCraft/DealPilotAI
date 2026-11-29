"""Live approved-store catalog shared by storefront and read-only AI tools."""
import csv
import io
import re
from uuid import NAMESPACE_URL, uuid5

from ai.search import relevance
from commerce.schemas import CatalogProduct


class PublishedCatalog:
    def __init__(self, directory, slug):
        self.directory = directory
        self.slug = slug

    def public_identifier(self, sku):
        if not hasattr(self, '_organization_id'):
            store = next((store for store in self.directory.stores() if store['slug'] == self.slug), None)
            self._organization_id = store['organization_id'] if store else None
        if self._organization_id is None:
            return None
        return uuid5(NAMESPACE_URL, 'dealpilot:' + self._organization_id + ':' + sku).hex

    def list_products(self, active_only=True):
        # Private drafts are never exposed, even when an old caller requests them.
        return sorted(self.directory.published_products(self.slug), key=lambda p: (p.price, p.sku))

    def get_product(self, sku):
        return next((p for p in self.list_products() if p.sku == sku), None)

    def search_products(self, query=None, category=None, budget_max=None, limit=8):
        if type(limit) is not int or not 1 <= limit <= 1000:
            raise ValueError('Invalid result limit')
        products = [p for p in self.list_products() if p.available]
        if query:
            products = [p for p in products if relevance(query, p.title, p.category, p.description)]
        if category:
            products = [p for p in products if p.category.casefold() == category.casefold()]
        if budget_max is not None:
            products = [p for p in products if p.price <= budget_max]
        return sorted(products, key=lambda p: (
            -relevance(query or '', p.title, p.category, p.description), p.price, p.sku))[:limit]


def parse_catalog_csv(text):
    """Preview only. Caller commits validated rows through MerchantCatalog.upsert."""
    if not isinstance(text, str) or len(text.encode('utf-8')) > 1024 * 1024:
        raise ValueError('CSV must be at most 1 MiB')
    reader = csv.DictReader(io.StringIO(text.lstrip('\ufeff')))
    fields = reader.fieldnames
    allowed = set(CatalogProduct.model_fields)
    required = {'sku', 'title', 'description', 'price', 'currency', 'stock',
                'category', 'version', 'rights_evidence', 'active'}
    if (not fields or len(fields) != len(set(fields)) or not required <= set(fields)
            or set(fields) - allowed):
        raise ValueError('CSV headers do not match the catalog fields')
    products, seen = [], set()
    try:
        for row_number, row in enumerate(reader, start=2):
            if len(products) >= 500 or None in row or any(v is None for v in row.values()):
                raise ValueError('CSV row count or columns invalid')
            for name in ('stock', 'version'):
                if re.fullmatch(r'[0-9]+', row[name]) is None:
                    raise ValueError(f'Invalid {name} at row {row_number}')
                row[name] = int(row[name])
            if row['active'].lower() not in {'true', 'false'}:
                raise ValueError(f'Invalid publication flag at row {row_number}')
            row['active'] = row['active'].lower() == 'true'
            if 'accepting_orders' in row:
                if row['accepting_orders'].lower() not in {'true', 'false'}:
                    raise ValueError(f'Invalid availability flag at row {row_number}')
                row['accepting_orders'] = row['accepting_orders'].lower() == 'true'
            item = CatalogProduct.model_validate(row)
            if item.sku in seen:
                raise ValueError('Duplicate SKU in CSV')
            seen.add(item.sku)
            products.append(item)
    except csv.Error:
        raise ValueError('Malformed CSV') from None
    if not products:
        raise ValueError('CSV contains no products')
    return products
