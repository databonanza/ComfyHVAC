import asyncio
import json
import time
from security import derive, unhex, hexlify, equal, random_hex, valid_pin
from store import load, save, allowed, private_ip
from transport import request, respond, post


class Web:
    def __init__(self, group, cfg, tls_client, clock, status, runtime=None, clock_changed=None, weather=None):
        self.group = group
        self.cfg = cfg
        self.tls = tls_client
        self.clock = clock
        self.status = status
        self.runtime = runtime
        self.clock_changed = clock_changed
        self.weather = weather
        self.auth = load("auth.json")
        self.sessions = {}
        self.failures = 0
        self.next_try = time.ticks_ms()
        self.busy_login = False
        self.invite = None
        self.peers = {}
        self.peer_seen = {}
        self.active = 0
        self.syncing = False
        self.discovery = None
        with open("index.html", "rb") as f:
            self.page = f.read()

    def session(self, headers):
        cookie = headers.get("cookie", "")
        token = ""
        for part in cookie.split(";"):
            if part.strip().startswith("sid="):
                token = part.strip()[4:]
        entry = self.sessions.get(token)
        if not entry or time.ticks_diff(time.ticks_ms(), entry[0]) >= 0:
            self.sessions.pop(token, None)
            return None
        return entry[1]

    async def login(self, pin):
        now = time.ticks_ms()
        if self.busy_login or time.ticks_diff(now, self.next_try) < 0:
            return None
        if not valid_pin(pin):
            return None
        self.busy_login = True
        try:
            candidate = await derive(pin, unhex(self.auth["salt"]), self.auth["rounds"])
            if not equal(candidate, unhex(self.auth["hash"])):
                self.failures = min(8, self.failures + 1)
                self.next_try = time.ticks_add(time.ticks_ms(), min(300000, 1000 << self.failures))
                return None
            self.failures = 0
            self.next_try = time.ticks_ms()
            if len(self.sessions) >= 4:
                self.sessions = {}
            sid, csrf = random_hex(32), random_hex(24)
            self.sessions[sid] = (time.ticks_add(time.ticks_ms(), 900000), csrf)
            return sid, csrf
        finally:
            self.busy_login = False

    def snapshot(self):
        g = self.group.g
        now = time.ticks_ms()
        peers = {}
        for ident, status in self.peers.items():
            age = time.ticks_diff(now, self.peer_seen.get(ident, now)) // 1000
            peers[ident] = dict(status)
            if age > 75:
                peers[ident]["stale"] = True
            peers[ident]["age_seconds"] = max(0, age)
        return {"id": self.group.id, "rev": g["rev"], "shared": g["shared"],
                "devices": g["devices"], "status": self.status(), "peers": peers,
                "installer": self.runtime.details() if self.runtime else None,
                "discovered": self.discovery.entries() if self.discovery else [],
                "weather": self.weather.snapshot() if self.weather else None}

    def peer_data(self):
        return json.dumps({"sender": self.group.id, "group": self.group.g,
                           "status": self.status()}).encode()

    def accept_peer(self, body, sig, ip):
        if not self.group.verify(body, sig):
            raise ValueError("bad signature")
        obj = json.loads(body)
        sender = obj["sender"]
        if sender == self.group.id or sender not in self.group.g["devices"]:
            raise ValueError("unknown peer")
        if self.group.g["devices"][sender]["host"] != ip:
            raise ValueError("peer address mismatch")
        self.group.merge(obj["group"])
        self.peers[sender] = obj["status"]
        self.peer_seen[sender] = time.ticks_ms()
        return self.peer_data()

    async def sync(self):
        while True:
            if not self.syncing:
                self.syncing = True
                try:
                    for ident, d in list(self.group.g["devices"].items()):
                        if ident == self.group.id or not d["host"]:
                            continue
                        try:
                            body = self.peer_data()
                            data, sig = await asyncio.wait_for(
                                post(d["host"], "/peer", body, self.tls,
                                     self.cfg["lan_cidrs"], self.group.sign(body)), 12)
                            self.accept_peer(data, sig, d["host"])
                        except Exception:
                            self.peers[ident] = {"offline": True}
                            self.peer_seen[ident] = time.ticks_ms()
                finally:
                    self.syncing = False
            await asyncio.sleep(20)

    async def route(self, method, path, h, body, ip):
        # Return status, payload, content type, extra headers.
        def result(data, status="200 OK", extra=""):
            return status, data, "application/json", extra
        if method == "GET" and path == "/":
            return "200 OK", self.page, "text/html; charset=utf-8", ""
        if method == "POST" and path == "/peer":
            data = self.accept_peer(body, h.get("x-peer-mac", ""), ip)
            return result(data, extra="X-Peer-MAC: " + self.group.sign(data) + "\r\n")
        if method == "POST" and path == "/join":
            obj = json.loads(body)
            if (not self.invite or time.ticks_diff(time.ticks_ms(), self.invite[1]) >= 0
                    or not equal(str(obj.get("code", "")).encode(), self.invite[0].encode())):
                return result({"error": "invalid invite"}, "403 Forbidden")
            self.invite = None
            self.group.admit(obj["id"], ip, obj["name"], obj["schedule"])
            return result(self.group.g)
        if method == "POST" and path == "/api/login":
            obj = json.loads(body)
            login = await self.login(obj.get("pin"))
            if not login:
                return result({"error": "login denied or rate limited"}, "403 Forbidden")
            sid, csrf = login
            return result({"csrf": csrf}, extra="Set-Cookie: sid=" + sid +
                          "; Secure; HttpOnly; SameSite=Strict; Path=/; Max-Age=900\r\n")
        csrf = self.session(h)
        if not csrf:
            return result({"error": "login required"}, "401 Unauthorized")
        if method == "GET" and path == "/api/state":
            return result(self.snapshot())
        if method != "POST" or not equal(h.get("x-csrf", "").encode(), csrf.encode()):
            return result({"error": "forbidden"}, "403 Forbidden")
        obj = json.loads(body or b"{}")
        if path == "/api/logout":
            self.sessions = {}
        elif path == "/api/update":
            self.group.update(obj)
        elif path == "/api/mode":
            self.group.mode(obj["targets"], obj["mode"])
        elif path == "/api/invite":
            if len(self.group.g["devices"]) >= 8:
                raise ValueError("group full")
            code = random_hex(16)
            self.invite = (code, time.ticks_add(time.ticks_ms(), 300000))
            return result({"code": code, "expires_seconds": 300})
        elif path == "/api/link":
            if len(self.group.g["devices"]) != 1:
                raise ValueError("only standalone devices can join")
            ip_target = obj["ip"]
            if not allowed(ip_target, self.cfg["lan_cidrs"]):
                raise ValueError("address outside LAN")
            local = self.group.g["devices"][self.group.id]
            days = self.group.g["shared"] if local["mode"] == "shared" else local["schedule"]
            payload = json.dumps({"code": obj["code"], "id": self.group.id,
                                  "name": local["name"], "schedule": days}).encode()
            raw, _ = await asyncio.wait_for(post(ip_target, "/join", payload, self.tls,
                                                self.cfg["lan_cidrs"]), 15)
            self.group.joined(json.loads(raw))
        elif path == "/api/weather" and self.weather:
            self.weather.configure(obj)
        elif path == "/api/clock":
            self.clock.set_utc(obj["fields"], time.ticks_ms())
            if self.clock_changed:
                self.clock_changed()
        elif path == "/api/policy" and self.runtime:
            self.runtime.policy_update(obj["policy"])
        elif path == "/api/pin":
            if not valid_pin(obj.get("pin")):
                raise ValueError("PIN must have 8–32 digits")
            salt = unhex(random_hex(16))
            rounds = self.auth["rounds"]
            digest = await derive(obj["pin"], salt, rounds)
            self.auth = {"salt": hexlify(salt), "hash": hexlify(digest), "rounds": rounds}
            save("auth.json", self.auth)
            self.sessions = {}
        else:
            return result({"error": "not found"}, "404 Not Found")
        return result({"ok": True})

    async def handle(self, reader, writer):
        if self.active >= 3:
            writer.close()
            return
        self.active += 1
        try:
            ip = writer.get_extra_info("peername")[0]
            if not allowed(ip, self.cfg["lan_cidrs"]):
                return
            method, path, headers, body = await asyncio.wait_for(request(reader), 8)
            response = await asyncio.wait_for(self.route(method, path, headers, body, ip), 90)
            await asyncio.wait_for(respond(writer, *response), 8)
        except Exception:
            try:
                await asyncio.wait_for(respond(writer, "400 Bad Request", {"error": "request failed"}), 2)
            except Exception:
                pass
        finally:
            self.active -= 1
            writer.close()
            try:
                await writer.wait_closed()
            except Exception:
                pass
