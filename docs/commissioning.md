# Commissioning ComfyHVAC

## Prepare

1. Verify the equipment manuals, single 24 VAC transformer, terminal functions, relay suitability, enclosure and applicable requirements. Keep a working conventional thermostat for rollback.
2. Populate and bench-test the dedicated carrier using the [PCB population guide](../hardware/POPULATION.md) and [wiring](wiring.md). Keep HVAC conductors disconnected during bench testing.
3. Install current Pico W MicroPython from [Raspberry Pi](https://www.raspberrypi.com/documentation/microcontrollers/micropython.html). Install Python 3 and OpenSSL on the setup computer.
4. Reserve a private IPv4 address per node. Create one CA and provision each node using that CA.

~~~powershell
python tools/provision.py ca
python tools/provision.py node --name "Living Room" --ip 192.168.1.50 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment conventional --timezone US/Central
python tools/provision.py node --name "Bedroom" --ip 192.168.1.51 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment heat_pump --timezone US/Central
~~~

For B-energized heat pumps add `--valve-on-heat`. Use `--electric-aux` only for compatible electric backup. Conventional equipment can use `--second-stage` and `--fan-on-heat` when required. Protect the generated private directory and keep the CA key offline.

## Install and set time

1. Copy the contents of one node bundle from `private/nodes/IP/` to the Pico using Thonny or mpremote. Never copy the CA private key.
2. With main.py stopped, set the DS3231 to **current UTC** using the REPL. Substitute the actual UTC date and time.

~~~python
import set_rtc
set_rtc.set_utc(2026, 12, 17, 18, 0, 0)
~~~

An RTC from an earlier version may contain local time. Reset it to UTC before starting this version. The configured time zone converts UTC for schedules and applies US daylight-saving rules where applicable. The dashboard clock button sets UTC from the browser. Reboot after setting the RTC if necessary for TLS.

3. Install `private/ca/ca.crt` into the browser trust store after verifying its fingerprint out of band. Visit `https://NODE_IP/` and enter the node PIN. Never bypass certificate warnings.
4. With outputs disconnected, verify sensor readings, schedules, UTC and local time, login and network recovery. Test relay polarity and mapping with a meter.
5. In Device settings, adjust local installer protections while the physical enable switch is OFF. Review minimum run times, compressor lockout, staging, calibration, filtering and freeze threshold against the equipment manuals.
6. After hardware review, set `"armed": true` in the node's local config.json and reboot with the physical switch OFF. Enable only after bench acceptance. The switch must interrupt the 24 VAC R feed independently of software.

## Pair and synchronize

On an existing member generate a five-minute invite code. On a standalone node enter the member's reserved IP and code, then select Join group. Repeat for up to eight nodes. Any linked dashboard can edit shared or individual schedules. Equipment protection settings remain local. Sync normally runs every 20 seconds per peer; stale status is displayed when updates stop.

## Acceptance checklist

- Verify relay polarity at boot, reset, power loss, sensor disconnect and watchdog reset.
- Verify the physical OFF position interrupts R even with firmware stopped or a relay commanded on.
- Test both window boundaries, compressor restart and changeover delays, configured minimum runs, and sensor recovery.
- Check every output against equipment documentation, including O/B settling and delayed electric AUX. Verify no unsupported terminals are connected.
- Test freeze entry and release with simulated readings. Arrange independent freeze and overheat protection.
- Verify HTTPS rejects an untrusted CA and wrong IP; test PIN rate limiting, session expiry and CSRF protection.
- Test linking, offline operation, schedule convergence and conflicting edits.
- Measure RAM, watchdog and control-loop behavior during concurrent HTTPS traffic on the actual Pico.

A sensor fault releases outputs. With an invalid clock the controller uses a fixed 68–76 °F window. Wi-Fi loss leaves local control running. The prototype has no certified independent safety cutoff.
