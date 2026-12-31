"""Verified-account merchant onboarding and public storefront routes."""
from flask import Blueprint, current_app, g, jsonify, render_template, request
from commerce.merchant_catalog import MerchantCatalog
from commerce.published_catalog import PublishedCatalog, parse_catalog_csv
from web.platform_auth import protect_json_write, verified_account
from web.security_headers import platform_headers


def register_platform(app, directory, config):
    if 'shopper_sessions' not in app.extensions:
        raise ValueError('Platform requires verified identity and server sessions')
    app.extensions['merchant_directory'] = directory
    from commerce.service_requests import ServiceRequests
    service_requests = ServiceRequests(directory, create_schema=not directory.schema_managed)
    app.extensions['service_requests'] = service_requests
    from commerce.tenant_reservations import TenantReservations
    reservations = TenantReservations(directory, max_total=config.MAX_CART_TOTAL)
    app.extensions['tenant_reservations'] = reservations
    from commerce.tenant_orders import TenantOrders
    gateway, recipients = None, {}
    if getattr(config, 'ENABLE_TENANT_PAYPAL_SANDBOX', False):
        from paypal_checkout.client import PayPalClient
        gateway = PayPalClient(config.PAYPAL_CLIENT_ID, config.PAYPAL_CLIENT_SECRET)
        recipients[config.TENANT_PAYPAL_ORGANIZATION_ID] = config.TENANT_PAYPAL_MERCHANT_ID
    orders = TenantOrders(reservations, gateway=gateway, recipients=recipients)
    app.extensions['tenant_orders'] = orders
    if getattr(config, 'ENABLE_QDAY_TESTNET_CHECKOUT', False):
        from integrations.aevum.checkout_config import configure_qday_checkout
        configure_qday_checkout(app, reservations, config)
    from web.terminal3_review import configure_review, review_links
    configure_review(app, config, reservations)
    bp = Blueprint('platform', __name__)

    authenticated = verified_account
    bp.before_request(protect_json_write)

    @bp.after_request
    def private_responses(response):
        response.headers['Cache-Control'] = 'no-store'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='Access denied'), 403

    @bp.errorhandler(ValueError)
    def invalid(_):
        return jsonify(error='Invalid values or stale record. Check the form and reload.'), 400

    def catalog(organization):
        return MerchantCatalog(directory.catalog_accounts(g.platform_actor, organization))

    @bp.get('/stores')
    def stores():
        return render_template('stores.html', stores=directory.stores())

    @bp.get('/stores/<slug>')
    def storefront(slug):
        store = next((s for s in directory.stores() if s['slug'] == slug), None)
        if store is None:
            return render_template('stores.html', stores=[], missing=True), 404
        published = PublishedCatalog(directory, slug)
        offerings = published.list_products()
        return render_template('storefront.html', store=store, products=offerings,
            product_ids={p.sku: published.public_identifier(p.sku) for p in offerings})

    @bp.get('/stores/<slug>/offerings/<identifier>')
    def offering(slug, identifier):
        store = next((s for s in directory.stores() if s['slug'] == slug), None)
        published = PublishedCatalog(directory, slug)
        product = next((p for p in published.list_products() if published.public_identifier(p.sku) == identifier), None)
        if store is None or product is None:
            return jsonify(error='Offering unavailable'), 404
        return render_template('offering.html', store=store, product=product)

    @bp.get('/workspace')
    @authenticated
    def workspace():
        return render_template('platform_workspace.html', organizations=directory.memberships(g.platform_actor),
                               owner=directory.is_platform_owner(g.platform_actor), selected=None)

    @bp.get('/service-requests')
    @authenticated
    def requests_page():
        return render_template('service_requests.html', requests=service_requests.list_for(g.platform_actor))

    @bp.get('/reservations')
    @authenticated
    def reservations_page():
        quotes = reservations.list_for(g.platform_actor)
        return render_template('reservations.html', quotes=quotes,
                               **review_links(app, g.platform_actor, quotes),
                               payment_enabled=app.extensions['tenant_orders'].gateway is not None)

    @bp.get('/reservations/<identifier>')
    @authenticated
    def reservation_page(identifier):
        quotes = [reservations.get(g.platform_actor, identifier)]
        return render_template('reservations.html', quotes=quotes,
                               **review_links(app, g.platform_actor, quotes),
                               payment_enabled=app.extensions['tenant_orders'].gateway is not None)

    @bp.get('/goods-orders')
    @authenticated
    def goods_orders_page():
        return render_template('goods_orders.html', orders=app.extensions['tenant_orders'].list_for(g.platform_actor))

    @bp.get('/goods-orders/<identifier>')
    @authenticated
    def goods_order_page(identifier):
        return render_template('goods_orders.html', orders=[app.extensions['tenant_orders'].get(g.platform_actor, identifier)])

    @bp.post('/api/goods/quotes/<identifier>/order')
    @authenticated
    def prepare_order(identifier):
        data = request.get_json()
        if set(data) != {'consent'} or data['consent'] is not True:
            raise ValueError('Explicit order preparation consent required')
        return jsonify(app.extensions['tenant_orders'].prepare(g.platform_actor, identifier)), 201

    @bp.post('/api/goods/orders/<identifier>/<action>')
    @authenticated
    def order_action(identifier, action):
        data = request.get_json()
        service = app.extensions['tenant_orders']
        if action in {'dispatch', 'capture'}:
            if set(data) != {'consent'} or data['consent'] is not True:
                raise ValueError('Explicit sandbox payment consent required')
            operation = service.dispatch if action == 'dispatch' else service.capture
        elif action in {'reconcile', 'cancel'}:
            if data != {}:
                raise ValueError('Invalid fields')
            operation = service.reconcile if action == 'reconcile' else service.cancel_prepared
        else:
            raise ValueError('Unsupported operation')
        return jsonify(operation(g.platform_actor, identifier))

    @bp.post('/api/goods/orders/<identifier>/fulfillment')
    @authenticated
    def goods_fulfillment(identifier):
        data = request.get_json()
        if set(data) != {'state', 'version', 'reason'}:
            raise ValueError('Invalid fields')
        return jsonify(app.extensions['tenant_orders'].fulfill(
            g.platform_actor, identifier, data['state'], data['version'], data['reason']))

    @bp.post('/api/stores/<slug>/goods/quotes')
    @authenticated
    def goods_quote(slug):
        data = request.get_json()
        if set(data) != {'sku', 'quantity', 'request_key'}:
            raise ValueError('Invalid fields')
        return jsonify(reservations.quote(g.platform_actor, slug, data['sku'],
                                          data['quantity'], data['request_key'])), 201

    @bp.post('/api/goods/quotes/<identifier>/hold')
    @authenticated
    def hold_goods(identifier):
        data = request.get_json()
        if set(data) != {'consent'} or data['consent'] is not True:
            raise ValueError('Explicit inventory-hold consent required')
        return jsonify(reservations.reserve(g.platform_actor, identifier))

    @bp.post('/api/goods/quotes/<identifier>/cancel')
    @authenticated
    def cancel_hold(identifier):
        if request.get_json() != {}:
            raise ValueError('Invalid fields')
        return jsonify(reservations.cancel(g.platform_actor, identifier))

    @bp.post('/api/stores/<slug>/services/<sku>/requests')
    @authenticated
    def create_service_request(slug, sku):
        data = request.get_json()
        if set(data) != {'request_key', 'requirements'}:
            raise ValueError('Invalid fields')
        result = service_requests.create(g.platform_actor, slug, sku, data['request_key'], data['requirements'])
        return jsonify(result), 201

    @bp.post('/api/service-requests/<identifier>/state')
    @authenticated
    def service_state(identifier):
        data = request.get_json()
        if set(data) != {'state', 'version'}:
            raise ValueError('Invalid fields')
        return jsonify(service_requests.transition(g.platform_actor, identifier, data['state'], data['version']))

    @bp.get('/workspace/<organization>')
    @authenticated
    def organization_workspace(organization):
        identity = directory.identity(g.platform_actor, organization)
        return render_template('platform_workspace.html', organizations=directory.memberships(g.platform_actor),
            owner=directory.is_platform_owner(g.platform_actor), selected=identity,
            products=catalog(organization).export(g.platform_actor))

    @bp.get('/owner')
    @authenticated
    def owner_page():
        return render_template('platform_owner.html', applications=directory.applications(g.platform_actor))

    @bp.get('/owner/operations')
    @authenticated
    def operations_page():
        from commerce.operations import owner_operations
        report = owner_operations(directory, g.platform_actor, app.extensions['tenant_orders'], qday=app.extensions.get('qday_orders'))
        return render_template('platform_operations.html', report=report)

    @bp.get('/api/owner/operations')
    @authenticated
    def operations_report():
        from commerce.operations import owner_operations
        return jsonify(owner_operations(directory, g.platform_actor, app.extensions['tenant_orders'], qday=app.extensions.get('qday_orders')))

    @bp.post('/api/merchant/applications')
    @authenticated
    def apply():
        data = request.get_json()
        if set(data) != {'name', 'slug'}:
            raise ValueError('Invalid fields')
        organization = directory.apply(g.platform_actor, data['name'], data['slug'])
        return jsonify(organization_id=organization, status='pending'), 201

    @bp.post('/api/owner/merchants/<organization>/decision')
    @authenticated
    def decide(organization):
        data = request.get_json()
        if set(data) != {'status', 'reason'}:
            raise ValueError('Invalid fields')
        directory.decide(g.platform_actor, organization, data['status'], data['reason'])
        return jsonify(updated=True)

    @bp.get('/api/merchant/organizations/<organization>/catalog')
    @authenticated
    def products(organization):
        return jsonify(products=catalog(organization).export(g.platform_actor))

    @bp.post('/api/merchant/organizations/<organization>/catalog')
    @authenticated
    def create_product(organization):
        data = request.get_json()
        if set(data) != {'product'}:
            raise ValueError('Invalid fields')
        product = catalog(organization).create(g.platform_actor, data['product'])
        return jsonify(product=product.model_dump(mode='json')), 201

    @bp.post('/api/merchant/organizations/<organization>/catalog/import/preview')
    @authenticated
    def preview_import(organization):
        directory.identity(g.platform_actor, organization)
        data = request.get_json()
        if set(data) != {'csv'}:
            raise ValueError('Invalid fields')
        return jsonify(products=[p.model_dump(mode='json') for p in parse_catalog_csv(data['csv'])])

    @bp.post('/api/merchant/organizations/<organization>/catalog/import')
    @authenticated
    def import_products(organization):
        data = request.get_json()
        if set(data) != {'products'}:
            raise ValueError('Invalid fields')
        rows = catalog(organization).upsert(g.platform_actor, data['products'])
        return jsonify(products=[p.model_dump(mode='json') for p in rows])

    @bp.post('/api/merchant/organizations/<organization>/catalog/<sku>/stock')
    @authenticated
    def stock(organization, sku):
        data = request.get_json()
        if set(data) != {'delta', 'reason', 'version'}:
            raise ValueError('Invalid fields')
        product = catalog(organization).adjust_stock(g.platform_actor, sku, data['delta'],
                                                   data['reason'], expected_version=data['version'])
        return jsonify(product=product.model_dump(mode='json'))

    @bp.post('/api/stores/<slug>/recommend')
    def recommend(slug):
        from ai.agent import AIShoppingService
        from web.auth import current_actor_id
        from web.market_references import configured_market_service
        if not any(s['slug'] == slug for s in directory.stores()):
            return jsonify(error='Store unavailable'), 404
        data = request.get_json()
        query = data.get('query')
        if set(data) != {'query'} or not isinstance(query, str) or not 1 <= len(query.strip()) <= 500:
            raise ValueError('Invalid shopping query')
        if not getattr(config, 'AI_PROVIDER', ''):
            return jsonify(error='AI assistance is currently unavailable'), 503
        limits = current_app.extensions['shared_request_limits']
        actor = current_actor_id()
        if (not limits.allow('inference-global', 'all', limit=10, window=60)
                or not limits.allow('inference', actor, limit=5, window=60)):
            return jsonify(error='AI request limit reached. Please try later.'), 429
        published = PublishedCatalog(directory, slug)
        if not published.list_products():
            return jsonify(error='This merchant has not published any offerings yet'), 409
        market = configured_market_service(current_app._get_current_object(), config)
        result = AIShoppingService(config, published, market_service=market).recommend(query.strip(), actor_id=actor)
        if result.fallback:
            return jsonify(error='AI assistance is temporarily unavailable'), 503
        return jsonify(result.model_dump(mode='json'))

    app.register_blueprint(bp)
    from web.community_routes import register_community
    register_community(app, directory)
    if not getattr(config, 'REACTIVE_SAMPLE_PROFILE', False):
        from web.order_assistance import register_order_assistance
        register_order_assistance(app)
