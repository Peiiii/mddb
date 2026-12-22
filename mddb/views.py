"""Directory-based discovery and read-only validation for view authors."""
import json
from pathlib import Path
import shutil
import tempfile
from .projection import ATTENTION, Projection
from . import view

STARTER = ATTENTION.parent.parent / 'starter' / 'index.html'


def scaffold(directory, base):
    target = Path(directory)
    if target.exists() or target.is_symlink():
        raise FileExistsError(f'Choose a new view directory: {target}')
    contract = Projection(base).inputs[0]
    target.parent.mkdir(parents=True, exist_ok=True)
    with tempfile.TemporaryDirectory(dir=target.parent) as tmp:
        staged = Path(tmp) / 'view'
        staged.mkdir()
        shutil.copyfile(STARTER, staged / 'index.html')
        shutil.copyfile(contract, staged / 'contract.json')
        if base == 'attention':
            shutil.copyfile(ATTENTION / 'zh.json', staged / 'zh.json')
        staged.rename(target)
    return {'view': str(target), 'template': str(target / 'index.html')}


def discover(directory):
    root = Path(directory)
    if not root.is_dir():
        raise NotADirectoryError(str(root))
    entries = [{'view': 'attention', 'builtin': True}]
    for path in sorted(root.iterdir()):
        if path.is_symlink() or not path.is_dir() or not (path / 'contract.json').is_file():
            continue
        # Listing never loads user code. Absolute paths avoid collisions with built-in names.
        entries.append({'view': str(path.resolve()), 'template_present': (path / 'index.html').is_file()})
    return entries


def reference_warnings(references, tables):
    # Row numbers are enough to locate issues without leaking field values.
    warnings = []
    for ref in references:
        table, field = ref['from']
        target, key = ref['to']
        seen = {}
        for n, row in enumerate(tables[target]['rows'], 1):
            value = row[key]
            if value is None:
                warnings.append(f'{target}.{key} row {n}: empty key')
            elif value in seen:
                warnings.append(f'{target}.{key} rows {seen[value]}, {n}: duplicate key')
            else:
                seen[value] = n
        for n, row in enumerate(tables[table]['rows'], 1):
            if row[field] is not None and row[field] not in seen:
                warnings.append(f'{table}.{field} row {n}: missing target {target}.{key}')
    return warnings


def check(file, name, binding, template):
    projection = Projection(name, binding)
    html = Path(template or projection.template).read_text(encoding='utf-8')
    data = view.payload(Path(file), projection)
    view.render(html, data)
    return {'view': name, 'warnings': reference_warnings(projection.references, data['tables']),
            'rows': {k: len(t['rows']) for k, t in data['tables'].items()},
            'checks': ['contract', 'data', 'template-slot']}


def configure(commands):
    commands = commands.add_parser('views', help='Create, discover and validate independent views').add_subparsers(
        dest='action', required=True)
    init = commands.add_parser('init', help='Create a new view folder without copying source records')
    init.add_argument('directory')
    init.add_argument('--from', dest='base', default='attention', help='attention, a contract file or a view directory')
    listing = commands.add_parser('list', help='List immediate child view directories')
    listing.add_argument('directory', nargs='?', default='.')
    validate = commands.add_parser('check', help='Check schema, records and template slot without executing HTML')
    validate.add_argument('file')
    validate.add_argument('--view', required=True)
    validate.add_argument('--bind')
    validate.add_argument('--template')
    validate.add_argument('--strict', action='store_true', help='Exit 1 on reference warnings')


def run(args):
    if args.action == 'init':
        result = scaffold(args.directory, args.base)
    elif args.action == 'list':
        result = discover(args.directory)
    else:
        result = check(args.file, args.view, args.bind, args.template)
    print(json.dumps(result, ensure_ascii=False))
    return int(args.action == 'check' and args.strict and bool(result['warnings']))
