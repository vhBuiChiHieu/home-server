#!/usr/bin/env python3
"""Deploy committed management source; runtime migrations are deliberately separate."""
import argparse
from datetime import datetime, timezone
import fcntl
import hashlib
import json
import os
from pathlib import Path
import shutil
import subprocess
import sys
import tarfile
import tempfile
import time

ROOT = Path('/srv/minecraft-server')
STATE = Path('/var/lib/vhbchieu-minecraft-deploy')
UNITS = Path('/etc/systemd/system')
SERVICE = 'vhbchieu-minecraft.service'
RESTART_FILES = {'scripts/start.sh', 'scripts/stop.py', 'scripts/console.py',
                 'scripts/console-stdin.py'}


def run(*args, **kwargs):
    return subprocess.run(args, check=True, **kwargs)


def output(*args):
    return subprocess.check_output(args, text=True).strip()


def digest(path):
    if path.is_symlink():
        raise RuntimeError(f'Symlink is not supported: {path}')
    if not path.exists():
        return None
    with path.open('rb') as stream:
        return hashlib.file_digest(stream, 'sha256').hexdigest()


def managed_files(source):
    files = {}
    for path in source.rglob('*'):
        if path.is_symlink():
            raise RuntimeError(f'Symlink is not supported: {path}')
        if path.is_file():
            name = path.relative_to(source).as_posix()
            if name.split('/')[0] in {'runtime', 'staging', '.git'}:
                raise RuntimeError(f'Runtime/generated files must not be tracked: {name}')
            files[name] = digest(path)
    return files


def changes(source, destination, previous):
    files = managed_files(source)
    paths = sorted(name for name in files.keys() | previous.keys()
                   if digest(destination / name) != files.get(name))
    return files, paths


def needs_restart(paths):
    return any(name in RESTART_FILES or name.startswith('systemd/') for name in paths)


def safe_path(root, name):
    path = root / name
    if Path(name).is_absolute() or '..' in Path(name).parts or not path.resolve().is_relative_to(root.resolve()):
        raise RuntimeError(f'Unsafe managed path: {name}')
    # Reject symlinks in parents as well as the leaf.
    if any(p.is_symlink() for p in [path, *path.parents] if p != root.parent):
        raise RuntimeError(f'Symlink in managed path: {name}')
    return path


def publish(source, destination, paths):
    for name in paths:
        target = safe_path(destination, name)
        src = safe_path(source, name)
        if not src.exists():
            target.unlink(missing_ok=True)
            continue
        target.parent.mkdir(parents=True, exist_ok=True, mode=0o755)
        temporary = target.with_name(target.name + '.deploy-partial')
        try:
            shutil.copyfile(src, temporary)
            temporary.chmod(0o755 if name.endswith('.sh') else 0o644)
            os.replace(temporary, target)
        finally:
            temporary.unlink(missing_ok=True)


def service_state():
    state = output('systemctl', 'show', '-p', 'ActiveState', '--value', SERVICE)
    if state not in {'active', 'inactive'}:
        raise RuntimeError(f'Minecraft state is {state}; resolve before deployment')
    return state


def health(active, started=0, timeout=120):
    if not active:
        return {'minecraft': service_state(), 'ping': 'skipped: server was stopped'}
    # Import the installed status client, using the protocol pinned for this release.
    import importlib.util
    spec = importlib.util.spec_from_file_location('minecraft_status', ROOT / 'scripts/query-status.py')
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    deadline = time.monotonic() + timeout
    while True:
        try:
            log = ROOT / 'runtime/logs/latest.log'
            if service_state() != 'active' or log.stat().st_mtime < started or 'Done (' not in log.read_text(errors='replace'):
                raise RuntimeError('Waiting for current startup Done')
            result = module.query('192.168.1.245', 25565, 777)
            if result['status']['version']['protocol'] != 777:
                raise RuntimeError('Unexpected Minecraft protocol')
            return {'minecraft': 'active', 'ping_ms': result['latency_ms'],
                    'players': result['status']['players']['online']}
        except (OSError, EOFError, ValueError, RuntimeError) as error:
            if time.monotonic() >= deadline:
                raise RuntimeError(f'Minecraft health check failed: {error}') from error
            time.sleep(1)


def verify_runtime(source):
    # Changing pinned releases or runtime templates requires an explicitly reviewed migration.
    for name in ('paper-release.json', 'plugin-releases.json'):
        desired = json.loads((source / name).read_text())
        installed = json.loads((ROOT / name).read_text())
        if desired != installed:
            raise RuntimeError(f'{name} changed; use the reviewed release migration flow')
    release = json.loads((source / 'paper-release.json').read_text())
    if digest(ROOT / 'runtime/paper.jar') != release['sha256']:
        raise RuntimeError('Installed Paper hash differs from pin')
    for plugin in json.loads((source / 'plugin-releases.json').read_text())['plugins']:
        if digest(ROOT / 'runtime/plugins' / plugin['filename']) != plugin['sha256']:
            raise RuntimeError(f'Installed {plugin["name"]} hash differs from pin')
    for name in ('config', 'plugins'):
        for path in (source / name).rglob('*'):
            if path.is_file():
                installed = ROOT / path.relative_to(source)
                # Earlier SSH copies sometimes retained CRLF; checkout normalization is safe.
                if not installed.is_file() or path.read_bytes().replace(b'\r\n', b'\n') != installed.read_bytes().replace(b'\r\n', b'\n'):
                    raise RuntimeError(f'{path.relative_to(source)} changed; apply a reviewed runtime/plugin migration first')


def validate(source):
    for path in (source / 'scripts').glob('*.py'):
        compile(path.read_bytes(), str(path), 'exec')
    for path in source.rglob('*.sh'):
        run('bash', '-n', str(path))
    units = sorted(str(p) for p in (source / 'systemd').iterdir())
    run('systemd-analyze', 'verify', *units)


def snapshot(repo, commit, destination):
    archive = destination.parent / 'source.tar'
    run('git', '-c', f'safe.directory={repo}', '-C', str(repo), 'archive',
        '--format=tar', f'--output={archive}', commit, 'minecraft-server')
    with tarfile.open(archive) as tar:
        tar.extractall(destination.parent / 'checkout', filter='data')
    archive.unlink()
    return destination.parent / 'checkout/minecraft-server'


def write_state(data):
    temporary = STATE / 'current.json.partial'
    with temporary.open('w') as stream:
        json.dump(data, stream, indent=2)
        stream.write('\n')
        stream.flush()
        os.fsync(stream.fileno())
    os.replace(temporary, STATE / 'current.json')


def apply(source, paths, active):
    stamp = datetime.now(timezone.utc).strftime('%Y%m%dT%H%M%S.%fZ')
    rollback = STATE / 'rollback' / stamp
    rollback.mkdir(parents=True, mode=0o700)
    for name in paths:
        old = safe_path(ROOT, name)
        if old.is_file():
            saved = rollback / name
            saved.parent.mkdir(parents=True, exist_ok=True)
            shutil.copyfile(old, saved)
    units = [p for p in paths if p.startswith('systemd/')]
    old_units = rollback / '_installed_units'
    old_units.mkdir()
    for name in units:
        unit = UNITS / Path(name).name
        if unit.exists():
            shutil.copyfile(unit, old_units / unit.name)
    restarting = active and needs_restart(paths)
    if restarting:
        if health(True, timeout=0)['players']:
            raise RuntimeError('Players are online; retry deployment when empty')
        run('systemctl', 'stop', SERVICE)
    try:
        with (ROOT / '.backup.lock').open() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            publish(source, ROOT, paths)
            publish(source / 'systemd', UNITS, [Path(p).name for p in units])
            if units:
                run('systemctl', 'daemon-reload')
                if 'systemd/vhbchieu-minecraft-backup.timer' in units:
                    run('systemctl', 'try-restart', 'vhbchieu-minecraft-backup.timer')
        started = time.time()
        if restarting:
            run('systemctl', 'start', SERVICE)
        result = health(active, started if restarting else 0)
        return str(rollback), result
    except BaseException:
        # Restore management code/units only. Never rewind world or player progress.
        if restarting:
            # A broken new stop helper must not prevent restoring the old source.
            subprocess.run(['systemctl', 'stop', SERVICE], check=False)
        with (ROOT / '.backup.lock').open() as lock:
            fcntl.flock(lock, fcntl.LOCK_EX)
            publish(rollback, ROOT, paths)
            publish(old_units, UNITS, [Path(p).name for p in units])
            if units:
                run('systemctl', 'daemon-reload')
                if 'systemd/vhbchieu-minecraft-backup.timer' in units:
                    run('systemctl', 'try-restart', 'vhbchieu-minecraft-backup.timer')
        if restarting:
            run('systemctl', 'start', SERVICE)
        raise


def main():
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument('action', choices=('check', 'deploy', 'status'))
    parser.add_argument('repo', type=Path)
    parser.add_argument('commit')
    args = parser.parse_args()
    if os.geteuid() != 0:
        parser.error('Use scripts/update.sh as the SSH owner')
    STATE.mkdir(mode=0o700, parents=True, exist_ok=True)
    with (STATE / 'deploy.lock').open('a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
        record = STATE / 'current.json'
        previous = json.loads(record.read_text()) if record.exists() else {}
        active = service_state() == 'active'
        if args.action == 'status':
            drift = [name for name, sha in previous.get('files', {}).items() if digest(safe_path(ROOT, name)) != sha]
            print(json.dumps({'checkout_commit': args.commit, 'deployed_commit': previous.get('commit'),
                              'deployed_at': previous.get('deployed_at'), 'source_drift': drift,
                              'health': health(active)}, indent=2))
            return
        with tempfile.TemporaryDirectory(prefix='vhbmc-release-') as work:
            source = snapshot(args.repo.resolve(), args.commit, Path(work) / 'source')
            verify_runtime(source)
            validate(source)
            files, paths = changes(source, ROOT, previous.get('files', {}))
            for name in paths:
                safe_path(ROOT, name)
                if name.startswith(('config/', 'plugins/')) and name not in files:
                    raise RuntimeError(f'{name} removed; use the reviewed runtime/plugin migration flow')
            for unit in (source / 'systemd').iterdir():
                name = f'systemd/{unit.name}'
                if digest(unit) != digest(UNITS / unit.name) and name not in paths:
                    paths.append(name)
            paths.sort()
            report = {'candidate_commit': args.commit, 'deployed_commit': previous.get('commit'),
                      'changed_files': paths, 'restart_required': needs_restart(paths),
                      'runtime_config_applied': False, 'health': health(active)}
            print(json.dumps(report, indent=2), flush=True)
            if args.action == 'check':
                return
            if not paths and previous.get('commit') == args.commit:
                print(json.dumps({'deployment': 'no-op', 'commit': args.commit, 'health': report['health']}, indent=2))
                return
            rollback = previous.get('rollback_source')
            if paths:
                if active and needs_restart(paths) and report['health'].get('players'):
                    raise RuntimeError('Players are online; retry deployment when empty')
                run('systemctl', 'start', 'vhbchieu-minecraft-backup.service')
                if output('systemctl', 'show', '-p', 'Result', '--value', 'vhbchieu-minecraft-backup.service') != 'success':
                    raise RuntimeError('Pre-deployment backup did not succeed')
                active = service_state() == 'active'
                rollback, result = apply(source, paths, active)
            else:
                result = report['health']
            write_state({'commit': args.commit, 'previous_commit': previous.get('commit'),
                         'deployed_at': datetime.now(timezone.utc).isoformat(), 'files': files,
                         'rollback_source': rollback, 'health': result})
            print(json.dumps({'deployment': 'ok', 'commit': args.commit, 'health': result}, indent=2))


if __name__ == '__main__':
    try:
        main()
    except (RuntimeError, subprocess.CalledProcessError, BlockingIOError) as error:
        print(f'DEPLOY_ERROR: {error}', file=sys.stderr)
        raise SystemExit(1)
