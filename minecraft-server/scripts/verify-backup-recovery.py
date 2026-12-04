#!/usr/bin/env python3
"""Fault drill: real save commands, simulated rsync failure, verified save recovery."""
import subprocess
from unittest.mock import patch
import backup
from console import command

before = set(backup.DEST.glob('vhbchieu-*.tar.gz'))
staging = set(backup.DEST.glob('.staging-*'))
run = subprocess.run


def fail_rsync(args, *positional, **keywords):
    if args and args[0] == 'rsync':
        raise subprocess.CalledProcessError(23, args)
    return run(args, *positional, **keywords)


with patch.object(subprocess, 'run', fail_rsync):
    try:
        backup.main()
    except subprocess.CalledProcessError as error:
        assert error.returncode == 23
    else:
        raise AssertionError('Fault injection was not exercised')

response = command('save-on', ('Saving is already turned on', 'Automatic saving is now enabled'))
assert 'Saving is already turned on' in response, 'Autosave was not restored by backup failure handler'
assert before == set(backup.DEST.glob('vhbchieu-*.tar.gz')), 'Failed backup was published'
assert staging == set(backup.DEST.glob('.staging-*')), 'Failed staging directory was left behind'
print('BACKUP_FAILURE_RECOVERY_OK: autosave restored, no incomplete published archive, staging cleaned')
