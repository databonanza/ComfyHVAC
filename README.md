# Pico LAN Thermostat

An experimental MicroPython thermostat for a **Pico W** and **Waveshare Pico-Relay-B**. Each unit hosts its own HTTPS dashboard and controls its own HVAC equipment. Pair up to eight units to share schedules or retain individual schedules.

**Prototype only.** Outputs default to disabled. This is not a listed thermostat or a safety controller. Have a qualified HVAC technician review the equipment interface, isolation, protection, and commissioning before connecting equipment. Hardware, TLS interoperability and real HVAC operation have not been tested.

![Reference wiring](docs/wiring.svg)

## Contents

- [Firmware](firmware/) — control logic, sensor, RTC, HTTPS UI, pairing and synchronization
- [Purchasing list](docs/bom.md) — linked parts and estimated costs
- [Wiring](docs/wiring.md) — single-transformer reference connections
- [Commissioning](docs/commissioning.md) — provisioning, testing and pairing
- [Security](docs/security.md) — trust model and limitations
- [Tests](tests/) — host-side control and validation tests
- [Provisioning tool](tools/provision.py) — private node bundles and local CA

## Behavior

Below the lower limit, request heat. Above the upper limit, request cooling. Inside the window, stop the call. No separate heat or cool setpoints exist. Each schedule has seven days with up to eight periods per day. Select a shared schedule for any subset of devices or maintain individual schedules. The dashboard on any linked node can edit the group.

Conventional equipment supports W1/W2, Y1/Y2 and G, with optional second stage and fan-on-heat. Heat pumps support Y1, G, O/B and optional electric AUX. This implementation excludes dual-fuel coordination, emergency heat selection, heat-pump second compressor stages, communicating systems and separate R/Rc transformers. See the commissioning guide for equipment limitations.

## Quick start

Install Python 3, OpenSSL and current Pico W MicroPython. From the repository root:

```powershell
python tools/provision.py ca
python tools/provision.py node --name "Living Room" --ip 192.168.1.50 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment conventional
python -m unittest discover -s tests -v
```

Use a reserved IP and substitute your LAN settings. Provision each node under the same local CA. The tool prompts for the PIN and Wi-Fi password. Copy the generated node bundle to the Pico using Thonny or mpremote. Read [commissioning](docs/commissioning.md) before enabling outputs.

## Status

The host tests cover pure logic. Physical relay polarity, Pico memory use, HTTPS and peer communication require bench validation. LAN discovery uses unauthenticated UDP announcements; pairing still requires a code and verified HTTPS. The interface is browser-based; there is no local display or touchscreen driver.

