"""One UTF-8 JSON request and response per line, until the parent closes stdin."""
import json
import sys

from . import markdown, sql, values
from .namespace import Namespace
from .storage import Snapshot


def dispatch(op, params):
    if op not in ('inspect', 'tables', 'query', 'get', 'dump', 'set', 'exec', 'list'):
        raise ValueError(f'unknown operation: {op}')
    if not isinstance(params, dict):
        raise ValueError('params must be an object')
    values.validate(params)
    for flag in ('dryRun', 'done', 'json'):
        if flag in params and not isinstance(params[flag], bool):
            raise ValueError(f'{flag} must be a boolean')

    def string(key):
        if not isinstance(params.get(key), str):
            raise ValueError(f'{key} must be a string')
        return params[key]

    snap = Snapshot.read(string('filePath' if 'filePath' in params else 'file'))
    if op == 'tables':
        return [table.name for table in markdown.parse(snap.text)]
    if op == 'query':
        names, rows = sql.query(snap.text, snap.path.name, string('sql'))
        return [dict(zip(names, row)) for row in rows]
    if op == 'exec':
        candidate = sql.execute(snap.text, snap.path.name, string('sql'))
    else:
        ns = Namespace(snap.text, snap.path.name)
        if op == 'inspect':
            return ns.inspect()
        if op == 'dump':
            return ns.dump()
        if op == 'get':
            return ns.get(string('path'))
        if op == 'set':
            value = params['value']
            if params.get('json') and isinstance(value, str):
                value = values.loads(value)
            candidate = ns.set(string('path'), value)
        else:
            action = string('action')
            if action not in ('check', 'uncheck', 'add'):
                raise ValueError('invalid list action')
            candidate = ns.list_edit(string('name'), action, string('text'), params.get('done', False))

    if params.get('dryRun'):
        return snap.diff(candidate)
    snap.commit(candidate)
    return ''


def respond(line):
    request_id = None
    try:
        request = json.loads(line.decode('utf-8'))
        if not isinstance(request, dict) or type(request.get('id')) not in (int, str):
            raise ValueError('expected a request with an integer or string id')
        request_id = request['id']
        # Reject an unencodable id before applying a write we cannot acknowledge.
        values.dumps(request_id).encode('utf-8')
        result = dispatch(request['op'], request['params'])
        return values.dumps({'id': request_id, 'ok': True, 'result': result}).encode('utf-8')
    except Exception as error:
        # Isolate failures to this request, including unrepresentable SQL results.
        detail = {'code': type(error).__name__, 'message': str(error)}
        return json.dumps({'id': request_id, 'ok': False, 'error': detail}).encode('ascii')


def run():
    try:
        for line in sys.stdin.buffer:
            sys.stdout.buffer.write(respond(line) + b'\n')
            sys.stdout.buffer.flush()
    except BrokenPipeError:
        # The parent exited while an operation was in flight.
        sys.stdout = None
    return 0
