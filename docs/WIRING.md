# Wiring and Electrical Notes

## Pin map

| Function | ESP32 DevKit V1 pin | Part pin | Notes |
|---|---:|---|---|
| I2C SDA | GPIO21 | MPU6050 SDA, SSD1306 SDA | Shared bus |
| I2C SCL | GPIO22 | MPU6050 SCL, SSD1306 SCL | Shared bus |
| HC-SR04 trigger | GPIO5 | TRIG | Output |
| HC-SR04 echo | GPIO34 | ECHO through divider | Input-only GPIO; 1 kΩ high side and 2 kΩ low side reduce 5 V to about 3.33 V |
| Potentiometer | GPIO35 | SIG | ADC1 input; outer pins to 3.3 V and ground |
| Mode button | GPIO33 | switch to ground | `INPUT_PULLUP`, active low |
| Green LED | GPIO25 | 220 Ω then anode | Cathode to ground |
| Yellow LED | GPIO26 | 220 Ω then anode | Cathode to ground |
| Red LED | GPIO27 | 220 Ω then anode | Cathode to ground |
| Buzzer | GPIO13 | positive | Negative to ground; simulation part only |
| MPU6050 power | 3V3/GND | VCC/GND | Default address 0x68 |
| SSD1306 power | 3V3/GND | VCC/GND | Address fixed to 0x3C in diagram |
| HC-SR04 power | VIN/GND | VCC/GND | 5 V device; protect ECHO in real hardware |

All grounds are common. The design avoids ESP32 boot-strapping pins for controls and uses ADC1 GPIO35 so Wi-Fi does not contend with a classic ESP32 ADC2 reading. GPIO34 and GPIO35 are input-only by design.

## Echo divider

The physical HC-SR04 ECHO output may reach 5 V, above ESP32 GPIO tolerance. The diagram uses 1 kΩ from ECHO to the GPIO node and 2 kΩ from that node to ground. The ideal divider output is `5 × 2 / (1 + 2) = 3.33 V`. Resistor tolerance and module behavior still require bench verification.

## I2C

The MPU6050 and SSD1306 share SDA/SCL because their default addresses differ. Wokwi's SSD1306 board defaults to 0x3C: https://docs.wokwi.com/parts/board-ssd1306. Real breakout boards may include pull-ups; inspect the modules before adding more. Keep wiring short and verify the bus at the selected voltage.

## Real-hardware cautions

Wokwi wiring is not a production schematic. Confirm board pin labels, supply current, logic levels, buzzer current, protection, EMC, grounding, enclosure ingress rating, temperature, vibration mounting, and vehicle power transients. Use a transistor/diode arrangement if the selected alarm load requires it. Do not connect a bare 5 V echo directly to an ESP32 input.

Web material is paraphrased for compliance with licensing restrictions. Wokwi references: [supported hardware](https://docs.wokwi.com/getting-started/supported-hardware) and [HC-SR04](https://docs.wokwi.com/parts/wokwi-hc-sr04).
