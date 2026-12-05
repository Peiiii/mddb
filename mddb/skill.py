"""Ship one skill source through the repository, npm archive and wheel."""
from pathlib import Path
import shutil
import tempfile


def source():
    package = Path(__file__).resolve().parent
    for candidate in (package / 'bundled_skill', package.parent / 'skills/mddb'):
        if (candidate / 'SKILL.md').is_file():
            return candidate
    raise FileNotFoundError('Bundled MDDB Skill is missing; reinstall the package')


def install(parent):
    """Install atomically into an explicit directory, never replace user edits."""
    original = source()
    parent = Path(parent).expanduser().resolve()
    parent.mkdir(parents=True, exist_ok=True)
    target = parent / 'mddb'
    if target.exists() or target.is_symlink():
        expected = {p.relative_to(original): p.read_bytes() for p in original.rglob('*') if p.is_file()}
        actual = {p.relative_to(target): p.read_bytes() for p in target.rglob('*') if p.is_file()} if target.is_dir() and not target.is_symlink() else {}
        if expected == actual and expected:
            return target
        raise FileExistsError(f'Skill already exists with different contents: {target}; no files changed')
    with tempfile.TemporaryDirectory(prefix='.mddb-skill-', dir=parent) as staging:
        folder = Path(staging) / 'mddb'
        shutil.copytree(original, folder)
        folder.rename(target)
    return target
