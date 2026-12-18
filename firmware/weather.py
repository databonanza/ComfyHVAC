"""Optional US ZIP weather for display only. HVAC control never uses this data."""
import asyncio
import json
import time
from store import load, save

INTERVAL_MS = 30 * 60 * 1000
STALE_MS = 90 * 60 * 1000


def settings(obj):
    if not isinstance(obj, dict) or type(obj.get("enabled")) is not bool:
        raise ValueError("Invalid weather settings")
    zip_code = obj.get("zip", "")
    if not isinstance(zip_code, str) or (zip_code and
            (len(zip_code) != 5 or not all(c in "0123456789" for c in zip_code))):
        raise ValueError("Enter a five-digit US ZIP code")
    if obj["enabled"] and not zip_code:
        raise ValueError("ZIP code required")
    return {"enabled": obj["enabled"], "zip": zip_code}


def coordinates(data):
    place = data["places"][0]
    lat, lon = float(place["latitude"]), float(place["longitude"])
    if not (-90 <= lat <= 90 and -180 <= lon <= 180):
        raise ValueError("Invalid coordinates")
    return lat, lon, str(place["place name"])[:80], str(place["state abbreviation"])[:8]


def temperature(data):
    value = data["current"]["temperature_2m"]
    if type(value) not in (int, float) or not -150 <= value <= 160:
        raise ValueError("Invalid temperature")
    return round(value, 1)


async def get_json(host, path, ca_file):
    import ssl
    ctx = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
    ctx.verify_mode = ssl.CERT_REQUIRED
    ctx.load_verify_locations(cafile=ca_file)
    reader, writer = await asyncio.open_connection(host, 443, ssl=ctx, server_hostname=host)
    try:
        writer.write(("GET %s HTTP/1.1\r\nHost: %s\r\nAccept: application/json\r\n"
                      "Accept-Encoding: identity\r\nConnection: close\r\n\r\n" %
                      (path, host)).encode())
        await writer.drain()
        header = b""
        while b"\r\n\r\n" not in header:
            chunk = await reader.read(256)
            if not chunk or len(header) + len(chunk) > 4096:
                raise ValueError("Invalid weather response")
            header += chunk
        header, body = header.split(b"\r\n\r\n", 1)
        lines = header.decode().split("\r\n")
        if len(lines[0].split()) < 2 or lines[0].split()[1] != "200":
            raise ValueError("Weather service unavailable")
        headers = {}
        for line in lines[1:]:
            key, val = line.split(":", 1)
            headers[key.lower()] = val.strip().lower()
        if headers.get("content-encoding", "identity") != "identity":
            raise ValueError("Unsupported weather encoding")
        limit = 8192
        if headers.get("transfer-encoding") == "chunked":
            # Decode incrementally, including bytes already read with the headers.
            async def take(n):
                nonlocal body
                while len(body) < n:
                    part = await reader.read(n - len(body))
                    if not part:
                        raise ValueError("Truncated weather response")
                    body += part
                result, body = body[:n], body[n:]
                return result
            result = b""
            while True:
                line = b""
                while not line.endswith(b"\r\n"):
                    line += await take(1)
                    if len(line) > 32:
                        raise ValueError("Invalid chunk")
                size = int(line.strip().split(b";", 1)[0], 16)
                if size == 0:
                    break
                if size < 0 or len(result) + size > limit:
                    raise ValueError("Weather response too large")
                result += await take(size)
                if await take(2) != b"\r\n":
                    raise ValueError("Invalid chunk")
            body = result
        elif "transfer-encoding" in headers:
            raise ValueError("Unsupported weather transfer")
        elif "content-length" in headers:
            n = int(headers["content-length"])
            if not 0 <= n <= limit or len(body) > n:
                raise ValueError("Weather response too large")
            if len(body) < n:
                body += await reader.readexactly(n - len(body))
        else:
            while True:
                part = await reader.read(256)
                if not part:
                    break
                body += part
                if len(body) > limit:
                    raise ValueError("Weather response too large")
        return json.loads(body)
    finally:
        writer.close()
        try:
            await writer.wait_closed()
        except Exception:
            pass


class Weather:
    def __init__(self):
        try:
            self.config = settings(load("weather.json"))
        except (OSError, ValueError, TypeError):
            self.config = {"enabled": False, "zip": ""}
        self.value = None
        self.place = ""
        self.updated = None
        self.age_ms = 0
        self.age_tick = time.ticks_ms()
        self.error = ""
        self.generation = 0

    def configure(self, obj):
        cfg = settings(obj)
        save("weather.json", cfg)
        self.config = cfg
        self.generation += 1
        self.value = self.updated = None
        self.age_ms = 0
        self.place = self.error = ""

    def snapshot(self):
        age = None if self.updated is None else min(604800, self.age_ms +
            max(0, time.ticks_diff(time.ticks_ms(), self.age_tick))) // 1000
        return {"settings": self.config, "temperature": self.value, "place": self.place,
                "age_seconds": age, "stale": age is not None and age * 1000 > STALE_MS,
                "error": self.error}

    async def run(self):
        cached_zip, location, next_try = "", None, time.ticks_ms()
        last_generation, delay = -1, 60
        while True:
            now = time.ticks_ms()
            if self.updated is not None:
                self.age_ms = min(604800000, self.age_ms + max(0, time.ticks_diff(now, self.age_tick)))
            self.age_tick = now
            gen = self.generation
            if gen != last_generation:
                last_generation, delay, next_try = gen, 60, now
            cfg = self.config
            if cfg["enabled"] and time.ticks_diff(now, next_try) >= 0:
                try:
                    if cached_zip != cfg["zip"] or location is None:
                        data = await asyncio.wait_for(get_json("api.zippopotam.us",
                            "/us/" + cfg["zip"], "weather-ca.pem"), 25)
                        location = coordinates(data)
                        cached_zip = cfg["zip"]
                    lat, lon, city, region = location
                    data = await asyncio.wait_for(get_json("api.open-meteo.com",
                        "/v1/forecast?latitude=%.4f&longitude=%.4f&current=temperature_2m&temperature_unit=fahrenheit" %
                        (lat, lon), "weather-ca.pem"), 25)
                    value = temperature(data)
                    if gen == self.generation:
                        self.value, self.place = value, city + ", " + region
                        self.updated, self.error = time.ticks_ms(), ""
                        self.age_ms, self.age_tick = 0, self.updated
                        delay = INTERVAL_MS // 1000
                except Exception:
                    if gen == self.generation:
                        self.error = "Weather unavailable; check internet, clock and weather CA"
                next_try = time.ticks_add(time.ticks_ms(), delay * 1000)
                delay = min(INTERVAL_MS // 1000, delay * 2)
            await asyncio.sleep(5)
