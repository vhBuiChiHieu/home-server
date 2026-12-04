#!/usr/bin/env python3
"""Serialize graceful service shutdown with backup world copying."""
import fcntl
import os
import signal
import sys
import time
from console import command

pid = int(sys.argv[1])
with open('/srv/minecraft-server/.backup.lock', 'r') as lock:
    deadline = time.monotonic() + 360
    while True:
        try:
            fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
            break
        except BlockingIOError:
            if time.monotonic() > deadline:
                raise TimeoutError('Backup did not finish before shutdown deadline')
            time.sleep(0.5)
    try:
        command('stop')
    except (OSError, FileNotFoundError):
        try:
            os.kill(pid, signal.SIGINT)
        except ProcessLookupError:
            pass
    deadline = time.monotonic() + 120
    while time.monotonic() < deadline:
        try:
            os.kill(pid, 0)
        except ProcessLookupError:
            break
        time.sleep(0.5)
    else:
        raise TimeoutError('Minecraft did not finish graceful shutdown')
