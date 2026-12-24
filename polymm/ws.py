"""Minimal asyncio websocket client (RFC 6455, text frames only); stdlib only so it runs without pip."""
import asyncio
import base64
import os
import ssl
import struct
from urllib.parse import urlsplit


class WS:
    def __init__(self, reader, writer):
        self.r, self.w = reader, writer

    @classmethod
    async def connect(cls, url):
        u = urlsplit(url)
        port = u.port or (443 if u.scheme == "wss" else 80)
        r, w = await asyncio.open_connection(
            u.hostname, port, ssl=ssl.create_default_context() if u.scheme == "wss" else None,
            limit=2 ** 24)
        key = base64.b64encode(os.urandom(16)).decode()
        path = (u.path or "/") + (f"?{u.query}" if u.query else "")
        w.write((f"GET {path} HTTP/1.1\r\nHost: {u.hostname}\r\nUpgrade: websocket\r\n"
                 f"Connection: Upgrade\r\nSec-WebSocket-Key: {key}\r\nSec-WebSocket-Version: 13\r\n"
                 "User-Agent: polymm\r\n\r\n").encode())
        status = (await r.readuntil(b"\r\n\r\n")).split(b"\r\n", 1)[0]
        if b" 101 " not in status:
            raise ConnectionError(f"websocket handshake failed: {status!r}")
        return cls(r, w)

    async def _send(self, opcode, data):
        n = len(data)
        head = bytes([0x80 | opcode])
        head += bytes([0x80 | n]) if n < 126 else (
            struct.pack("!BH", 0x80 | 126, n) if n < 65536 else struct.pack("!BQ", 0x80 | 127, n))
        mask = os.urandom(4)  # clients must mask every frame
        self.w.write(head + mask + bytes(b ^ mask[i % 4] for i, b in enumerate(data)))
        await self.w.drain()

    async def send(self, text):
        await self._send(0x1, text.encode())

    async def recv(self):
        """Next text message; answers pings; raises ConnectionError on close."""
        parts = []
        while True:
            b1, b2 = await self.r.readexactly(2)
            n = b2 & 0x7F
            if n == 126:
                n = struct.unpack("!H", await self.r.readexactly(2))[0]
            elif n == 127:
                n = struct.unpack("!Q", await self.r.readexactly(8))[0]
            mask = await self.r.readexactly(4) if b2 & 0x80 else None
            data = await self.r.readexactly(n)
            if mask:
                data = bytes(b ^ mask[i % 4] for i, b in enumerate(data))
            op = b1 & 0x0F
            if op == 0x8:
                raise ConnectionError("websocket closed by server")
            if op == 0x9:
                await self._send(0xA, data)
                continue
            if op in (0x1, 0x2, 0x0):
                parts.append(data)
                if b1 & 0x80:
                    return b"".join(parts).decode()

    def close(self):
        self.w.close()
