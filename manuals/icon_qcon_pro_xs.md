---
device_id: "icon_qcon_pro_xs"
manufacturer: "iCON ProAudio"
model: "QCon Pro XS"
manual_version: "PD3 V1.02 (English)"
---

## 1. Architecture & Signal Flow

The QCon Pro XS is a **USB MIDI DAW control surface** and the expansion unit for
the QCon Pro X. It provides additional motorized faders, encoders and buttons; it
can also run standalone over USB. It speaks Mackie Control or HUI and has no audio
path.

## 2. Physical I/O & Electrical Specs

| Connection | Type | Notes |
| :--- | :--- | :--- |
| USB | USB connector (standard type) | To the Mac/PC; class-compliant USB MIDI. Also the link to the host when used as an expansion unit. |
| DC IN | 12 V / 2.5 A adapter | External adapter; current consumption 2 A or less. |

- Power supply: **12 V / 2.5 A DC**.
- Weight **4.09 kg**; dimensions **309 (L) x 416 (W) x 188 (H) mm**.
- The manual documents no 5-pin DIN, no pedal jacks and no audio ports on the XS.

## 3. Sync, Clock & MIDI Routing Rules

- MIDI runs over **USB only**; no DIN MIDI and no MIDI clock are documented.
- The unit is either an expansion of the Pro X or a standalone USB controller.
- No MIDI THRU or hardware merge exists.

## 4. MIDI CC & NRPN Reference Table

No fixed parameter CC map is published. User-Defined mode in iMap assigns a
control element to Pitch, Note or CC, a channel (1-16) and a value (0-127).
Mackie Control/HUI use their own protocol. No NRPN map is documented.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| USB MIDI | Yes | Yes | Class-compliant device. |
| Mackie Control / HUI | Yes | Yes | Selected per DAW. |
| Program change | - | - | Not documented as a control-surface function. |
| MIDI clock | - | - | Not documented. |
| 5-pin DIN | - | - | No DIN ports. |

## 6. Global Settings & Key Button Combos

- Standalone: connect USB, select **unit number 1**, then select the DAW with the
  channel Rec buttons; the last DAW mode is remembered.
- As an expansion, it links to the QCon Pro X extension ports and works as extra
  channel strips.
- iMap sets DAW mode and User-Defined messages; a power cycle is required after
  sending. Firmware is upgraded through iMap.

## 7. Complete Manual Reference

Source: `manuals/raw/QCPXS-PD3V102-English.md` (iCON QCon Pro XS user manual,
PD3 V1.02). The manual documents the rear panel, specifications, standalone and
expansion use, DAW modes and iMap. No audio, DIN MIDI, clock or pedal jacks are
documented for the XS.
