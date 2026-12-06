"""Run on Ubuntu: python3 -m unittest discover -s tests -v."""
import importlib.util
import json
from pathlib import Path
import tempfile
import subprocess
import unittest
from unittest.mock import patch

spec = importlib.util.spec_from_file_location('update_runtime', Path(__file__).parents[1] / 'scripts/update-runtime.py')
deploy = importlib.util.module_from_spec(spec)
spec.loader.exec_module(deploy)


class DeploymentTests(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        root = Path(self.temp.name)
        self.source, self.live = root / 'source', root / 'live'
        self.source.mkdir()
        self.live.mkdir()

    def put(self, root, name, value):
        path = root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_text(value)
        return path

    def test_unmanaged_world_is_preserved_and_removed_managed_file_is_deleted(self):
        self.put(self.source, 'scripts/new.py', 'new')
        self.put(self.live, 'scripts/old.py', 'old')
        world = self.put(self.live, 'runtime/world/level.dat', 'player progress')
        _, paths = deploy.changes(self.source, self.live, {'scripts/old.py': 'old hash'})
        self.assertEqual(paths, ['scripts/new.py', 'scripts/old.py'])
        deploy.publish(self.source, self.live, paths)
        self.assertEqual(world.read_text(), 'player progress')
        self.assertFalse((self.live / 'scripts/old.py').exists())

    def test_rejects_tracked_runtime_and_symlink_escape(self):
        self.put(self.source, 'runtime/world/level.dat', 'bad')
        with self.assertRaises(RuntimeError):
            deploy.managed_files(self.source)
        outside = Path(self.temp.name) / 'outside'
        outside.mkdir()
        (self.live / 'scripts').symlink_to(outside, target_is_directory=True)
        with self.assertRaises(RuntimeError):
            deploy.publish(self.source, self.live, ['scripts/helper.py'])
        with self.assertRaises(RuntimeError):
            deploy.safe_path(self.live, '../outside/file')

    def test_failed_health_restores_code_and_keeps_world(self):
        self.put(self.source, 'scripts/start.sh', 'broken new start')
        self.put(self.source, 'new-file.md', 'new')
        self.put(self.live, 'scripts/start.sh', 'working old start')
        world = self.put(self.live, 'runtime/world/level.dat', 'latest progress')
        self.put(self.live, '.backup.lock', '')
        state = Path(self.temp.name) / 'state'
        state.mkdir()
        with patch.object(deploy, 'ROOT', self.live), patch.object(deploy, 'STATE', state), \
                patch.object(deploy, 'run') as run, patch.object(deploy.subprocess, 'run'), \
                patch.object(deploy, 'health', side_effect=[{'players': 0}, RuntimeError('bad startup')]):
            with self.assertRaisesRegex(RuntimeError, 'bad startup'):
                deploy.apply(self.source, ['scripts/start.sh', 'new-file.md'], True)
            self.assertEqual((self.live / 'scripts/start.sh').read_text(), 'working old start')
            self.assertFalse((self.live / 'new-file.md').exists())
            self.assertEqual(world.read_text(), 'latest progress')
            self.assertEqual(run.call_args_list[-1].args, ('systemctl', 'start', deploy.SERVICE))

    def test_doc_changes_do_not_restart_but_service_changes_do(self):
        self.assertFalse(deploy.needs_restart(['README.md', 'scripts/backup.py']))
        self.assertTrue(deploy.needs_restart(['scripts/start.sh']))
        self.assertTrue(deploy.needs_restart(['systemd/vhbchieu-minecraft.service']))

    def test_failed_deployment_restores_installed_unit_separately_from_source(self):
        name = 'systemd/vhbchieu-minecraft.service'
        self.put(self.source, name, 'new unit')
        self.put(self.live, name, 'old source unit')
        self.put(self.live, '.backup.lock', '')
        state, units = Path(self.temp.name) / 'state', Path(self.temp.name) / 'units'
        state.mkdir()
        self.put(units, 'vhbchieu-minecraft.service', 'old installed unit')
        with patch.object(deploy, 'ROOT', self.live), patch.object(deploy, 'STATE', state), \
                patch.object(deploy, 'UNITS', units), patch.object(deploy, 'run'), \
                patch.object(deploy.subprocess, 'run'), \
                patch.object(deploy, 'health', side_effect=[{'players': 0}, RuntimeError('bad startup')]):
            with self.assertRaisesRegex(RuntimeError, 'bad startup'):
                deploy.apply(self.source, [name], True)
        self.assertEqual((self.live / name).read_text(), 'old source unit')
        self.assertEqual((units / 'vhbchieu-minecraft.service').read_text(), 'old installed unit')

    def test_preflight_allows_crlf_normalization_but_rejects_runtime_migration(self):
        self.put(self.live, 'runtime/paper.jar', 'pinned jar fixture')
        release = json.dumps({'sha256': deploy.digest(self.live / 'runtime/paper.jar')})
        for folder in (self.source, self.live):
            self.put(folder, 'paper-release.json', release)
            self.put(folder, 'plugin-releases.json', '{"plugins": []}')
        self.put(self.source, 'config/permissions.yml', 'defaults: true\n')
        (self.live / 'config').mkdir()
        (self.live / 'config/permissions.yml').write_bytes(b'defaults: true\r\n')
        with patch.object(deploy, 'ROOT', self.live):
            deploy.verify_runtime(self.source)
            self.put(self.source, 'config/permissions.yml', 'defaults: false\n')
            with self.assertRaisesRegex(RuntimeError, 'migration'):
                deploy.verify_runtime(self.source)

    def test_snapshot_uses_commit_and_excludes_dirty_and_untracked_files(self):
        repo = Path(self.temp.name) / 'repo'
        repo.mkdir()
        self.put(repo, 'minecraft-server/README.md', 'committed')
        def git(*args):
            return subprocess.check_output(['git', '-C', str(repo), *args], stderr=subprocess.DEVNULL, text=True).strip()
        git('init')
        git('add', '.')
        git('-c', 'user.name=Deployment Test', '-c', 'user.email=deploy-test@example.invalid', 'commit', '-m', 'fixture')
        commit = git('rev-parse', 'HEAD')
        self.put(repo, 'minecraft-server/README.md', 'dirty local edit')
        self.put(repo, 'minecraft-server/untracked.txt', 'untracked')
        work = Path(self.temp.name) / 'snapshot'
        work.mkdir()
        snapshot = deploy.snapshot(repo, commit, work / 'source')
        self.assertEqual((snapshot / 'README.md').read_text(), 'committed')
        self.assertFalse((snapshot / 'untracked.txt').exists())


if __name__ == '__main__':
    unittest.main()
