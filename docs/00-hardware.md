# 00 · Hardware

## Parts

| Part | Notes |
|---|---|
| Raspberry Pi 3 (Model B or B+) | 4-core ARM CPU, 1 GB RAM, Wi-Fi, Bluetooth, Ethernet, HDMI, 4 USB. The 3B's Wi-Fi only sees 2.4 GHz networks |
| Waveshare 2.13" e-Paper HAT **V4** | 250 × 122 pixels, black & white. The version matters: V3 and V4 need different drivers |
| PiSugar 2 Pro | 5000 mAh battery, real-time clock, one button. Charges over USB-C |
| microSD card | Already set up. Don't format it! (If you do: [06 Recovery](06-recovery.md)) |
| Case | |
| Ethernet cable | Pi ↔ router, an easy way in when Wi-Fi isn't set up |
| Headphones or speaker | 3.5 mm jack |

To use the desktop you also need a screen with HDMI, a USB keyboard and a USB mouse.
You don't *need* them: you can do everything from a laptop over SSH
([05 Access & Wi-Fi](05-access-and-wifi.md)).

## Who uses which pins

The Pi has 40 **GPIO** pins. The screen plugs into them from the top. The
PiSugar touches the bottom of the board with spring-loaded "pogo" pins. They use
different pins, so they don't get in each other's way.

| Thing | Talks over | Pins (GPIO number) |
|---|---|---|
| E-ink screen | **SPI**: fast, one-way, for pictures | MOSI 10, SCLK 11, CS 8, DC 25, RST 17, BUSY 24 |
| PiSugar | **I²C**: slow, two wires, many devices share them | SDA 2, SCL 3 (addresses `0x75` battery, `0x32` clock) |
| Both | Power | 5V, 3.3V, GND |

Try it on the Pi:

```bash
pinout                 # a drawing of the pins
ls /dev/spidev*        # the SPI bus the screen uses
sudo i2cdetect -y 1    # devices on the I²C bus: you should see 32 and 75
```

## Why e-ink?

E-ink is made of tiny capsules with black and white particles that move when
voltage is applied. Once they've moved they stay put, so **the picture stays
with zero power**. That's why the screen still shows something after shutdown.
The downside is that it's slow (a full refresh takes about 2 seconds and flashes),
so the pet's screen only changes when something actually happened.
[07 How it works](07-how-it-works.md) explains how the code deals with that.

## The battery

The PiSugar keeps the Pi running without a cable for a few hours (less with the
desktop and a monitor, more when you only use the e-ink screen and music).
Charge it over the PiSugar's USB-C port. The battery % is on the top right of
the pet's screen; a ⚡ means it's charging. When it's almost empty the Pi shuts
itself down safely.
