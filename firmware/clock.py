"""DS3231 stores UTC for TLS validation and local schedule conversion."""
import time
from timezone import local_time, epoch


def dec(b):
    return (b >> 4) * 10 + (b & 15)


def bcd(n):
    return (n // 10 << 4) | n % 10


class Clock:
    def __init__(self, i2c):
        self.bus = i2c
        self.valid = False
        self.ms = 0
        self.base_seconds = 0

    def sync(self, now_ms):
        self.valid = False
        try:
            status = self.bus.readfrom_mem(0x68, 0x0f, 1)[0]
            b = self.bus.readfrom_mem(0x68, 0, 7)
            if status & 0x80 or b[2] & 0x40:
                return
            fields = [2000 + dec(b[6]), dec(b[5] & 0x1f), dec(b[4]),
                      dec(b[2] & 0x3f), dec(b[1]), dec(b[0])]
            seconds = self._seconds(fields)
            self.base_seconds = seconds
            self.ms = now_ms
            self.valid = True
        except (OSError, ValueError, OverflowError):
            pass

    def _seconds(self, fields):
        if not isinstance(fields, (list, tuple)) or len(fields) != 6 or any(type(x) is not int for x in fields):
            raise ValueError("six integer UTC fields required")
        y, m, d, h, minute, sec = fields
        if not (2025 <= y <= 2099 and 1 <= m <= 12 and 1 <= d <= 31
                and 0 <= h < 24 and 0 <= minute < 60 and 0 <= sec < 60):
            raise ValueError("invalid UTC date")
        seconds = epoch(y, m, d, h) + minute * 60 + sec
        if tuple(time.gmtime(seconds)[:6]) != tuple(fields):
            raise ValueError("invalid calendar date")
        return seconds

    def seconds(self, now_ms):
        if not self.valid:
            return None
        return self.base_seconds + time.ticks_diff(now_ms, self.ms) // 1000

    def read(self, now_ms, zone="UTC"):
        seconds = self.seconds(now_ms)
        return local_time(seconds, zone) if seconds is not None else None

    def set_utc(self, fields, now_ms):
        seconds = self._seconds(fields)
        t = time.gmtime(seconds)
        y, m, d, h, minute, sec = fields
        self.bus.writeto_mem(0x68, 0, bytes([bcd(sec), bcd(minute), bcd(h),
            t[6] + 1, bcd(d), bcd(m), bcd(y - 2000)]))
        status = self.bus.readfrom_mem(0x68, 0x0f, 1)[0]
        self.bus.writeto_mem(0x68, 0x0f, bytes([status & 0x7f]))
        self.sync(now_ms)
