import json
import os
from core import default_schedule, schedule
from security import random_hex


def load(path):
    with open(path) as f:
        return json.load(f)


def save(path, obj):
    # LittleFS rename is atomic on the Pico filesystem. Keep secrets off logs.
    with open(path + ".tmp", "w") as f:
        json.dump(obj, f)
    os.rename(path + ".tmp", path)


def fresh(device_id, name):
    return {"key": random_hex(32), "rev": [0, device_id],
            "shared": default_schedule(),
            "devices": {device_id: {"name": name, "host": "",
                         "mode": "individual", "schedule": default_schedule()}}}


def validate_group(g):
    if not isinstance(g, dict) or len(g["key"]) != 64:
        raise ValueError("bad group")
    bytes.fromhex(g["key"]) if hasattr(bytes, "fromhex") else None
    rev = g["rev"]
    if len(rev) != 2 or type(rev[0]) is not int or not 0 <= rev[0] < 2**30 or not isinstance(rev[1], str):
        raise ValueError("bad revision")
    schedule(g["shared"])
    if not 1 <= len(g["devices"]) <= 8:
        raise ValueError("maximum eight devices")
    for ident, d in g["devices"].items():
        if not isinstance(ident, str) or len(ident) != 16 or not all(c in "0123456789abcdef" for c in ident):
            raise ValueError("bad device id")
        if not isinstance(d["name"], str) or not 1 <= len(d["name"]) <= 32:
            raise ValueError("bad name")
        if d["mode"] not in ("shared", "individual"):
            raise ValueError("bad schedule mode")
        schedule(d["schedule"])
        if d["host"]:
            private_ip(d["host"])
    return g


def private_ip(s):
    if not isinstance(s, str):
        raise ValueError("IPv4 required")
    parts = s.split(".")
    if len(parts) != 4 or any(not p.isdigit() or str(int(p)) != p or int(p) > 255 for p in parts):
        raise ValueError("invalid IPv4")
    a, b = int(parts[0]), int(parts[1])
    if not (a == 10 or a == 172 and 16 <= b <= 31 or a == 192 and b == 168):
        raise ValueError("private IPv4 required")
    return [int(p) for p in parts]


def allowed(ip, cidrs):
    try:
        addr = private_ip(ip)
        number = ((addr[0] << 24) | (addr[1] << 16) | (addr[2] << 8) | addr[3])
        for cidr in cidrs:
            base, bits = cidr.split("/")
            bits = int(bits)
            if not 8 <= bits <= 32:
                continue
            p = private_ip(base)
            n = (p[0] << 24) | (p[1] << 16) | (p[2] << 8) | p[3]
            if number >> (32-bits) == n >> (32-bits):
                return True
    except (ValueError, TypeError):
        pass
    return False

