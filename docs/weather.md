# Outdoor temperature

Each Pico can show an estimated outdoor temperature for a US ZIP code. The indoor SHT31 remains the sole temperature input to HVAC control. Weather is optional, disabled by default and configured separately on each node.

## Setup

1. On a trusted internet-connected computer with CPython 3.13 or newer, generate a public CA bundle from the system's verified TLS chains.

   ~~~powershell
   python tools/weather_roots.py private/weather-ca.pem
   ~~~

2. When provisioning a new node, add `--weather-ca private/weather-ca.pem` to the usual `tools/provision.py node` command. For an existing node, copy `private/weather-ca.pem` to the Pico as `weather-ca.pem` using your normal USB file transfer tool. Keep the node's other configuration and credentials intact.
3. Set the DS3231 to current UTC as described in [commissioning](commissioning.md). TLS certificate validation requires a correct clock.
4. Unlock the dashboard, open **Devices & Settings**, enable **Local weather**, enter a five-digit US ZIP and save. The status tab shows the temperature, location and age. Disable the setting to stop requests.

The Pico resolves the ZIP through [Zippopotam.us](https://docs.zippopotam.us/docs/getting-started/) and requests the current 2 m temperature from [Open-Meteo](https://open-meteo.com/en/docs). No API key is used. Review provider terms for commercial use. ZIP codes and approximate coordinates are sent to those services over verified HTTPS. ZIP locations are approximate and the temperature is a weather-model estimate.

Successful updates are requested every 30 minutes. Failures retry with increasing delays up to 30 minutes. Values older than 90 minutes are marked stale. If certificates change, regenerate and copy the CA bundle. Missing internet, invalid time or an unavailable CA can prevent updates. No insecure TLS fallback is used.

## Commissioning

Weather requires additional TLS memory and network processing. On the actual Pico, test control-loop timing, watchdog behavior and dashboard availability with weather enabled, including failed DNS and internet outages. MicroPython DNS resolution can block its event loop. Keep outputs disabled during these tests and disable weather if timing or stability is unacceptable. Use independent equipment safety controls.
