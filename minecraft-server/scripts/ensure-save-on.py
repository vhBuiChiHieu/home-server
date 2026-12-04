#!/usr/bin/env python3
"""Backup service cleanup, including abnormal backup-process termination."""
import subprocess
from console import command

if subprocess.run(['systemctl', 'is-active', '--quiet', 'vhbchieu-minecraft.service']).returncode == 0:
    print(command('save-on', ('Automatic saving is now enabled', 'Saving is already turned on')))
