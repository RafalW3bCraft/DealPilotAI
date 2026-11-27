"""Commerce discussion pages and private merchant support; no anonymous writes."""
from flask import Blueprint, g, jsonify, render_template, request

from commerce.community import BOARDS, Community
from commerce.support_messages import SupportMessages
from web.platform_auth import optional_actor, protect_json_write, verified_account
from web.security_headers import platform_headers


def register_community(app, directory):
    community = Community(directory, create_schema=not directory.schema_managed)
    support = SupportMessages(directory, create_schema=not directory.schema_managed)
    app.extensions.update(community=community, support_messages=support)
    bp = Blueprint('community', __name__)
    bp.before_request(protect_json_write)

    @bp.after_request
    def no_cache(response):
        response.headers['Cache-Control'] = 'no-store'
        response.headers['Referrer-Policy'] = 'no-referrer'
        return platform_headers(response)

    @bp.errorhandler(PermissionError)
    def denied(_):
        return jsonify(error='Content unavailable or access denied'), 403

    @bp.errorhandler(ValueError)
    def invalid(_):
        return jsonify(error='Invalid input or changed record. Reload and check your values.'), 400

    @bp.get('/community')
    def index():
        board = request.args.get('board', 'buying-help')
        page = int(request.args.get('page', '1'))
        return render_template('community.html', boards=BOARDS, board=board, page=page,
            threads=community.threads(board, page), discussion=None, authenticated=optional_actor() is not None)

    @bp.get('/community/<board>/<identifier>')
    def thread_page(board, identifier):
        actor = optional_actor()
        discussion = community.thread(board, identifier, int(request.args.get('page', '1')))
        discussion['own'] = community.owns(actor, 'thread', identifier)
        for reply in discussion['replies']:
            reply['own'] = community.owns(actor, 'reply', reply['id'])
        return render_template('community.html', boards=BOARDS, board=board, discussion=discussion,
                               authenticated=actor is not None, threads=[], page=1)

    @bp.post('/api/community/<board>/threads')
    @verified_account
    def create_thread(board):
        data = request.get_json()
        if set(data) != {'title', 'text'}:
            raise ValueError('Invalid fields')
        return jsonify(community.create_thread(g.platform_actor, board, data['title'], data['text'])), 201

    @bp.post('/api/community/<board>/threads/<identifier>/replies')
    @verified_account
    def reply(board, identifier):
        data = request.get_json()
        if set(data) != {'text'}:
            raise ValueError('Invalid fields')
        return jsonify(community.reply(g.platform_actor, board, identifier, data['text'])), 201

    @bp.post('/api/community/<kind>/<identifier>/<action>')
    @verified_account
    def post_action(kind, identifier, action):
        if request.get_json() != {}:
            raise ValueError('Invalid fields')
        if action == 'delete':
            community.delete(g.platform_actor, kind, identifier)
        elif action == 'report':
            community.report(g.platform_actor, kind, identifier)
        else:
            raise ValueError('Invalid action')
        return jsonify(updated=True)

    @bp.get('/owner/moderation')
    @verified_account
    def moderation():
        return render_template('community_moderation.html', reports=community.reports(g.platform_actor),
                               message_reports=support.reported_messages(g.platform_actor))

    @bp.post('/api/owner/community/<kind>/<identifier>/moderate')
    @verified_account
    def moderate(kind, identifier):
        data = request.get_json()
        if set(data) != {'hidden', 'reason'}:
            raise ValueError('Invalid fields')
        community.moderate(g.platform_actor, kind, identifier, data['hidden'], data['reason'])
        return jsonify(updated=True)

    @bp.get('/messenger')
    @verified_account
    def messenger():
        identifier = request.args.get('conversation')
        items = support.list_for(g.platform_actor)
        selected = None
        if identifier:
            support.messages(g.platform_actor, identifier)
            selected = next((item for item in items if item['id'] == identifier), None)
            if selected is None:
                raise PermissionError('Conversation unavailable')
        return render_template('messenger.html', conversations=items, selected=selected)

    @bp.post('/api/stores/<slug>/support')
    @verified_account
    def open_support(slug):
        data = request.get_json()
        if set(data) - {'request_key', 'product_sku'} or 'request_key' not in data:
            raise ValueError('Invalid fields')
        return jsonify(support.open(g.platform_actor, slug, data['request_key'], data.get('product_sku'))), 201

    @bp.get('/api/support/<identifier>/messages')
    @verified_account
    def support_messages(identifier):
        if not app.extensions['shared_request_limits'].allow(
            'support-read', g.platform_actor, limit=30, window=60):
            return jsonify(error='Too many requests'), 429
        return jsonify(messages=support.messages(g.platform_actor, identifier,
                                                int(request.args.get('after', '0'))))

    @bp.post('/api/support/<identifier>/messages')
    @verified_account
    def send(identifier):
        data = request.get_json()
        if set(data) != {'client_key', 'text'}:
            raise ValueError('Invalid fields')
        return jsonify(support.send(g.platform_actor, identifier, data['client_key'], data['text'])), 201

    @bp.post('/api/support/<identifier>/read')
    @verified_account
    def read(identifier):
        data = request.get_json()
        if set(data) != {'message_id'}:
            raise ValueError('Invalid fields')
        support.mark_read(g.platform_actor, identifier, data['message_id'])
        return jsonify(updated=True)

    @bp.post('/api/support/<identifier>/close')
    @verified_account
    def close(identifier):
        if request.get_json() != {}:
            raise ValueError('Invalid fields')
        support.close_conversation(g.platform_actor, identifier)
        return jsonify(closed=True)

    @bp.post('/api/support/<identifier>/report')
    @verified_account
    def report_message(identifier):
        data = request.get_json()
        if set(data) != {'message_id', 'reason'}:
            raise ValueError('Invalid fields')
        support.report(g.platform_actor, identifier, data['message_id'], data['reason'])
        return jsonify(reported=True)

    app.register_blueprint(bp)
