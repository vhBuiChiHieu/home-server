#!/usr/bin/env python3
"""Hourly HDD snapshot with confirmed save flush and bounded save suspension."""
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import signal
import subprocess
import tarfile
import time

from console import command

ROOT = Path('/srv/minecraft-server')
RUNTIME = ROOT / 'runtime'
DEST = Path('/mnt/data/minecraft-server/backups')
HDD_UUID = '9d2ede65-7654-44fe-9ad8-60c94b3d7ac7'
RETENTION_DAYS = 7


def terminate(signum, frame):
    raise SystemExit(f'Backup interrupted by signal {signum}')


def main():
    signal.signal(signal.SIGTERM, terminate)
    with (ROOT / '.backup.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        actual = subprocess.check_output(
            ['findmnt', '-rn', '-M', '/mnt/data', '-o', 'UUID'], text=True).strip()
        if actual != HDD_UUID:
            raise RuntimeError('Expected HDD is not mounted at /mnt/data; refusing SSD fallback')
        DEST.mkdir(parents=True, exist_ok=True)
        size = sum(p.stat().st_size for p in RUNTIME.rglob('*') if p.is_file())
        if shutil.disk_usage(DEST).free < size * 2 + 2 * 1024**3:
            raise RuntimeError('Insufficient HDD space for staging and archive')
        stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
        stage = DEST / ('.staging-' + stamp)
        stage.mkdir(mode=0o700)
        archive = DEST / ('vhbchieu-' + stamp + '.tar.gz')
        temporary = archive.with_suffix(archive.suffix + '.partial')
        paused = False
        try:
            state = subprocess.check_output(['systemctl', 'show', '-p', 'ActiveState', '--value', 'vhbchieu-minecraft.service'], text=True).strip()
            if state not in ('active', 'inactive', 'failed'):
                raise RuntimeError(f'Server is transitioning ({state}); retry backup after it settles')
            active = state == 'active'
            if active:
                entered = int(subprocess.check_output(['systemctl', 'show', '-p', 'ActiveEnterTimestampMonotonic', '--value', 'vhbchieu-minecraft.service'], text=True)) / 1000000
                started_epoch = time.time() - (time.monotonic() - entered)
                deadline = time.monotonic() + 120
                log = RUNTIME / 'logs/latest.log'
                while not (log.exists() and log.stat().st_mtime >= started_epoch
                           and 'For help, type "help"' in log.read_text(errors='replace')):
                    if time.monotonic() > deadline:
                        raise TimeoutError('Server has not completed startup; retry backup later')
                    time.sleep(1)
                # Mark first so finally restores autosave even if acknowledgement times out.
                paused = True
                print(command('save-off', ('Automatic saving is now disabled', 'Saving is already turned off')), flush=True)
                print(command('save-all flush', 'Saved the game'), flush=True)
            try:
                # Copy to HDD quickly, then resume autosave before compression.
                subprocess.run(['rsync', '-a', '--exclude=logs/', '--exclude=cache/',
                                '--exclude=libraries/', '--exclude=versions/',
                                '--exclude=crash-reports/', '--exclude=session.lock',
                                str(RUNTIME) + '/', str(stage / 'runtime') + '/'],
                               check=True, timeout=240)
                shutil.copy2(ROOT / 'paper-release.json', stage)
                if (ROOT / 'plugin-releases.json').is_file():
                    shutil.copy2(ROOT / 'plugin-releases.json', stage)
                shutil.copytree(ROOT / 'systemd', stage / 'systemd')
                shutil.copytree(ROOT / 'scripts', stage / 'scripts', ignore=shutil.ignore_patterns('__pycache__'))
            finally:
                if paused:
                    print(command('save-on', ('Automatic saving is now enabled', 'Saving is already turned on')), flush=True)
                    paused = False
            metadata = {'created_utc': stamp, 'server': 'VHBchieu Server',
                        'source': str(RUNTIME), 'was_running': active,
                        'release': json.loads((ROOT / 'paper-release.json').read_text())}
            (stage / 'backup-info.json').write_text(json.dumps(metadata, indent=2) + '\n')
            with tarfile.open(temporary, 'w:gz', compresslevel=1) as tar:
                tar.add(stage, arcname='minecraft-server')
            # Read every compressed member before publishing a successful backup.
            with tarfile.open(temporary, 'r:gz') as tar:
                for member in tar:
                    if member.isfile():
                        with tar.extractfile(member) as source:
                            while source.read(1024 * 1024):
                                pass
            os.replace(temporary, archive)
            with archive.open('rb') as source:
                digest = hashlib.file_digest(source, 'sha256').hexdigest()
            archive.with_suffix(archive.suffix + '.sha256').write_text(f'{digest}  {archive.name}\n')
            os.sync()
            # Prune only this job's completed archives, only after successful new backup.
            cutoff = time.time() - RETENTION_DAYS * 86400
            for old in DEST.glob('vhbchieu-*.tar.gz'):
                if old != archive and old.stat().st_mtime < cutoff:
                    old.unlink()
                    old.with_suffix(old.suffix + '.sha256').unlink(missing_ok=True)
            print(f'BACKUP_OK {archive} bytes={archive.stat().st_size} sha256={digest}', flush=True)
        finally:
            if paused:
                print(command('save-on', ('Automatic saving is now enabled', 'Saving is already turned on')), flush=True)
            shutil.rmtree(stage)
            temporary.unlink(missing_ok=True)


if __name__ == '__main__':
    main()
