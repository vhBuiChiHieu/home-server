#!/usr/bin/env python3
"""Read-only verification of the installed artifact and offline backup."""
import hashlib
import json
from pathlib import Path
import tarfile

root = Path('/srv/minecraft-server')
backup = Path('/mnt/data/minecraft-server/backups/vhbchieu-20261206T121007.420272Z.tar.gz')
release = next(p for p in json.loads((root / 'plugin-releases.json').read_text())['plugins'] if p['name'] == 'SharedSpawn')
jar = root / 'runtime/plugins' / release['filename']
payload = jar.read_bytes()
assert len(payload) == release['size']
assert hashlib.sha256(payload).hexdigest() == release['sha256']
assert jar.stat().st_uid == 0 and jar.stat().st_mode & 0o777 == 0o644
with backup.open('rb') as stream:
    archive_hash = hashlib.file_digest(stream, 'sha256').hexdigest()
assert archive_hash == Path(str(backup) + '.sha256').read_text().split()[0]
with tarfile.open(backup) as archive:
    prefix = 'minecraft-server/'
    saved_jar = archive.extractfile(prefix + 'runtime/plugins/' + release['filename']).read()
    assert hashlib.sha256(saved_jar).hexdigest() == release['sha256']
    saved_config = archive.extractfile(prefix + 'runtime/plugins/SharedSpawn/config.yml').read()
    assert saved_config == (root / 'plugins/sharedspawn/src/main/resources/config.yml').read_bytes()
    manifest = json.load(archive.extractfile(prefix + 'plugin-releases.json'))
    assert next(p for p in manifest['plugins'] if p['name'] == 'SharedSpawn') == release
    archive.getmember(prefix + 'runtime/world/level.dat')
print(json.dumps({
    'artifact_sha256': release['sha256'],
    'artifact_size': len(payload),
    'artifact_root_owned_0644': True,
    'backup': str(backup),
    'backup_sha256': archive_hash,
    'backup_includes_verified_jar_config_manifest_world': True,
    'manager': '01Komori',
    'manager_uuid': '683251d0-0dd1-498d-a434-02cc557861a2',
    'initial_enabled': False,
    'initial_point': None,
    'client_death_respawn_test': 'not performed; no player killed',
}, indent=2))
