# Carrier wiring

Disconnect HVAC power before work. This interface supports a single 24 VAC control transformer. Check equipment manuals and terminal functions. Never connect mains or 24 VAC to logic terminals. The external isolated 5 V supply powers the carrier.

![Carrier wiring](wiring.svg)

## Connectors

| Connector | Position | Connection |
|---|---|---|
| J1 | 1–8 | R IN, W1, W2, Y1, Y2, G, O/B, AUX respectively |
| J2 | 1–2 | R IN and switched R, through one pole of the external enable switch |
| J3 | 1–2 | 3V3 and ENABLE, through the isolated second pole of the same switch |
| J4 | 1–2 | Regulated isolated +5 V and GND respectively |

Use the PCB markings and schematic to identify position 1. Verify with a meter before connecting. The switch must be mechanically linked, electrically isolated between poles, rated for the 24 VAC inductive control load and suitable for low-level 3.3 V logic switching. OFF must open both poles. Never bridge J2 and J3. R from the equipment goes to J1 pin 1. The relay common bus receives switched R through J2. Equipment C stays at the equipment and never connects to logic GND.

## Equipment outputs

| Relay | J1 | Conventional | Heat pump |
|---|---:|---|---|
| K1 | 2 | W/W1 | Leave open |
| K2 | 3 | W2 if supported | Leave open |
| K3 | 4 | Y/Y1 | Y/Y1 |
| K4 | 5 | Y2 if supported | Leave open |
| K5 | 6 | G | G |
| K6 | 7 | Leave open | O/B |
| K7 | 8 | Leave open | Electric AUX if supported |

The relays switch normally open contacts. Their NC contacts are unused. Confirm O/B polarity and all equipment-specific requirements. Separate HVAC and logic wiring in the enclosure. Dual-fuel systems, communicating equipment and separate R/Rc transformers require a different interface. The enable switch is a commissioning disconnect and does not replace independent safety controls.

See [PCB population and acceptance](../hardware/POPULATION.md).
