#!/usr/bin/env python3
"""Validate the public feed and refresh only its existing SHA-256 entry."""
import hashlib
import os
import sys
import tempfile
from pathlib import Path

sys.dont_write_bytecode = True
from check_site import NEWS, ROOT, validate_news


def prepare() -> None:
    path = ROOT / NEWS
    manifest = ROOT / 'manifest.sha256'
    if path.is_symlink() or not path.resolve().is_relative_to(ROOT) or manifest.is_symlink():
        raise ValueError('Use files inside the website checkout')
    raw = path.read_bytes()
    count = validate_news(raw)
    current = manifest.read_bytes()
    rows = current.decode('utf-8').splitlines(keepends=True)
    matches = [i for i, row in enumerate(rows) if row.rstrip('\r\n').endswith('  ' + NEWS)]
    if len(matches) != 1:
        raise ValueError('Expected exactly one news entry in manifest.sha256')
    i = matches[0]
    old, sep, name = rows[i].partition('  ')
    if not sep or name.rstrip('\r\n') != NEWS or len(old) != 64 or any(c not in '0123456789abcdef' for c in old):
        raise ValueError('Check the news line in manifest.sha256')
    digest = hashlib.sha256(raw).hexdigest()
    if digest != old:
        rows[i] = digest + sep + name
        with tempfile.NamedTemporaryFile(dir=ROOT, delete=False) as staged:
            temp = Path(staged.name)
            staged.write(''.join(rows).encode('utf-8'))
        try:
            if current != manifest.read_bytes() or raw != path.read_bytes():
                raise ValueError('Files changed during validation. Review them and retry.')
            temp.chmod(manifest.stat().st_mode & 0o777)
            os.replace(temp, manifest)
        finally:
            temp.unlink(missing_ok=True)
    print(f'Validated {count} HN Central items. News checksum is current. No files were published.')


if __name__ == '__main__':
    try:
        prepare()
    except (OSError, ValueError) as error:
        sys.exit(f'News preparation failed. {error}')
