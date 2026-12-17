import json
from security import mac, unhex, hexlify, equal, random_hex
from store import load, save, fresh, validate_group, private_ip
from core import default_schedule, schedule, scheduled, window


class Group:
    def __init__(self, ident, name):
        self.id = ident
        self.path = "group.json"
        try:
            self.g = validate_group(load(self.path))
            if ident not in self.g["devices"]:
                raise ValueError("local device missing")
        except OSError:
            self.g = fresh(ident, name)
            save(self.path, self.g)

    def commit(self):
        self.g["rev"] = [self.g["rev"][0] + 1, self.id]
        save(self.path, self.g)

    def address(self, ip):
        private_ip(ip)
        d = self.g["devices"][self.id]
        if d["host"] != ip:
            d["host"] = ip
            self.commit()

    def limits(self, weekday, minute):
        d = self.g["devices"][self.id]
        days = self.g["shared"] if d["mode"] == "shared" else d["schedule"]
        return scheduled(days, weekday, minute)

    def update(self, obj):
        target = obj["target"]
        if target == "shared":
            self.g["shared"] = schedule(obj["schedule"])
        else:
            d = self.g["devices"][target]
            if d["mode"] == "shared":
                raise ValueError("switch to individual first")
            d["schedule"] = schedule(obj["schedule"])
        self.commit()

    def mode(self, targets, mode):
        if mode not in ("shared", "individual") or not isinstance(targets, list) or not targets:
            raise ValueError("invalid mode")
        if any(t not in self.g["devices"] for t in targets):
            raise ValueError("unknown device")
        for t in targets:
            self.g["devices"][t]["mode"] = mode
        self.commit()

    def sign(self, data):
        return hexlify(mac(unhex(self.g["key"]), data))

    def verify(self, data, sig):
        try:
            return equal(self.sign(data).encode(), sig.encode())
        except (ValueError, AttributeError):
            return False

    def merge(self, incoming):
        validate_group(incoming)
        if incoming["key"] != self.g["key"] or self.id not in incoming["devices"]:
            raise ValueError("wrong group")
        if tuple(incoming["rev"]) > tuple(self.g["rev"]):
            save(self.path, incoming)
            self.g = incoming

    def admit(self, ident, ip, name, days):
        private_ip(ip)
        if len(ident) != 16 or not all(c in "0123456789abcdef" for c in ident):
            raise ValueError("invalid id")
        if ident in self.g["devices"] or len(self.g["devices"]) >= 8:
            raise ValueError("already linked or group full")
        if not isinstance(name, str) or not 1 <= len(name) <= 32:
            raise ValueError("invalid name")
        self.g["devices"][ident] = {"host": ip, "name": name, "mode": "individual",
                                    "schedule": schedule(days)}
        self.commit()

    def joined(self, incoming):
        validate_group(incoming)
        if self.id not in incoming["devices"]:
            raise ValueError("missing local device")
        save(self.path, incoming)
        self.g = incoming

