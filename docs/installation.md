# Installation and setup

Follow these steps for each Pico W. Keep HVAC wiring disconnected and the physical enable switch OFF during setup.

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

## Optional weather

Follow [weather setup](weather.md) to enable ZIP-based outdoor temperature.

## Pairing and acceptance

Continue with [commissioning](commissioning.md) to link devices and complete acceptance checks.

## Host tests

From the repository root run

~~~powershell
python -m unittest discover -s tests -v
~~~
