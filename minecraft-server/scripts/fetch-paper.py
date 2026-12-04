#!/usr/bin/env python3
"""Download the pinned official stable release, verify SHA256, publish atomically."""
import hashlib
import json
import os
from pathlib import Path
import urllib.request

root = Path(__file__).resolve().parent.parent
release = json.loads((root / 'paper-release.json').read_text())
target = root / 'runtime/paper.jar'
if target.exists():
    with target.open('rb') as source:
        if hashlib.file_digest(source, 'sha256').hexdigest() == release['sha256']:
            print('Pinned Paper jar already verified')
            raise SystemExit(0)
    raise RuntimeError('Existing jar differs from manifest; refusing to overwrite')
temporary = target.with_suffix('.jar.partial')
request = urllib.request.Request(release['url'], headers={
    'User-Agent': 'VHBchieu-Server-Setup/1.0 (ssh://vhbchieu@192.168.1.245)'})
try:
    with urllib.request.urlopen(request, timeout=120) as response, temporary.open('wb') as output:
        while chunk := response.read(1024 * 1024):
            output.write(chunk)
    with temporary.open('rb') as source:
        digest = hashlib.file_digest(source, 'sha256').hexdigest()
    if digest != release['sha256'] or temporary.stat().st_size != release['size']:
        raise RuntimeError('Paper download checksum or size mismatch')
    os.replace(temporary, target)
    print(f'Verified {release["name"]}: {digest}')
finally:
    temporary.unlink(missing_ok=True)
