#!/usr/bin/env python3
"""Local console transport. No RCON password or network administration port."""
import fcntl
import os
from pathlib import Path
import sys
import time

FIFO = Path('/run/vhbchieu-minecraft/console.fifo')
LOG = Path('/srv/minecraft-server/runtime/logs/latest.log')


def command(text, expect=None, timeout=90):
    if not text or '\n' in text or '\r' in text:
        raise ValueError('Send exactly one nonempty command')
    with open('/run/vhbchieu-minecraft/console.lock', 'a') as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        with LOG.open('rb') as log:
            log.seek(0, os.SEEK_END)
            fd = os.open(FIFO, os.O_WRONLY | os.O_NONBLOCK)
            try:
                os.write(fd, (text + '\n').encode())
            finally:
                os.close(fd)
            if expect is None:
                time.sleep(0.7)
                return log.read().decode(errors='replace').strip() or f'Sent: {text}'
            deadline = time.monotonic() + timeout
            response = ''
            while time.monotonic() < deadline:
                response += log.read().decode(errors='replace')
                expected = (expect,) if isinstance(expect, str) else expect
                if any(marker in response for marker in expected):
                    return response.strip()
                time.sleep(0.2)
            raise TimeoutError(f'No acknowledgement for {text!r}: {response[-1500:]}')


if __name__ == '__main__':
    print(command(' '.join(sys.argv[1:])))
