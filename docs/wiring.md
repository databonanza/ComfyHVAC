# Reference wiring

**Disconnect HVAC power before work.** This is a conceptual single-transformer, 24 VAC interface. Verify manuals and terminal labels. Never connect 24 VAC to Pico GPIO or 3V3. Never switch mains with this design.

![Reference wiring](wiring.svg)

## Sensor and clock

| Pico signal | Physical pin | SHT31 | DS3231 |
|---|---:|---|---|
| 3V3 OUT | 36 | VIN | VIN |
| GND | 38 | GND | GND |
| GP0 | 1 | SDA | SDA |
| GP1 | 2 | SCL | SCL |

Use short I²C leads. SHT31 address is 0x44 and DS3231 is 0x68. Check pull-ups are to 3.3 V. Keep the sensor away from board heat.

## Physical enable interlock

Use an installer-selected, appropriately rated, mechanically linked, electrically isolated two-pole switch. One pole interrupts the 24 VAC R feed to all used relay COM terminals. The isolated second pole connects 3V3 to GP2 (physical pin 4) in the ON position. Add a 10 kΩ pull-down from GP2 to GND (pin 38). Never bridge the two circuits.

~~~text
HVAC R ---- [24 VAC rated pole] ---- relay COM terminals
                mechanically linked
Pico 3V3 -- [isolated logic pole] -- GP2
                                      |
                                    10 kΩ
                                      |
                                   Pico GND
~~~

Verify isolation, ratings, enclosure and switch operation. OFF must remove R regardless of GPIO state. This switch is a commissioning disconnect; it does not replace equipment safety controls.

## Relay contacts

The Pico plugs into the Pico-Relay-B socket. Firmware assumes active-high channels. Confirm polarity and numbering on your board revision with a meter.

| Channel | GPIO | Output | Conventional | Heat pump |
|---|---|---|---|---|
| CH1 | GP21 | W1 | W / W1 | Unused |
| CH2 | GP20 | W2 | W2 if supported | Unused |
| CH3 | GP19 | Y1 | Y / Y1 | Y / Y1 |
| CH4 | GP18 | Y2 | Y2 if supported | Unused |
| CH5 | GP17 | G | G | G |
| CH6 | GP16 | OB | Unused | O/B |
| CH7 | GP15 | AUX | Unused | Electric AUX if supported |
| CH8 | GP14 | Unused | Leave open | Leave open |

Connect switched R to COM on each used relay. Connect each relay NO to its corresponding equipment terminal. Leave NC unused. C remains the equipment common and never connects to Pico GND. Do not join transformers.

Power the board with its specified 5 V input and approved USB supply. Follow manufacturer instructions before connecting USB and external power simultaneously. Separate HVAC conductors from logic wiring. O/B polarity is provisioned locally. Dual-fuel systems need a different interlock.
