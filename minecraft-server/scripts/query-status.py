#!/usr/bin/env python3
"""Minecraft status and ping check; run on Windows or Linux with standard Python."""
import json
import socket
import struct
import sys
import time


def varint(value):
    value &= 0xffffffff
    result = bytearray()
    while True:
        part = value & 127
        value >>= 7
        result.append(part | (128 if value else 0))
        if not value:
            return bytes(result)


def receive(sock, count):
    data = b''
    while len(data) < count:
        chunk = sock.recv(count - len(data))
        if not chunk:
            raise EOFError('Server closed connection')
        data += chunk
    return data


def read_varint(sock):
    value = 0
    for shift in range(0, 35, 7):
        byte = receive(sock, 1)[0]
        value |= (byte & 127) << shift
        if not byte & 128:
            return value
    raise ValueError('Invalid VarInt')


def packet(sock, payload):
    sock.sendall(varint(len(payload)) + payload)


def query(host, port, protocol=-1):
    with socket.create_connection((host, port), timeout=8) as sock:
        address = host.encode()
        packet(sock, b'\x00' + varint(protocol) + varint(len(address)) + address + struct.pack('>H', port) + b'\x01')
        packet(sock, b'\x00')
        length = read_varint(sock)
        if length > 1024 * 1024 or read_varint(sock) != 0:
            raise ValueError('Invalid status packet')
        info = json.loads(receive(sock, read_varint(sock)))
        payload = struct.pack('>q', time.time_ns() // 1000000)
        started = time.monotonic()
        packet(sock, b'\x01' + payload)
        if read_varint(sock) != 9 or receive(sock, 9) != b'\x01' + payload:
            raise ValueError('Invalid pong')
        return {'host': host, 'port': port, 'latency_ms': round((time.monotonic() - started) * 1000, 2), 'status': info}


if __name__ == '__main__':
    print(json.dumps(query(sys.argv[1] if len(sys.argv) > 1 else '192.168.1.245',
                           int(sys.argv[2]) if len(sys.argv) > 2 else 25565,
                           int(sys.argv[3]) if len(sys.argv) > 3 else -1), indent=2))
