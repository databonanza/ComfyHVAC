"""ComfyHVAC for Pico W. Read docs/commissioning.md before enabling outputs."""
import asyncio
import time
import network
import machine
import ubinascii
import ssl
from sensor import SHT31
from clock import Clock
from group import Group
from store import load
from runtime import Runtime
from web import Web
from discovery import Discovery
from weather import Weather

# Dedicated ComfyHVAC carrier K1..K7. Verify polarity on the actual board.
PINS = {"W1": 21, "W2": 20, "Y1": 19, "Y2": 18,
        "G": 17, "OB": 16, "AUX": 15}
pins = {k: machine.Pin(v, machine.Pin.OUT, value=0) for k, v in PINS.items()}
cfg = load("config.json")
enable_pin = machine.Pin(2, machine.Pin.IN, machine.Pin.PULL_DOWN)
watchdog = machine.WDT(timeout=8000)
ident = ubinascii.hexlify(machine.unique_id()).decode()
group = Group(ident, cfg["name"])
bus = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=100000)
sensor = SHT31(bus)
clock = Clock(bus)
clock.sync(time.ticks_ms())
runtime = Runtime(cfg, enable_pin, clock)
weather = Weather()


def set_system_clock():
    seconds = clock.seconds(time.ticks_ms())
    if seconds is not None:
        t = time.gmtime(seconds)
        machine.RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))


def off():
    for pin in pins.values():
        pin.value(0)


def apply(outputs):
    for k in ("Y1", "Y2", "W1", "W2", "AUX"):
        if not outputs[k]:
            pins[k].value(0)
    for k in ("OB", "G", "W1", "W2", "AUX", "Y1", "Y2"):
        pins[k].value(int(bool(outputs[k])))


async def control():
    count = 0
    while True:
        try:
            raw, humidity = sensor.read()
            if not 0 <= humidity <= 100:
                raise ValueError("humidity")
        except Exception:
            raw, humidity = None, None
        if count % 60 == 0:
            clock.sync(time.ticks_ms())
            set_system_clock()
        t = clock.read(time.ticks_ms(), runtime.policy["timezone"])
        limits = group.limits(t[6], t[3] * 60 + t[4]) if t else [68, 76]
        try:
            outputs = runtime.step(raw, humidity, limits)
            runtime.status["clock_valid"] = bool(t)
            apply(outputs)
            watchdog.feed()
        except Exception:
            off()
            raise
        count += 1
        await asyncio.sleep(1)


async def network_task(tls_server, tls_client):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    web = Web(group, cfg, tls_client, clock, lambda: runtime.status.copy(), runtime, set_system_clock, weather)
    asyncio.create_task(weather.run())
    discovery = Discovery(group, cfg["lan_cidrs"])
    web.discovery = discovery
    asyncio.create_task(discovery.run())
    server, syncing = None, False
    while True:
        try:
            if not wlan.isconnected():
                if server:
                    server.close()
                    server = None
                wlan.connect(cfg["ssid"], cfg["wifi_password"])
                await asyncio.sleep(10)
                continue
            group.address(wlan.ifconfig()[0])
            if not server:
                server = await asyncio.start_server(web.handle, "0.0.0.0", 443,
                                                    backlog=2, ssl=tls_server)
            if not syncing:
                asyncio.create_task(web.sync())
                syncing = True
        except Exception as exc:
            print("Network service error:", type(exc).__name__)
        await asyncio.sleep(10)


async def network_service():
    while True:
        try:
            server_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_SERVER)
            server_tls.load_cert_chain("device.crt", "device.key")
            client_tls = ssl.SSLContext(ssl.PROTOCOL_TLS_CLIENT)
            client_tls.verify_mode = ssl.CERT_REQUIRED
            client_tls.load_verify_locations(cafile="ca.crt")
            await network_task(server_tls, client_tls)
        except Exception as exc:
            print("HTTPS initialization failed:", type(exc).__name__)
            await asyncio.sleep(30)


async def main():
    await asyncio.gather(control(), network_service())


try:
    asyncio.run(main())
finally:
    off()
