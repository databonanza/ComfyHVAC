"""US daylight rules since 2007. RTC and TLS always use UTC."""
import time

OFFSETS = {"UTC": 0, "US/Eastern": -5, "US/Central": -6,
           "US/Mountain": -7, "US/Arizona": -7, "US/Pacific": -8}


def epoch(y, m, d, h):
    # Avoid host timezone dependence and accommodate the port's epoch.
    def before_year(year):
        n = year - 1
        return 365 * n + n // 4 - n // 100 + n // 400
    base = time.gmtime(0)[0]
    days = before_year(y) - before_year(base)
    month_days = (31, 28 + int(y % 4 == 0 and (y % 100 != 0 or y % 400 == 0)),
                  31, 30, 31, 30, 31, 31, 30, 31, 30, 31)
    return (days + sum(month_days[:m-1]) + d - 1) * 86400 + h * 3600


def first_sunday(y, m):
    weekday = time.gmtime(epoch(y, m, 1, 0))[6]
    return 1 + (6 - weekday) % 7


def local_time(utc, zone):
    offset = OFFSETS[zone]
    if zone not in ("UTC", "US/Arizona"):
        year = time.gmtime(utc)[0]
        # 02:00 standard in March and 02:00 daylight in November.
        start = epoch(year, 3, first_sunday(year, 3) + 7, 2) - offset * 3600
        end = epoch(year, 11, first_sunday(year, 11), 2) - (offset + 1) * 3600
        if start <= utc < end:
            offset += 1
    return time.gmtime(utc + offset * 3600)
