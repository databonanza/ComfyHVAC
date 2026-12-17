"""Unauthenticated LAN announcements. Discovery never grants control."""
import asyncio
import json
import socket
import time
from store import allowed, private_ip

PORT = 45678


class Discovery:
    def __init__(self, group, cidrs):
        self.group = group
        self.cidrs = cidrs
        self.seen = {}

    def entries(self):
        now = time.ticks_ms()
        for ident in list(self.seen):
            if time.ticks_diff(now, self.seen[ident][0]) > 90000:
                del self.seen[ident]
        return [{"id": k, "ip": v[1], "name": v[2]} for k, v in self.seen.items()
                if k not in self.group.g["devices"]]

    async def run(self):
        sock = socket.socket(socket.AF_INET, socket.SOCK_DGRAM)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_BROADCAST, 1)
        sock.setsockopt(socket.SOL_SOCKET, socket.SO_REUSEADDR, 1)
        sock.setblocking(False)
        sock.bind(("0.0.0.0", PORT))
        last = time.ticks_add(time.ticks_ms(), -30000)
        try:
            while True:
                now = time.ticks_ms()
                if time.ticks_diff(now, last) >= 30000:
                    last = now
                    d = self.group.g["devices"][self.group.id]
                    data = json.dumps({"id": self.group.id, "name": d["name"]}).encode()
                    for cidr in self.cidrs:
                        try:
                            base, bits = cidr.split("/")
                            p = private_ip(base)
                            n = (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]
                            b = int(bits)
                            if not 8 <= b <= 30:
                                continue
                            n |= (1 << (32-b)) - 1
                            dest = ".".join(str((n >> shift) & 255) for shift in (24,16,8,0))
                            sock.sendto(data, (dest, PORT))
                        except (OSError, ValueError):
                            pass
                for _ in range(4):
                    try:
                        data, addr = sock.recvfrom(256)
                    except OSError:
                        break
                    if not allowed(addr[0], self.cidrs):
                        continue
                    try:
                        obj = json.loads(data)
                        ident, name = obj["id"], obj["name"]
                        if (ident != self.group.id and len(ident) == 16 and
                            all(c in "0123456789abcdef" for c in ident) and
                            isinstance(name, str) and 1 <= len(name) <= 32 and
                            (ident in self.seen or len(self.seen) < 16)):
                            self.seen[ident] = (now, addr[0], name)
                    except (ValueError, KeyError, TypeError):
                        pass
                await asyncio.sleep(1)
        finally:
            sock.close()
        
