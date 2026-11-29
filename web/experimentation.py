"""Optional presentation experiments. No pricing or payment authority."""
import logging
import hashlib
import hmac
import json
import os
from decimal import Decimal, InvalidOperation

from flask import current_app, session

logger = logging.getLogger(__name__)
SCOPE_SESSION_KEY = 'flagsmith_quote_scope'


def namespace_secret(secret, environ):
    if not isinstance(secret, str) or len(secret) < 32:
        raise ValueError('Experiment identity secret is missing or too short')
    namespace = json.dumps([environ.get(name, '') for name in
        ('FLAGSMITH_ENVIRONMENT_KEY', 'FLAGSMITH_API_URL', 'FLAGSMITH_EVENTS_API_URL')])
    return hmac.new(secret.encode(), ('flagsmith-namespace-v1\0' + namespace).encode(),
                    hashlib.sha256).hexdigest()


def configure_experiment(config, storage):
    if not getattr(config, 'FLAGSMITH_EXPERIMENT_ENABLED', False):
        return None
    try:
        from integrations.flagsmith.experiment import FlagsmithExperiment
        from integrations.flagsmith.workflow import ExperimentWorkflow
        return ExperimentWorkflow(storage.engine, FlagsmithExperiment.from_environment(),
                                  namespace_secret(config.FLAGSMITH_IDENTITY_SECRET, os.environ))
    except Exception:
        logger.warning('Presentation experiment unavailable; control presentation retained')
        return None


def recommendation_experiment(actor, output, catalog, budget):
    """Compute informational totals from current catalog prices, never model text."""
    workflow = current_app.extensions.get('dealpilot', {}).get('experiment_workflow')
    if workflow is None or not output.get('items'):
        return
    try:
        summary = _summary(output, catalog, budget)
        decision = workflow.prepare(actor)
        if not decision.get('enrolled'):
            return
        session[SCOPE_SESSION_KEY] = decision.pop('scope')
        output['experiment'] = dict(decision, transparency=summary)
    except Exception:
        logger.warning('Presentation experiment evaluation unavailable')


def _summary(output, catalog, budget):
    empty = {'budget': None, 'currency': None, 'total': None, 'remaining': None}
    proposals = output.get('cart_proposal') or [{'sku': i['sku'], 'quantity': 1} for i in output['items']]
    currencies, total, seen = set(), Decimal('0'), set()
    for item in proposals:
        sku, quantity = item.get('sku'), item.get('quantity', 1)
        product = catalog.get_product(sku)
        if (product is None or not product.active or sku in seen
                or type(quantity) is not int or not 1 <= quantity <= 10
                or product.stock < quantity):
            return empty
        seen.add(sku)
        price = Decimal(str(product.price))
        if (not price.is_finite() or price < 0 or price > Decimal('1000000000')
                or price.as_tuple().exponent < -2):
            return empty
        currencies.add(product.currency)
        total += price * quantity
    if len(currencies) != 1:
        return empty
    # Query-parsed model budgets are not used: only the explicit validated input.
    try:
        if budget is not None and len(str(budget)) > 32:
            return empty
        value = Decimal(str(budget)) if budget is not None else None
        if value is not None and (not value.is_finite() or value < 0 or value > Decimal('1000000000')
                                  or value.as_tuple().exponent < -2):
            return empty
    except InvalidOperation:
        return empty
    return {'currency': next(iter(currencies)), 'total': format(total, '.2f'),
            'budget': format(value, '.2f') if value is not None else None,
            'remaining': format(value - total, '.2f') if value is not None else None}


def quote_conversion(actor, quote_id):
    """Called only after the real quote service has persisted a successful quote."""
    workflow = current_app.extensions.get('dealpilot', {}).get('experiment_workflow')
    scope = session.get(SCOPE_SESSION_KEY)
    if workflow is None or not scope:
        return
    try:
        workflow.convert(actor, scope, quote_id)
    except Exception:
        logger.warning('Presentation experiment conversion unavailable; quote preserved')
