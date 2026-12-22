"""Read-only logical tables shared by live and snapshot views."""
from pathlib import Path
import json

ATTENTION = Path(__file__).parent / 'assets' / 'views' / 'attention'


def mapping(value, where, allowed=None):
    if not isinstance(value, dict):
        raise ValueError(f'{where}: expected an object')
    if allowed is not None and (unknown := value.keys() - set(allowed)):
        raise ValueError(f'{where}: unknown keys {sorted(unknown)}')
    return value


def read_config(path):
    def unique(pairs):
        result = dict(pairs)
        if len(result) != len(pairs):
            raise ValueError(f'{path.name}: duplicate JSON keys')
        return result
    return json.loads(path.read_text(encoding='utf-8'), object_pairs_hook=unique)


class Projection:
    def __init__(self, view, binding=None):
        contract = ATTENTION / 'contract.json' if view == 'attention' else Path(view)
        if contract.is_dir():
            contract = contract / 'contract.json'
        self.template = contract.with_name('index.html')
        self.inputs = [contract]
        spec = mapping(read_config(contract), 'contract', ['version', 'tables', 'references'])
        if type(spec.get('version')) is not int or spec['version'] != 1:
            raise ValueError('expected view contract version 1')
        tables = mapping(spec.get('tables'), 'tables')
        if not tables:
            raise ValueError('empty view contract')
        bindings = {}
        if binding:
            path = contract.with_name('zh.json') if binding == 'zh' else Path(binding)
            self.inputs.append(path)
            bindings = mapping(read_config(path), 'binding', tables)
        self.plan = {}
        for name, fields in tables.items():
            if not mapping(fields, name):
                raise ValueError(f'{name}: no fields')
            config = mapping(bindings.get(name, {}), name, ['table', 'fields', 'values'])
            source = config.get('table', name)
            aliases = mapping(config.get('fields', {}), name, fields)
            values = mapping(config.get('values', {}), name, fields)
            columns = []
            for key, kind in fields.items():
                alias = aliases.get(key, key)
                if not all(isinstance(s, str) and s.strip() for s in (name, source, key, alias)):
                    raise ValueError('table and field names must be non-empty strings')
                enum = isinstance(kind, list) and kind and all(isinstance(k, str) and k for k in kind)
                if not enum and kind not in ('text', 'text?'):
                    raise ValueError(f'{name}.{key}: invalid type')
                replacements = mapping(values.get(key, {}), f'{name}.{key}')
                if replacements and (not enum or any(v not in kind for v in replacements.values())):
                    raise ValueError(f'{name}.{key}: expected declared enum values')
                columns.append((key, alias, kind, replacements))
            self.plan[name] = source, columns

        self.references = spec.get('references', [])
        if not isinstance(self.references, list):
            raise ValueError('references must be an array')
        for ref in self.references:
            mapping(ref, 'reference', ['from', 'to'])
            for end in ('from', 'to'):
                pair = ref.get(end)
                if (not isinstance(pair, list) or len(pair) != 2
                        or not all(isinstance(v, str) for v in pair)
                        or pair[1] not in tables.get(pair[0], {})):
                    raise ValueError(f'invalid reference {end}: expected [table, field]')

    def apply(self, data):
        tables = {}
        for name, (source, fields) in self.plan.items():
            if source not in data['tables']:
                raise ValueError(f'missing table: {source}')
            table = data['tables'][source]
            available = {c['name'] for c in table['columns']}
            for _, alias, _, _ in fields:
                if alias not in available:
                    raise ValueError(f'missing column: {source}.{alias}')
            rows = []
            for i, row in enumerate(table['rows'], 1):
                out = {}
                for key, alias, kind, replacements in fields:
                    value = row[alias]
                    if value is None and kind == 'text?':
                        out[key] = None
                        continue
                    value = replacements.get(value, value)
                    if not isinstance(value, str) or not value.strip() or (isinstance(kind, list) and value not in kind):
                        raise ValueError(f'{source}.{alias} row {i}: expected {kind}')
                    out[key] = value
                rows.append(out)
            tables[name] = {'columns': [{'name': f[0], 'type': 'TEXT'} for f in fields], 'rows': rows}
        return {'tables': tables}
