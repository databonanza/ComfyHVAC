import asyncio
import json
from store import allowed


async def request(reader):
    buf = b""
    while b"\r\n\r\n" not in buf:
        chunk = await reader.read(256)
        if not chunk:
            raise ValueError("closed")
        buf += chunk
        if len(buf) > 2304:
            raise ValueError("headers too large")
    head, body = buf.split(b"\r\n\r\n", 1)
    lines = head.decode().split("\r\n")
    method, path, version = lines[0].split(" ")
    if version != "HTTP/1.1":
        raise ValueError("HTTP version")
    headers = {}
    for line in lines[1:]:
        k, v = line.split(":", 1)
        k = k.strip().lower()
        if k in headers:
            raise ValueError("duplicate header")
        headers[k] = v.strip()
    if "transfer-encoding" in headers:
        raise ValueError("chunked unsupported")
    n = int(headers.get("content-length", "0"))
    if not 0 <= n <= 24576 or len(body) > n:
        raise ValueError("body size")
    if len(body) < n:
        body += await reader.readexactly(n - len(body))
    return method, path, headers, body


async def respond(writer, status, body, content_type="application/json", extra=""):
    if not isinstance(body, bytes):
        body = json.dumps(body).encode()
    head = ("HTTP/1.1 %s\r\nContent-Type: %s\r\nContent-Length: %d\r\n"
            "Connection: close\r\nCache-Control: no-store\r\n"
            "X-Content-Type-Options: nosniff\r\nX-Frame-Options: DENY\r\n"
            "Referrer-Policy: no-referrer\r\n"
            "Content-Security-Policy: default-src 'self'; script-src 'self' 'unsafe-inline'; "
            "style-src 'self' 'unsafe-inline'; frame-ancestors 'none'; base-uri 'none'\r\n"
            "Strict-Transport-Security: max-age=31536000\r\n%s\r\n") % (
                status, content_type, len(body), extra)
    writer.write(head.encode())
    writer.write(body)
    await writer.drain()


async def post(ip, path, data, tls, cidrs, signature=""):
    if not allowed(ip, cidrs):
        raise ValueError("peer outside allowed LAN")
    reader, writer = await asyncio.open_connection(ip, 443, ssl=tls)
    try:
        headers = ("POST %s HTTP/1.1\r\nHost: %s\r\nContent-Type: application/json\r\n"
                   "Content-Length: %d\r\nX-Peer-MAC: %s\r\nConnection: close\r\n\r\n") % (
                       path, ip, len(data), signature)
        writer.write(headers.encode() + data)
        await writer.drain()
        buf = b""
        while b"\r\n\r\n" not in buf:
            part = await reader.read(256)
            if not part or len(buf) + len(part) > 2304:
                raise ValueError("bad response")
            buf += part
        head, body = buf.split(b"\r\n\r\n", 1)
        lines = head.decode().split("\r\n")
        if not lines[0].startswith("HTTP/1.1 200 "):
            raise ValueError("peer rejected")
        h = {}
        for line in lines[1:]:
            k, v = line.split(":", 1)
            h[k.lower()] = v.strip()
        n = int(h["content-length"])
        if not 0 <= n <= 24576 or len(body) > n:
            raise ValueError("response size")
        if len(body) < n:
            body += await reader.readexactly(n - len(body))
        return body, h.get("x-peer-mac", "")
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass

