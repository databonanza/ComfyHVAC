import time


def dec(b):
    return (b >> 4) * 10 + (b & 15)


def bcd(n):
    return (n // 10 << 4) | n % 10


class Clock:
    # DS3231 stores local wall time. Set again after daylight-saving changes.
    def __init__(self, i2c):
        self.bus = i2c
        self.valid = False
        self.base = None
        self.ms = 0

    def sync(self, now_ms):
        try:
            status = self.bus.readfrom_mem(0x68, 0x0f, 1)[0]
            if status & 0x80:
                self.valid = False
                return
            b = self.bus.readfrom_mem(0x68, 0, 7)
            if b[2] & 0x40:
                self.valid = False
                return  # require 24-hour mode
            y, m, d = 2000 + dec(b[6]), dec(b[5] & 0x1f), dec(b[4])
            if not (2025 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 31):
                return
            self.base = (y, m, d, dec(b[2] & 0x3f), dec(b[1]), dec(b[0]), 0, 0)
            self.base_seconds = time.mktime(self.base)
            self.ms = now_ms
            self.valid = True
        except (OSError, ValueError, OverflowError):
            self.valid = False

    def read(self, now_ms):
        if not self.valid:
            return None
        return time.localtime(self.base_seconds + time.ticks_diff(now_ms, self.ms) // 1000)

    def set(self, fields, now_ms):
        if len(fields) != 6 or any(type(x) is not int for x in fields):
            raise ValueError("six integer date fields required")
        y, m, d, h, minute, sec = fields
        if not (2025 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 31
                and 0 <= h < 24 and 0 <= minute < 60 and 0 <= sec < 60):
            raise ValueError("invalid date")
        t = time.mktime((y, m, d, h, minute, sec, 0, 0))
        check = time.localtime(t)
        if tuple(check[:6]) != tuple(fields):
            raise ValueError("invalid calendar date")
        self.bus.writeto_mem(0x68, 0, bytes([bcd(sec), bcd(minute), bcd(h),
            check[6] + 1, bcd(d), bcd(m), bcd(y - 2000)]))
        status = self.bus.readfrom_mem(0x68, 0x0f, 1)[0]
        self.bus.writeto_mem(0x68, 0x0f, bytes([status & 0x7f]))
        self.sync(now_ms)

