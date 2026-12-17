"""Set UTC from the REPL before starting ComfyHVAC."""
import machine
import time
from clock import Clock


def set_utc(year, month, day, hour, minute, second=0):
    bus = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=100000)
    c = Clock(bus)
    c.set_utc([year, month, day, hour, minute, second], time.ticks_ms())
    t = time.gmtime(c.seconds(time.ticks_ms()))
    machine.RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))
    print("UTC clock set:", t)
