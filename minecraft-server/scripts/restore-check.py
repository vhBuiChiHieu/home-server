#!/usr/bin/env python3
"""Boot a real HDD backup on loopback, without changing the production world."""
import hashlib
import json
from pathlib import Path
import shutil
import subprocess
import tarfile
import time

root = Path('/srv/minecraft-server')
archives = sorted(Path('/mnt/data/minecraft-server/backups').glob('vhbchieu-*.tar.gz'))
archive = archives[-1]
with archive.open('rb') as source:
    checksum = hashlib.file_digest(source, 'sha256').hexdigest()
assert archive.with_suffix(archive.suffix + '.sha256').read_text().split()[0] == checksum
drill = root / 'verification' / ('restore-' + time.strftime('%Y%m%dT%H%M%S'))
drill.mkdir(parents=True, exist_ok=False)
with tarfile.open(archive, 'r:gz') as tar:
    tar.extractall(drill, filter='data')
runtime = drill / 'minecraft-server/runtime'
assert (runtime / 'world/level.dat').is_file()
assert all((runtime / 'world/dimensions/minecraft' / name / 'data/minecraft/game_rules.dat').is_file()
           for name in ('overworld', 'the_nether', 'the_end'))
props = runtime / 'server.properties'
values = dict(line.split('=', 1) for line in props.read_text().splitlines() if '=' in line and not line.startswith('#'))
values.update({'server-ip': '127.0.0.1', 'server-port': '25566', 'motd': 'VHBchieu Restore Verification'})
props.write_text('\n'.join(f'{key}={value}' for key, value in values.items()) + '\n')
# Reuse only immutable downloaded dependencies; worlds come exclusively from HDD archive.
for name in ('cache', 'libraries', 'versions'):
    if (root / 'runtime' / name).exists():
        shutil.copytree(root / 'runtime' / name, runtime / name)
subprocess.run(['chown', '-R', 'vhbmc:vhbmc', str(drill)], check=True)
unit = 'vhbchieu-minecraft-restore-check.service'
try:
    subprocess.run(['systemd-run', '--unit=' + unit, '--uid=vhbmc',
                    '--property=WorkingDirectory=' + str(runtime),
                    '--property=KillSignal=SIGINT', '--property=TimeoutStopSec=120',
                    '/usr/bin/java', '-Xms512M', '-Xmx2G', '-jar', 'paper.jar', '--nogui'], check=True)
    deadline = time.monotonic() + 180
    log = runtime / 'logs/latest.log'
    while time.monotonic() < deadline:
        if log.exists() and 'For help, type "help"' in log.read_text():
            break
        state = subprocess.check_output(['systemctl', 'show', '-p', 'ActiveState', '--value', unit], text=True).strip()
        if state == 'failed':
            raise RuntimeError('Restore server failed; inspect ' + str(log))
        time.sleep(2)
    else:
        raise TimeoutError('Restore server did not reach Done')
    status = subprocess.check_output(['python3', str(root / 'scripts/query-status.py'), '127.0.0.1', '25566'], text=True)
    result = {'archive': str(archive), 'sha256': checksum, 'restored_directory': str(drill),
              'status': json.loads(status), 'verified': ['overworld', 'nether', 'end', 'startup_done', 'status_ping']}
    (drill / 'result.json').write_text(json.dumps(result, indent=2) + '\n')
    print(json.dumps(result, indent=2), flush=True)
finally:
    subprocess.run(['systemctl', 'stop', unit], check=True)
    # Preserve restored world/log/result for review; discard only reproducible dependency copies.
    for name in ('cache', 'libraries', 'versions'):
        target = (runtime / name).resolve()
        if target.is_relative_to(drill.resolve()) and target.exists():
            shutil.rmtree(target)
