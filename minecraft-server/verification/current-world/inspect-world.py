#!/usr/bin/env python3
"""Read-only world metadata and selected configuration fingerprints (no secrets)."""
import gzip
import hashlib
import io
import json
from pathlib import Path
import struct
import sys


def nbt(path):
    stream = io.BytesIO(gzip.decompress(path.read_bytes()))

    def number(fmt):
        return struct.unpack('>' + fmt, stream.read(struct.calcsize(fmt)))[0]

    def string():
        return stream.read(number('H')).decode('utf-8', errors='replace')

    def value(kind):
        if kind in (1, 2, 3, 4, 5, 6):
            return number({1: 'b', 2: 'h', 3: 'i', 4: 'q', 5: 'f', 6: 'd'}[kind])
        if kind == 7:
            return list(stream.read(number('i')))
        if kind == 8:
            return string()
        if kind == 9:
            subtype, length = number('B'), number('i')
            return [value(subtype) for _ in range(length)]
        if kind == 10:
            result = {}
            while (subtype := number('B')) != 0:
                key = string()
                result[key] = value(subtype)
            return result
        if kind in (11, 12):
            return [number('i' if kind == 11 else 'q') for _ in range(number('i'))]
        raise ValueError(f'Unsupported NBT type {kind}')

    assert number('B') == 10
    string()
    result = value(10)
    assert stream.read() == b''
    return result


def fingerprint(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def summary(runtime):
    world = runtime / 'world'
    dimensions = {}
    for name in ('overworld', 'the_nether', 'the_end'):
        folder = world / 'dimensions/minecraft' / name
        entry = {}
        for filename in ('world_gen_settings.dat', 'world_border.dat', 'world_clocks.dat'):
            path = folder / 'data/minecraft' / filename
            if path.is_file():
                entry[filename] = nbt(path)
        entry['region_files'] = len(list(folder.glob('region/*.mca')))
        dimensions[name] = entry
    players = {name: len(list((world / 'players' / name).glob('*')))
               for name in ('data', 'advancements', 'stats')}
    kept = ['whitelist.json', 'ops.json', 'banned-players.json', 'banned-ips.json',
            'permissions.yml', 'plugins/GSit/config.yml', 'plugins/chestsort-plus/config.yml',
            'paper.jar']
    hashes = {name: fingerprint(runtime / name) for name in kept if (runtime / name).is_file()}
    hashes.update({str(path.relative_to(runtime)): fingerprint(path)
                   for path in sorted((runtime / 'plugins').glob('*.jar'))})
    return {'dimensions': dimensions, 'players': players, 'preserved_sha256': hashes,
            'whitelist': json.loads((runtime / 'whitelist.json').read_text()),
            'level_metadata': nbt(world / 'level.dat')}


if __name__ == '__main__':
    print(json.dumps(summary(Path(sys.argv[1] if len(sys.argv) > 1 else
                                  '/srv/minecraft-server/runtime')), indent=2))
