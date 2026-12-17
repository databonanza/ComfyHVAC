# Reference wiring

**Disconnect HVAC power before work.** This is a conceptual single-transformer, 24 VAC conventional or heat-pump interface. Verify the equipment manuals and terminal labels with a qualified technician. Never connect 24 VAC to Pico GPIO or 3V3. Never switch mains using this design.

![Reference wiring](wiring.svg)

## Sensor and clock

| Pico signal | Physical pin | SHT31 | DS3231 |
|---|---:|---|---|
| 3V3 OUT | 36 | VIN | VIN |
| GND | 38 | GND | GND |
| GP0 | 1 | SDA | SDA |
| GP1 | 2 | SCL | SCL |

Use short I²C leads. SHT31 address is 0x44 and DS3231 is 0x68. Check breakout pull-ups are to 3.3 V. Place the sensor away from relay and Pico heat, with airflow. Access to spare Pico pins may require suitable headers and a modified enclosure.

## Relay contacts

The Pico plugs into the Pico-Relay-B socket. Firmware assumes active-high channels. Confirm polarity and channel numbering on your board revision with a meter before use.

| Channel | Pico GPIO | Logical output | Conventional | Heat pump |
|---|---|---|---|---|
| CH1 | GP21 | W1 | W / W1 | Unused |
| CH2 | GP20 | W2 | W2 if supported | Unused |
| CH3 | GP19 | Y1 | Y / Y1 | Y / Y1 |
| CH4 | GP18 | Y2 | Y2 if supported | Unused |
| CH5 | GP17 | G | G | G |
| CH6 | GP16 | OB | Unused | O/B |
| CH7 | GP15 | AUX | Unused | AUX if electric backup supported |
| CH8 | GP14 | Unused | Leave open | Leave open |

For a verified single-transformer system, connect the equipment's R control supply to COM on each **used** relay. Connect each relay NO to the corresponding equipment terminal. Leave NC unused. C remains the equipment common and is not connected to Pico GND. The relay contacts provide the separation. Follow the manufacturer's isolation and enclosure requirements. Do not join separate transformers.

Power the board using its specified 5 V input via an approved USB supply and data cable. Check the board's power instructions before connecting USB to a computer and external power simultaneously. Keep HVAC conductors physically separated from logic wiring.

Heat-pump O/B polarity is configured during provisioning. AUX is only for compatible electric backup heat. Dual-fuel systems need a different, equipment-specific interlock design. Leave unsupported terminals disconnected.

