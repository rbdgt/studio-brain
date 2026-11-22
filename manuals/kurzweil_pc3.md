---
device_id: "kurzweil_pc3"
manufacturer: "Kurzweil"
model: "PC3 / PC361 / PC3K8"
manual_version: "PC3 Musician's Guide V2; PC3K Musician's Guide V3"
---

## 1. Architecture & Signal Flow

The PC3 family is a **VAST synthesis workstation** with 16-zone setups, KB3 organ
modeling, a sequencer and effects. The PC3K adds sample loading and a larger
internal file system. Audio flows from the synthesis engine to four balanced main/aux
outputs and a stereo S/PDIF digital output; no audio input is documented.

## 2. Physical I/O & Electrical Specs

- **Audio outputs:** four 1/4" balanced TRS jacks - **Main Left/Right** and
  **Aux Left/Right**. Maximum output **+21 dBu**, 400 ohm balanced source. Aux can
  duplicate Main in Master mode. Headphones: 1/4" stereo, 8 Vrms maximum, 47 ohm.
- **Digital:** one RCA **Digital Out** (S/PDIF); one RCA **Sync In** that accepts an
  S/PDIF clock only - it is **not** a word-clock input.
- **MIDI:** 5-pin DIN **IN, OUT and THRU**. The THRU jack can be switched to act as a
  second OUT.
- **Pedals:** three 1/4" switch-pedal jacks (defaults CC64 Sustain, CC66 Sostenuto,
  CC67 Soft) and two 1/4" continuous-control jacks (defaults CC11 Expression and
  CC4 Foot Pedal). Switch pedals use a tip-sleeve plug; continuous pedals use a
  10 kOhm linear pot with a tip-ring-sleeve plug.
- **Breath:** 3.5 mm jack; sends MIDI CC2 by default and is reprogrammable.
- **Ribbon:** modular jack for the optional Kurzweil Ribbon Controller only; it can
  send CC1-127. The modular connector is not modelled as a Port.
- **USB:** PC3/PC361 have one **USB Type B** port for USB MIDI or file transfer; a
  USB thumb drive cannot be used in it (xD cards are the storage medium). PC3K8 adds
  a **USB Type A storage port** (max 100 mA) plus a **USB Type B computer port**.
- **Power:** internal AC supply, user-selectable **120/240 V AC** (rear selector),
  0.5 A max at 120 V / 0.25 A at 240 V, **25 W typical**.
- **PC361:** 61 keys, 100 x 35.5 x 12.3 cm, **14.0 kg**.
- **PC3K8:** 88 keys, 138 x 35.5 x 11.0 cm, **24.5 kg**.

## 3. Sync, Clock & MIDI Routing Rules

- Setups have **16 zones**; each zone can use any key range and its own MIDI channel.
- Power-up MIDI channel is **1**; basic channel and zone channels are programmable.
- MIDI clock is **transmitted and received**. S/PDIF Sync In can set the digital
  output sample rate but carries no audio and is not word clock.
- The MIDI THRU jack can be switched to OUT; in THRU it forwards IN, so a chain can
  close a loop if a downstream device echoes back.
- Program Change range is **1-999** (true voice 0-127); SysEx is transmitted and
  received (manufacturer ID 07, device ID 0-127, default 0).

## 4. MIDI CC & NRPN Reference Table

Controller assignments are **programmable per zone**; there is no fixed CC map.
Documented defaults:

| CC# | Function | Notes |
| :---: | :--- | :--- |
| 64 | Switch Pedal 1 | Sustain (default). |
| 66 | Switch Pedal 2 | Sostenuto (default). |
| 67 | Switch Pedal 3 | Soft (default). |
| 11 | Continuous Pedal 1 | Expression / Volume (default). |
| 4 | Continuous Pedal 2 | Foot Pedal, often "wah" (default). |
| 2 | Breath | Breath controller default; reprogrammable. |

No NRPN map is documented; the ribbon can be assigned to CC1-127.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | 1-16 | 1-16 | Per zone. |
| Note number | 0-127 | 0-127 | |
| Velocity | Note on/off | Note on/off | |
| Aftertouch | Channel | Channel (key aftertouch recognized) | |
| Pitch bend | Yes | Yes | |
| Control change | Yes | Yes | Programmable per zone. |
| Program change | 1-999 | 1-999 | True voice 0-127. |
| System Exclusive | Yes | Yes | Manufacturer ID 07. |
| Clock | Yes | Yes | |
| Song position / song select | Yes | Yes | |
| Local / All Notes Off | Yes | Yes | |

## 6. Global Settings & Key Button Combos

- MIDI channel (power-up default **1**), local control, clock source and zone
  channel assignments live in the MIDI/Setup pages.
- The rear **voltage selector** is set for the local mains; do not change it unless
  the line voltage changes.
- The THRU/OUT switch is on the rear panel next to the MIDI jacks.
- PC3/PC361 storage is xD card (type S up to 512 MB or M+ up to 1 GB, FAT16); the
  PC3K8 uses a USB storage device (max 100 mA) and a USB computer port.

## 7. Complete Manual Reference

Sources: `pdfs_to_process/PC3 Musician's Guide V2 5-27-11.pdf` (PC3/PC3X/PC361/
X-Pro) and `PC3K_Musicians_Guide_V3.pdf` (PC3K6/7/8). Rear panel: pp. 26-30;
specifications and MIDI implementation: p345 (PC3) / p353 (PC3K). The ribbon modular
jack, xD card slot and USB storage power limit are recorded in quirks, not as Ports.
