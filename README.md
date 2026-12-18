# ComfyHVAC

ComfyHVAC is a programmable, LAN-controlled thermostat built around the Raspberry Pi Pico W. Each thermostat hosts its own HTTPS dashboard and can share schedules with up to seven other devices.

## Features

- **Automatic temperature window** — Set a lower and upper limit for each schedule period. Heating starts below the lower limit, cooling above the upper limit, and the system normally idles within the window.
- **Weekly scheduling** — Configure each day independently. Linked thermostats can use a shared schedule or maintain their own.
- **Multi-device dashboard** — View thermostat status, discover and link devices, and manage schedules from any linked dashboard.
- **HVAC support** — Conventional W1/W2, Y1/Y2 and G, or heat-pump Y1, G, O/B and optional electric AUX.
- **Local weather** — Display estimated outdoor temperature by US ZIP code, updated every 30 minutes when enabled.
- **Equipment protections** — Configurable compressor lockout, changeover and staging delays, minimum run times, sensor calibration, filtering and freeze protection.
- **Hardware interlock** — A physical enable switch interrupts the HVAC control feed. Firmware starts with outputs disarmed and handles sensor faults.
- **LAN security** — HTTPS, configurable PIN, private-network restrictions and authenticated device synchronization.
- **Dedicated carrier** — Through-hole KiCad PCB, schematic, assembly drawing, engineering fabrication files and a linked purchasing list.

Minimum run times can extend a call briefly into the temperature window when configured. Freeze protection can request heat below its threshold independently of the schedule. Independent equipment safety controls remain necessary.

## Responsibility and safety

You are responsible for your own use, assembly, installation and operation of this project. Verify component ratings, wiring, isolation, equipment compatibility and applicable electrical codes before connecting HVAC equipment. Have the assembled hardware and control behavior validated by a qualified professional. This project has not been certified as a listed thermostat or safety controller.

## Documentation

- [Installation and setup](docs/installation.md)
- [Commissioning and acceptance](docs/commissioning.md)
- [PCB population and acceptance](hardware/POPULATION.md)
- [Wiring](docs/wiring.md) and [purchasing list](docs/bom.md)
- [Assembly drawing](hardware/assembly-top.svg), [KiCad carrier](hardware/ComfyHVAC-carrier.kicad_pcb), [schematic](hardware/ComfyHVAC-schematic.pdf) and [engineering Gerbers](hardware/ComfyHVAC-RevA-engineering-gerbers.zip)
- [Weather setup](docs/weather.md)
- [Security](docs/security.md)

## Project files

- [Firmware](firmware/)
- [Provisioner](tools/provision.py)
- [Host tests](tests/)

Communicating systems, dual-fuel coordination, emergency heat selection, heat-pump second compressor stages and separate R/Rc transformers are outside the supported scope. The dashboard runs on the Pico; there is no local display.
