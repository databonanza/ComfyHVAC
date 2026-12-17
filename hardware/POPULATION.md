# PCB population and acceptance

Revision A is an engineering design. The carrier is through-hole. The Pico and two purchased breakout modules contain factory-assembled surface-mount parts. Do not install in a live HVAC system until the design and the specific equipment interface have been reviewed and validated.

## Before soldering

1. Review the [assembly drawing](assembly-top.svg), [schematic](ComfyHVAC-schematic.pdf), [BOM](../docs/bom.md) and [wiring](../docs/wiring.md). View the drawing from the component side. The PCB is 195 × 150 mm. Check the actual module revisions, pin pitches, mounting holes and relay pinout against the footprints before ordering or soldering.
2. Leave HVAC wiring, 5 V supply and USB disconnected. Inspect the bare PCB for shorts, damaged pads and correct plated holes. Use ESD precautions, eye protection and ventilation.
3. Use a Pico WH with factory-installed pins. The two Samtec sockets are the only removable module connectors. The RTC and sensor are soldered to the carrier with short individual solid tinned copper pins. Fit the modules using their own mounting holes and insulated M2.5 spacers. Confirm spacer height and underside clearance on the actual modules.

## Solder in this order

1. Fit R1–R7 (390 Ω), R8–R14 (47 kΩ), and R15 (10 kΩ). Resistors are nonpolar. Check values with a meter before fitting.
2. Fit D1–D2 (1N5819) and D3–D9 (1N4007). The band is the cathode and must align with the marked cathode end on the board. Check the schematic if the marking is unclear.
3. Fit Q1–Q7 (BC337-40). Match the flat face to the footprint and verify the purchased part’s E-B-C pinout against its datasheet. Do not force leads.
4. Fit C2 (100 nF, nonpolar), F1 (MF-R135), then C1 (100 µF). C1’s positive lead goes to pad 1, the square pad. The stripe on the capacitor marks negative.
5. Fit K1–K7 (G5LE-14 DC5) flush in their keyed footprints. Fit J1 and J2–J4 with wire entries facing the board edge as shown in the drawing. Check the terminal body orientation against the actual footprint before soldering.
6. Place the two 1×20 sockets in U1. Temporarily align them with an unpowered Pico or a suitable jig. Tack one end of each socket, check alignment and clearance, then solder all pins. Remove the Pico before further soldering. The USB end faces the USB END marking; the antenna faces ANTENNA.
7. Fit U2 (Adafruit 3013) and U3 (Adafruit 2857 STEMMA QT revision). Match module pad 1 and VIN to the carrier’s square pad 1. Viewed from the carrier top, pads 1–4 are VIN, GND, SCL, SDA. Confirm the actual breakout’s silkscreen. Install four short tinned wire pins per module through the matching holes, solder both boards, and secure using insulated spacers and screws. Do not use prototyping headers. Leave all other module pads unconnected. Keep the SHT31 exposed to room air and away from relay heat.
8. Inspect every joint under magnification. Remove debris and check for bridges, polarity errors, loose hardware and adequate clearance between HVAC and logic. Clean flux as appropriate for the solder used.

## Test before connecting equipment

1. With the Pico removed and all power disconnected, check for shorts between 5 V and GND, 3V3 and GND, and between HVAC terminals and logic ground/3V3. Check J1 R to J2 R continuity. With no switch attached, J2’s switched terminal must be isolated from J1 R. Verify each relay’s normally open contact is open with the coil off.
2. Wire the two electrically isolated poles of the external enable switch to J2 and J3 as described in [wiring](../docs/wiring.md). Check that OFF opens both poles, ON closes both, and neither pole has continuity to the other. Verify the switch is rated for both the HVAC load and low-level logic service.
3. Program the Pico separately. Insert it with power removed. Apply current-limited, isolated regulated 5 V to J4, observing polarity. Check 3V3 and the coil rail, current draw and heating. The coil rail is below 5 V because of D1. Confirm adequate relay pickup voltage over the intended operating range.
4. Keep HVAC conductors disconnected. Verify boot and reset leave relays off, sensor and RTC communicate, the physical switch disables R independently, and each commanded output operates only its intended normally open contact. Test power loss, sensor fault, watchdog reset and relay release. Check contact operation with a meter.
5. Follow [commissioning](../docs/commissioning.md) for provisioning and protection settings. Connect equipment only after the installer has verified ratings, isolation, enclosure, protective controls and operation. Keep a working fallback thermostat.

## Release checks

KiCad routing and schematic-parity checks passed for this revision. They do not establish electrical safety or product certification. Before production, validate the physical fit, relay pickup and contact suitability for actual 24 VAC inductive loads, switch low-level reliability, GPIO and supply margins, fault behavior, thermal rise, EMC, isolation and environmental performance. Review applicable safety requirements and obtain any required approvals. Use an external approved isolated 5 V supply and an appropriate enclosure. No mains or 24 VAC may be connected to the logic supply terminals.
