---
device_id: "icon_qcon_pro_x"
manufacturer: "iCON ProAudio"
model: "QCon Pro X"
manual_version: "PD3 V1.03 (English)"
---

## 1. Architecture & Signal Flow

The QCon Pro X is a **USB MIDI DAW control surface**, not an audio device. It has
motorized faders, dual-function rotary encoders, illuminated channel/transport
buttons, a jog wheel and dual back-lit LCDs. It speaks **Mackie Control** or **HUI**
to the host, and iMap software can remap controls in User-Defined mode. No audio
passes through it.

## 2. Physical I/O & Electrical Specs

| Connection | Type | Notes |
| :--- | :--- | :--- |
| USB | USB connector (standard type) | To the Mac/PC; class-compliant USB MIDI. Bus power alone is not sufficient. |
| EXTENSION 1-3 | USB connector (B-Type) | Connect an expansion unit such as the QCon Pro XS. The manual shows three extension ports. |
| USER A / USER B | 1/4" TRS | Foot-pedal jacks; functions assigned in Mackie Control mode. |
| DC IN | 12 V / 2.5 A adapter | The supplied adapter is required; USB bus power is insufficient. |

- Power supply: **12 V / 2.5 A DC**, current consumption **2 A or less**.
- Weight **6 kg**; dimensions **473 (L) x 416 (W) x 188 (H) mm**.
- A Kensington lock port and an Auto/Manual DAW switch are on the unit.

## 3. Sync, Clock & MIDI Routing Rules

- MIDI runs over **USB only**; the manual documents no 5-pin DIN ports and no
  MIDI clock transmit/receive.
- The host sees a USB MIDI device; Mackie Control or HUI is selected per DAW.
- There is no MIDI THRU and no hardware merge, so the unit cannot forward or close
  a MIDI loop.

## 4. MIDI CC & NRPN Reference Table

The unit does not publish a fixed parameter CC map. In **User-Defined mode**, iMap
assigns a control element to a MIDI message type (Pitch, Note or CC), a channel
(1-16) and a value (0-127). Mackie Control/HUI use their own protocol messages.
No NRPN map is documented.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| USB MIDI | Yes | Yes | Class-compliant device. |
| Mackie Control / HUI | Yes | Yes | Selected per DAW. |
| Program change | - | - | Not documented as a control-surface function. |
| MIDI clock | - | - | Not documented. |
| 5-pin DIN | - | - | No DIN ports. |

## 6. Global Settings & Key Button Combos

- **Auto/Manual** rear switch selects automatic DAW detection or manual DAW
  selection.
- DAW mode is selected with the `<<` / `>>` buttons and confirmed with DAW; the
  last mode is remembered.
- iMap sets DAW mode (Mackie/HUI) and User-Defined MIDI messages, then sends the
  configuration over USB; a power cycle is required after sending.
- Firmware is upgraded through iMap over USB.

## 7. Complete Manual Reference

Source: `manuals/raw/QCONPX-PD3V103-English.md` (iCON QCon Pro X user manual,
PD3 V1.03). The manual documents the rear panel, specifications, DAW modes and
iMap. No audio ports, DIN MIDI, clock or pedal-voltage specification are stated.
