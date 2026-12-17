"""Pico W / MicroPython. See docs/commissioning.md before enabling outputs."""
import asyncio
import gc
import time
import network
import machine
import ubinascii
import ssl
from core import Controller
from sensor import SHT31
from clock import Clock
from group import Group
from store import load
from web import Web
from discovery import Discovery

# Waveshare Pico-Relay-B CH1..CH7. Verify polarity on the actual board.
PINS = {"W1": 21, "W2": 20, "Y1": 19, "Y2": 18,
        "G": 17, "OB": 16, "AUX": 15}

cfg = load("config.json")
armed = cfg.get("armed", False) is True
# Initialize the reference board inactive even in simulation.
pins = {k: machine.Pin(v, machine.Pin.OUT, value=0) for k, v in PINS.items()}
watchdog = machine.WDT(timeout=8000)
ident = ubinascii.hexlify(machine.unique_id()).decode()
group = Group(ident, cfg["name"])
controller = Controller(cfg["equipment"])
bus = machine.I2C(0, sda=machine.Pin(0), scl=machine.Pin(1), freq=100000)
sensor = SHT31(bus)
clock = Clock(bus)
clock.sync(time.ticks_ms())


def set_system_clock():
    t = clock.read(time.ticks_ms())
    if t:
        machine.RTC().datetime((t[0], t[1], t[2], t[6], t[3], t[4], t[5], 0))


set_system_clock()
state = {"temperature": None, "humidity": None, "action": "IDLE",
         "reason": "starting", "armed": armed, "clock_valid": clock.valid}


def apply(outputs):
    # Drop compressor and heat calls before changing direction or other outputs.
    for k in ("Y1", "Y2", "W1", "W2", "AUX"):
        if not outputs[k] or not armed:
            pins[k].value(0)
    for k in ("OB", "G", "W1", "W2", "AUX", "Y1", "Y2"):
        pins[k].value(int(bool(outputs[k]) and armed))


def off():
    for pin in pins.values():
        pin.value(0)


async def control():
    prev = time.ticks_ms()
    elapsed = 0
    count = 0
    while True:
        now = time.ticks_ms()
        elapsed += max(0, time.ticks_diff(now, prev))
        prev = now
        try:
            temp, humidity = sensor.read()
            if not (35 <= temp <= 110 and 0 <= humidity <= 100):
                raise ValueError("sensor range")
        except Exception:
            temp, humidity = None, None
        if count % 60 == 0:
            clock.sync(now)
            set_system_clock()
        t = clock.read(now)
        limits = group.limits(t[6], t[3] * 60 + t[4]) if t else [68, 76]
        try:
            outputs = controller.step(elapsed // 1000, temp, limits,
                        cfg.get("valve_on_heat", False),
                        cfg.get("electric_aux", False), cfg.get("second_stage", False))
            if cfg.get("fan_on_heat", False) and cfg["equipment"] == "conventional" and outputs["W1"]:
                outputs["G"] = 1
            if temp is None:
                off()
                controller.valve = None
            else:
                apply(outputs)
            state.update({"temperature": round(temp, 1) if temp is not None else None,
                          "humidity": round(humidity, 1) if humidity is not None else None,
                          "action": controller.mode, "reason": controller.reason,
                          "clock_valid": bool(t), "window": limits})
            watchdog.feed()
        except Exception:
            off()
            raise
        count += 1
        await asyncio.sleep(1)


async def network_task(tls_server, tls_client):
    wlan = network.WLAN(network.STA_IF)
    wlan.active(True)
    web = Web(group, cfg, tls_client, clock, lambda: state.copy())
    discovery = Discovery(group, cfg["lan_cidrs"])
    web.discovery = discovery
    asyncio.create_task(discovery.run())
    server = None
    syncing = False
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

