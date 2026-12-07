"""WSGI application: deploy as a single process behind HTTPS."""
import json
import secrets
import threading
import time
from wsgiref.simple_server import make_server
import os

rooms = {}
lock = threading.Lock()
TTL = 600


def valid_board(data):
    return (isinstance(data, dict) and type(data.get('score')) is int
            and 0 <= data['score'] <= 10**12 and type(data.get('stage')) is int
            and 1 <= data['stage'] <= 100000 and type(data.get('over')) is bool
            and isinstance(data.get('board'), list) and len(data['board']) == 200
            and all(type(x) is int and 0 <= x <= 255 for x in data['board']))


def exchange(data, now):
    for code, room in list(rooms.items()):
        if now - max(p['seen'] for p in room) > TTL:
            del rooms[code]
    action = data.get('action')
    code = data.get('code')
    token = data.get('token')
    if action == 'create':
        if len(rooms) >= 200:
            raise ValueError('Server full')
        code = secrets.token_hex(4).upper()
        while code in rooms:
            code = secrets.token_hex(4).upper()
        rooms[code] = []
    if not isinstance(code, str) or code not in rooms:
        raise ValueError('Room not found')
    room = rooms[code]
    if action in ('create', 'join'):
        if len(room) >= 2:
            raise ValueError('Room full')
        token = secrets.token_urlsafe(24)
        room.append(dict(token=token, seen=now, board=None))
        return dict(code=code, token=token)
    if action != 'sync':
        raise ValueError('Unknown action')
    me = next((p for p in room if p['token'] == token), None)
    if me is None or not valid_board(data.get('state')):
        raise ValueError('Invalid session or board')
    me.update(seen=now, board=data['state'])
    peer = next((p for p in room if p is not me), None)
    return dict(peer=peer['board'] if peer and now-peer['seen'] < 5 else None,
                joined=peer is not None)


def application(env, start_response):
    if env.get('PATH_INFO') == '/health':
        result, status = {'ok': True}, '200 OK'
    else:
        try:
            size = int(env.get('CONTENT_LENGTH') or 0)
            if env.get('PATH_INFO') != '/room' or env.get('REQUEST_METHOD') != 'POST' or not 0 < size <= 8192:
                raise ValueError('Invalid request')
            data = json.loads(env['wsgi.input'].read(size))
            if not isinstance(data, dict):
                raise ValueError('Invalid request')
            with lock:
                result = exchange(data, time.monotonic())
            status = '200 OK'
        except (ValueError, UnicodeError) as e:
            result, status = {'error': str(e)}, '400 Bad Request'
    start_response(status, [('Content-Type', 'application/json'), ('Cache-Control', 'no-store')])
    return [json.dumps(result).encode()]


if __name__ == '__main__':
    with make_server('0.0.0.0', int(os.environ.get('PORT', '8000')), application) as server:
        server.serve_forever()
