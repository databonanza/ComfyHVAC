# Carrier purchasing list

Planning estimates in USD per node, excluding tax, shipping and labor. Verify availability, specifications and prices before ordering. References match [the assembly drawing](../hardware/assembly-top.svg). No prototyping headers are required. The Pico sockets allow removal of the programmed Pico only.

| Ref | Qty | Part and purchase link | Est. each |
|---|---:|---|---:|
| U1 | 1 | [Raspberry Pi Pico WH](https://www.raspberrypi.com/products/raspberry-pi-pico/?variant=raspberry-pi-pico-wh), factory pins | $10 |
| U1 sockets | 2 | [Samtec SSW-120-01-G-S](https://www.digikey.com/en/products/detail/samtec-inc/SSW-120-01-G-S/1112087), 1×20 socket | $5 |
| K1–K7 | 7 | [G5LE-14 DC5](https://www.digikey.com/en/products/detail/aratas-formerly-omron-components/G5LE-14-DC5/280371), 5 V SPDT relay | $3 |
| Q1–Q7 | 7 | [BC33740BU](https://www.digikey.com/en/products/detail/onsemi/BC33740BU/975531), NPN | $0.30 |
| R1–R7 | 7 | [CFR-25JB-52-390R](https://www.digikey.com/en/products?keywords=CFR-25JB-52-390R), 390 Ω ¼ W | $0.10 |
| R8–R14 | 7 | [CFR-25JB-52-47K](https://www.digikey.com/en/products?keywords=CFR-25JB-52-47K), 47 kΩ ¼ W | $0.10 |
| R15 | 1 | [CFR-25JB-52-10K](https://www.digikey.com/en/products?keywords=CFR-25JB-52-10K), 10 kΩ ¼ W | $0.10 |
| D1–D2 | 2 | [1N5819-T](https://www.digikey.com/en/products/detail/diodes-incorporated/1n5819-t/22056), Schottky | $0.40 |
| D3–D9 | 7 | [1N4007-T](https://www.digikey.com/en/products/detail/diodes-incorporated/1n4007-t/607), flyback diode | $0.15 |
| F1 | 1 | [MF-R135](https://www.digikey.com/en/products/detail/bourns-inc/MF-R135/259971), resettable PTC | $1 |
| C1 | 1 | [EEU-FR1E101](https://www.digikey.com/en/products/detail/panasonic-electronic-components/EEU-FR1E101/2433547), 100 µF 25 V, 6.3 mm body / 2.5 mm pitch | $1 |
| C2 | 1 | [C315C104K5R5TA](https://www.digikey.com/en/products/detail/kemet/C315C104K5R5TA/12701330), 100 nF radial | $0.20 |
| J1 | 1 | [Phoenix Contact 1715789](https://www.phoenixcontact.com/en-pc/products/pcb-terminal-block-mkds-15-8-508-1715789), 8 position | $4 |
| J2–J4 | 3 | [Phoenix Contact 1715721](https://www.digikey.com/en/products/detail/phoenix-contact/1715721/260631), 2 position | $1.50 |
| U2 | 1 | [Adafruit 3013 DS3231](https://www.adafruit.com/product/3013) | $18 |
| U3 | 1 | [Adafruit 2857 SHT31](https://www.adafruit.com/product/2857), STEMMA QT revision | $14 |
| U2 battery | 1 | [CR1220](https://www.adafruit.com/product/380), verify holder marking | $1 |
| Carrier | 1 | [PCB fabrication](../hardware/ComfyHVAC-carrier.kicad_pcb), 2-layer FR-4, 195 × 150 mm; obtain quote after design review | $25–60 |
| Module pins | 8 | [0.8 mm solid tinned copper wire](https://www.digikey.com/en/products?keywords=0.8mm%20tinned%20copper%20wire), cut and solder individually | $3/set |
| Mounting | 1 set | [Insulated M2.5 spacers and screws](https://www.digikey.com/en/products?keywords=M2.5%20nylon%20standoff), four module mounts, plus [M3 hardware](https://www.digikey.com/en/products?keywords=M3%20standoff) | $8–15/set |
| Enable switch | 1 | [Two-pole switch selection](https://www.digikey.com/en/products/filter/toggle-switches/201), isolated poles, maintained ON/OFF, verified 24 VAC inductive and low-level logic ratings | $15–40 |
| Supply | 1 | [Mean Well GST18A05-P1J](https://www.digikey.com/en/products?keywords=GST18A05-P1J), isolated regulated 5 V supply; matching insulated barrel pigtail to J4 | $15–25 |
| Enclosure and wiring | 1 set | [Vented enclosure](https://www.digikey.com/en/products?keywords=vented%20enclosure), internal standoffs, strain relief and [thermostat cable](https://www.homedepot.com/b/Electrical-Wire-Thermostat-Wire/N-5yc1vZc57w) | $25–60/set |

Select the switch and supply for the installation and applicable approvals. The switch is panel-mounted and wired to J2/J3. The module wire pins are soldered directly. The carrier is an engineering design pending physical and safety validation. See [population and release checks](../hardware/POPULATION.md).
