"""Byte-preserving edits and optimistic atomic persistence."""
from dataclasses import dataclass
from pathlib import Path
import difflib
import fcntl
import hashlib
import os
import stat
import tempfile

class ConflictError(ValueError):
    pass

@dataclass
class Edit:
    start: int
    end: int
    replacement: str

@dataclass
class Snapshot:
    path: Path
    original_bytes: bytes
    text: str

    @classmethod
    def read(cls, path):
        path = Path(path).resolve(strict=True)
        if not path.is_file():
            raise ValueError('source must be a regular file')
        data = path.read_bytes()
        return cls(path, data, data.decode('utf-8', errors='strict'))

    @property
    def revision(self):
        return hashlib.sha256(self.original_bytes).hexdigest()

    def apply(self, edit):
        return self.text[:edit.start] + edit.replacement + self.text[edit.end:]

    def diff(self, candidate):
        if candidate == self.text:
            return ''
        return ''.join(difflib.unified_diff(self.text.splitlines(True), candidate.splitlines(True),
                                           fromfile=str(self.path), tofile=str(self.path)))

    def commit(self, candidate):
        if candidate == self.text:
            return
        temporary = None
        try:
            with self.path.open('rb') as locked:
                fcntl.flock(locked, fcntl.LOCK_EX)
                original_stat = os.fstat(locked.fileno())
                fd, temporary = tempfile.mkstemp(prefix='.mddb-', dir=self.path.parent)
                with os.fdopen(fd, 'wb') as output:
                    os.fchmod(output.fileno(), stat.S_IMODE(original_stat.st_mode))
                    output.write(candidate.encode('utf-8'))
                    output.flush()
                    os.fsync(output.fileno())
                try:
                    with self.path.open('rb') as current:
                        now = os.fstat(current.fileno())
                        if ((now.st_dev, now.st_ino) != (original_stat.st_dev, original_stat.st_ino)
                                or hashlib.sha256(current.read()).hexdigest() != self.revision):
                            raise ConflictError('source changed; reread before applying the edit')
                except FileNotFoundError as error:
                    raise ConflictError('source disappeared; reread') from error
                os.replace(temporary, self.path)
                temporary = None
        finally:
            if temporary is not None:
                os.unlink(temporary)

def create_file(path, text):
    """Atomically create a new UTF-8 source, never overwriting an existing path."""
    path = Path(path)
    temporary = None
    try:
        fd, temporary = tempfile.mkstemp(prefix='.mddb-', dir=path.parent)
        with os.fdopen(fd, 'wb') as output:
            output.write(text.encode('utf-8'))
            output.flush()
            os.fsync(output.fileno())
        os.link(temporary, path)
    finally:
        if temporary is not None:
            os.unlink(temporary)
