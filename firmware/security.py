import hashlib
import os
import asyncio
try:
    import binascii
except ImportError:
    import ubinascii as binascii


def hexlify(b):
    return binascii.hexlify(b).decode()


def unhex(s):
    return binascii.unhexlify(s)


def random_hex(n=16):
    return hexlify(os.urandom(n))


def sha(data):
    return hashlib.sha256(data).digest()


def mac(key, data):
    if len(key) > 64:
        key = sha(key)
    key = key + bytes(64 - len(key))
    return sha(bytes(x ^ 0x5c for x in key) +
               sha(bytes(x ^ 0x36 for x in key) + data))


def equal(a, b):
    if len(a) != len(b):
        return False
    n = 0
    for x, y in zip(a, b):
        n |= x ^ y
    return n == 0


async def derive(pin, salt, rounds):
    # PBKDF2-HMAC-SHA256, one 32-byte block. Yield to the control loop.
    key = pin.encode()
    u = mac(key, salt + b"\x00\x00\x00\x01")
    acc = bytearray(u)
    for i in range(1, rounds):
        u = mac(key, u)
        for j in range(32):
            acc[j] ^= u[j]
        if i % 32 == 0:
            await asyncio.sleep_ms(0)
    return bytes(acc)


def valid_pin(pin):
    return isinstance(pin, str) and 8 <= len(pin) <= 32 and all("0" <= c <= "9" for c in pin)

