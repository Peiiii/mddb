"""Fast, dependency-free checks before packing either distribution."""
import ast
import json
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]


def check_versions(version, package):
    assert package['version'] == version.replace('a', '-alpha.'), 'Python/npm versions disagree'
    channel = 'alpha' if '-' in package['version'] else 'latest'
    assert package['publishConfig']['tag'] == channel, f'This version must publish to {channel}'


def main():
    module = ast.parse((ROOT / 'mddb/__init__.py').read_text())
    version = next(ast.literal_eval(n.value) for n in module.body if isinstance(n, ast.Assign) and any(isinstance(t, ast.Name) and t.id == '__version__' for t in n.targets))
    package = json.loads((ROOT / 'package.json').read_text())
    check_versions(version, package)
    assert not package.get('dependencies'), 'The launcher must remain npm dependency-free'
    for relative in ('LICENSE', 'README.md', 'README.zh-CN.md', 'mddb/assets/quickstart.md', 'mddb/assets/workspace/index.html',
                     'mddb/assets/views/attention/contract.json', 'mddb/assets/views/attention/index.html',
                     'mddb/assets/views/attention/zh.json', 'skills/mddb/SKILL.md', 'mddb/assets/starter/index.html'):
        assert (ROOT / relative).is_file(), f'Missing distribution input: {relative}'
    skill = ROOT / 'skills/mddb/SKILL.md'
    text = skill.read_text()
    assert text.startswith('---\nname: mddb\n')
    for target in re.findall(r'\]\(([^)]+)\)', text):
        if '://' not in target:
            assert (skill.parent / target).is_file(), f'Broken skill reference: {target}'
    assert '[TODO' not in text and 'TODO:' not in text, 'Unfinished skill scaffold'
    print(f'Release inputs OK: Python {version}, npm {package["version"]}')


if __name__ == '__main__':
    main()
