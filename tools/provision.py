"""Offline provisioning. Run from repository root. Never commit private/."""
import argparse
import getpass
import hashlib
import ipaddress
import json
import secrets
import shutil
import subprocess
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
PRIVATE = ROOT / "private"
sys.path.insert(0, str(ROOT / "firmware"))
from policy import DEFAULTS, ZONES


def openssl(*args):
    subprocess.run(["openssl", *map(str, args)], check=True)


def private_ip(s):
    ip = ipaddress.IPv4Address(s)
    if not any(ip in ipaddress.IPv4Network(n) for n in ("10.0.0.0/8", "172.16.0.0/12", "192.168.0.0/16")):
        raise ValueError("Use a private RFC1918 IPv4 address")
    return ip


def main():
    parser = argparse.ArgumentParser()
    sub = parser.add_subparsers(dest="command", required=True)
    sub.add_parser("ca", help="Create a local CA once")
    node = sub.add_parser("node", help="Create a private firmware bundle")
    node.add_argument("--name", required=True)
    node.add_argument("--ip", required=True, help="Reserved LAN IPv4 used in certificate")
    node.add_argument("--cidr", action="append", required=True, help="Allowed LAN CIDR; repeat as needed")
    node.add_argument("--ssid", required=True)
    node.add_argument("--equipment", choices=["conventional", "heat_pump"], required=True)
    node.add_argument("--valve-on-heat", action="store_true")
    node.add_argument("--electric-aux", action="store_true")
    node.add_argument("--second-stage", action="store_true")
    node.add_argument("--fan-on-heat", action="store_true")
    node.add_argument("--timezone", choices=ZONES, default="UTC")
    node.add_argument("--weather-ca", type=Path, help="Optional public weather CA bundle")
    args = parser.parse_args()
    PRIVATE.mkdir(exist_ok=True)
    ca = PRIVATE / "ca"
    if args.command == "ca":
        ca.mkdir(exist_ok=False)
        openssl("req", "-x509", "-newkey", "rsa:2048", "-nodes", "-sha256", "-days", "3650",
                "-keyout", ca / "ca.key", "-out", ca / "ca.crt", "-subj", "/CN=ComfyHVAC Local CA",
                "-addext", "basicConstraints=critical,CA:TRUE",
                "-addext", "keyUsage=critical,keyCertSign,cRLSign")
        print("CA created in private/ca. Protect ca.key offline.")
        return
    ip = str(private_ip(args.ip))
    for cidr in args.cidr:
        net = ipaddress.IPv4Network(cidr, strict=False)
        private_ip(str(net.network_address))
        private_ip(str(net.broadcast_address))
        if net.prefixlen < 8:
            raise ValueError("CIDR prefix must be at least /8")
    if not any(ipaddress.IPv4Address(ip) in ipaddress.IPv4Network(c, strict=False) for c in args.cidr):
        raise ValueError("Node IP must be inside an allowed CIDR")
    if not 1 <= len(args.name) <= 32:
        raise ValueError("Name must be 1–32 characters")
    if args.equipment != "heat_pump" and (args.valve_on_heat or args.electric_aux):
        raise ValueError("Valve and auxiliary heat apply to heat pumps only")
    if args.equipment == "heat_pump" and args.second_stage:
        raise ValueError("Second stage is implemented for conventional equipment only")
    if not (ca / "ca.key").exists():
        raise ValueError("Run ca first")
    pin = getpass.getpass("New dashboard PIN (8–32 digits): ")
    if not pin.isascii() or not pin.isdigit() or not 8 <= len(pin) <= 32:
        raise ValueError("Invalid PIN")
    if pin != getpass.getpass("Confirm PIN: "):
        raise ValueError("PIN mismatch")
    password = getpass.getpass("Wi-Fi password: ")
    dest = PRIVATE / "nodes" / ip
    dest.parent.mkdir(exist_ok=True)
    shutil.copytree(ROOT / "firmware", dest, ignore=shutil.ignore_patterns("__pycache__", "*.pyc"))
    cfg = {"name": args.name, "ssid": args.ssid, "wifi_password": password,
           "lan_cidrs": args.cidr, "equipment": args.equipment, "armed": False,
           "valve_on_heat": args.valve_on_heat, "electric_aux": args.electric_aux,
           "second_stage": args.second_stage, "fan_on_heat": args.fan_on_heat}
    (dest / "config.json").write_text(json.dumps(cfg), encoding="utf-8")
    policy = dict(DEFAULTS)
    policy["timezone"] = args.timezone
    (dest / "policy.json").write_text(json.dumps(policy), encoding="utf-8")
    salt = secrets.token_bytes(16)
    rounds = 20000
    digest = hashlib.pbkdf2_hmac("sha256", pin.encode(), salt, rounds)
    (dest / "auth.json").write_text(json.dumps({"salt": salt.hex(), "hash": digest.hex(),
                                              "rounds": rounds}), encoding="utf-8")
    shutil.copyfile(ca / "ca.crt", dest / "ca.crt")
    if args.weather_ca:
        shutil.copyfile(args.weather_ca, dest / "weather-ca.pem")
    ext = dest / "extensions.cnf"
    ext.write_text("subjectAltName=IP:" + ip + "\nbasicConstraints=critical,CA:FALSE\n"
                   "keyUsage=critical,digitalSignature,keyEncipherment\n"
                   "extendedKeyUsage=serverAuth\n", encoding="ascii")
    openssl("req", "-new", "-newkey", "rsa:2048", "-nodes", "-keyout", dest / "device.key",
            "-out", dest / "device.csr", "-subj", "/CN=" + ip)
    openssl("x509", "-req", "-in", dest / "device.csr", "-CA", ca / "ca.crt",
            "-CAkey", ca / "ca.key", "-set_serial", "0x" + secrets.token_hex(16),
            "-days", "365", "-sha256", "-extfile", ext, "-out", dest / "device.crt")
    ext.unlink()
    (dest / "device.csr").unlink()
    print("Bundle created:", dest)
    print("Outputs remain disabled. Copy only this node bundle to its Pico.")


if __name__ == "__main__":
    main()
