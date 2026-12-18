# ComfyHVAC

Experimental, LAN-controlled Pico W thermostat firmware. Each node hosts an HTTPS dashboard, controls one compatible HVAC system and can share schedules with up to seven other nodes.

**Prototype only.** This is not a listed thermostat or safety controller. Have a qualified technician review isolation, fail-safe hardware, equipment compatibility and local requirements. The dedicated through-hole carrier is an engineering revision. Physical hardware, Pico TLS and live HVAC operation remain unvalidated.

![Reference wiring](docs/wiring.svg)

## Features

- A single lower and upper temperature window per schedule period. Heat below the lower limit, cool above the upper limit, idle within the window.
- Optional outdoor temperature by US ZIP code, displayed on the status dashboard. See [weather setup](docs/weather.md).
- Seven-day schedules, shared or individual, editable from any linked dashboard.
- Conventional W1/W2, Y1/Y2 and G, or heat-pump Y1, G, O/B and optional electric AUX.
- Local installer settings for compressor lockout, changeover, optional minimum run times, staging delays, sensor calibration and filtering, freeze protection and time zone.
- Physical enable interlock, disabled-by-default firmware, sensor fault handling and bounded event history.
- HTTPS, configurable PIN, LAN address restrictions and authenticated peer synchronization.

Minimum run times default to zero to preserve the temperature window. If configured, they can briefly continue a call after entering the window. Freeze protection can request heat below its threshold independently of the scheduled window. Neither replaces independent equipment safety controls.

## Documentation

- [PCB population and acceptance](hardware/POPULATION.md)
- [Assembly drawing](hardware/assembly-top.svg)
- [Engineering Gerbers and drills](hardware/ComfyHVAC-RevA-engineering-gerbers.zip)
- [KiCad carrier](hardware/ComfyHVAC-carrier.kicad_pcb) and [schematic](hardware/ComfyHVAC-schematic.pdf)
- [Purchasing list](docs/bom.md)
- [Wiring](docs/wiring.md)
- [Commissioning](docs/commissioning.md)
- [Security](docs/security.md)
- [Firmware](firmware/)
- [Host tests](tests/)
- [Provisioner](tools/provision.py)

## Quick start

Install Python 3, OpenSSL and current Pico W MicroPython. From the repository root:

~~~powershell
python tools/provision.py ca
python tools/provision.py node --name "Living Room" --ip 192.168.1.50 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment conventional --timezone US/Central
python -m unittest discover -s tests -v
~~~

Reserve each node's IP. The provisioner prompts for the PIN and Wi-Fi password. Copy the generated private node bundle to the Pico. Read the commissioning guide before enabling outputs.

Communicating systems, dual-fuel coordination, emergency heat selection, heat-pump second compressor stages and separate R/Rc transformers are outside the supported scope. The design has no local display. Use the dashboard on a trusted LAN.
