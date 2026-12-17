# Commissioning

## Before powering equipment

1. Have an HVAC technician confirm the system is conventional or a compatible single-transformer heat pump. Identify R, C, W, Y, G, O/B and AUX from the equipment documentation. Verify the relay contact suitability, control transformer capacity, enclosure and local requirements.
2. Assemble the Pico W and relay board. Wire the short 3.3 V I²C connections. Keep HVAC contacts disconnected during initial testing.
3. Install current Pico W MicroPython from [Raspberry Pi](https://www.raspberrypi.com/documentation/microcontrollers/micropython.html). Use the Pico W build. Install Python 3 and OpenSSL on the computer.
4. Reserve a private IPv4 address for each node in the router. Use the same local CA for all nodes. Run the commands below from the repository root.

```powershell
python tools/provision.py ca
python tools/provision.py node --name "Living Room" --ip 192.168.1.50 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment conventional
python tools/provision.py node --name "Bedroom" --ip 192.168.1.51 --cidr 192.168.1.0/24 --ssid "YOUR_WIFI" --equipment heat_pump
```

For a B-energized heat pump add `--valve-on-heat`. Add `--electric-aux` only for compatible electric backup. Conventional equipment can use `--second-stage` and `--fan-on-heat` when the equipment requires them. Each node bundle is under `private/nodes/IP/`. Protect this directory and the CA key.

## Install and set time

1. Copy the contents of one node bundle to the Pico filesystem using Thonny. The bundle includes firmware, configuration, certificate and PIN verifier. Do not copy the CA private key.
2. Before running main.py, use the MicroPython REPL to set the clock. Substitute the current local date and time.

```python
import set_rtc
set_rtc.set_local(2026, 12, 17, 12, 0, 0)
```

The DS3231 stores local wall time. Set it again after daylight-saving changes. The dashboard clock button can update it from the browser. TLS peer validation also needs a correct system clock. Reboot after setting the RTC if the system clock was invalid.

3. Install the local CA certificate from `private/ca/ca.crt` into the trust store of each browser you use. Verify the CA fingerprint out of band. Never bypass browser certificate warnings. Browse to `https://NODE_IP/` and enter that node's PIN.
4. With outputs disconnected, verify readings, schedules, login, clock, certificate validation and network recovery. The default is simulation mode. Test relay polarity and channel mapping with a meter on a disconnected bench circuit under controlled conditions.
5. Have the technician review the hardware and test fail-safe behavior. Only after approval set `"armed": true` in the node's local config.json and reboot. This enables physical outputs. Keep a conventional thermostat available for rollback.

## Pair and synchronize

Open the dashboard on an existing group member and generate a five-minute code. Open the standalone node's dashboard, enter the existing member's reserved IP and code, then select Join group. The new node retains its current schedule as an individual schedule. Repeat for additional nodes, up to eight total.

Any linked dashboard can edit shared or individual schedules and assign selected nodes to the shared schedule. Updates normally propagate within about 20 seconds per peer, subject to network availability. The browser displays the latest known peer status. Equipment settings remain local.

## Bench acceptance checklist

- Verify relay polarity at boot, reset, power loss, sensor disconnect and watchdog reset.
- Test both boundaries, compressor restart delay and heat/cool changeover with simulated temperatures.
- Check each output against the equipment manual, including O/B polarity and fan behavior.
- Verify HTTPS and peer certificate rejection for an untrusted CA or wrong address.
- Test incorrect PIN rate limiting, session expiration and CSRF protection.
- Test linking, offline operation, schedule convergence and conflicting edits.
- Confirm flash persistence and measure memory and watchdog behavior under concurrent HTTPS traffic.
- Arrange an independent freeze/overheat protection plan and a manual fallback.

The control loop uses a fixed 68–76 °F window if the clock is invalid. A sensor fault releases outputs. Loss of Wi-Fi leaves local schedule control running. The design has no certified independent safety cutoff.

