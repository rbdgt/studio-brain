---
device_id: "korg_wavestation"
manufacturer: "Korg"
model: "Wavestation / Wavestation EX (keyboard)"
manual_version: "Player's Guide (1990) + Version 3 Addendum"
---

## 1. Architecture & Signal Flow

The Wavestation is a **digital vector-synthesis and wave-sequencing synthesizer**:
32 voices, four oscillators per voice, a filter and amplifier per voice, two LFOs
and two envelope generators. Each oscillator can play a single wave or a **Wave
Sequence**; a Mix Envelope moves the levels of the four oscillators (Vector
Synthesis). A dual multi-effects processor (MDE) can route patches to the stereo
bus (1/2) or the auxiliary outputs (3/4).

- 16-channel multitimbral **Multiset** reception (the guide states 16-channel MIDI
  reception and 16 configurations). Per-part routing is not detailed in this guide.
- Memory: internal ROM/RAM banks plus optional PROG and PCM cards. The guide does
  not give a complete bank count here; see the Reference Guide.
- The **EX** is the expanded keyboard version; the supplied **Version 3 Addendum**
  documents its added effects and SysEx enhancements. The **A/D** is a different
  rack model with analog inputs and is **not** covered by this manual.

## 2. Physical I/O & Electrical Specs

Documented on the keyboard model's back panel:

| Connection | Type | Notes |
| :--- | :--- | :--- |
| OUTPUT 1/L, 2/R | 1/4" phone jack | Normal stereo bus; use 1/L alone for mono. |
| OUTPUT 3, 4 | 1/4" phone jack | Auxiliary outputs; patches can be routed here instead of 1/2. |
| PHONES | 1/4" stereo phone jack | A copy of 1/L and 2/R. |
| MIDI IN / OUT / THRU | 5-pin DIN | THRU carries a copy of MIDI IN. |
| DAMPER | jack (type not stated) | Footswitch for SUSTAIN (default), PERF ADVANCE, EFFECTS SWITCH or OFF. |
| ASSIGNABLE PEDAL/SW 1, 2 | jack (type not stated) | Footpedal or footswitch, assignable on the FOOT PEDAL ASSIGN page. |
| AC Power | detachable mains cord | Connector type and line voltage are **not stated** in the guide. |

- Power consumption: **11 W**.
- Dimensions: **100 (W) x 35 (D) x 11 (H) cm**. Weight: **12.5 kg** (the OCR
  printed "125 Kg"; 12.5 kg is the plausible reading and is flagged as OCR-derived).
- PROG DATA and PCM DATA card slots exist; they are not modelled as ports.

### Wavestation A/D (service manual page 2)

- **Analog Inputs 1 and 2** with 64× oversampling ADCs. Sensitivity referred to
  0.775 V RMS: **Mic −40 dBu, Line −10 dBu, Pro +4 dBu**; input impedance **47 kΩ**.
- **Outputs: 1/L, 2/R, Balanced 1/L, 2/R, 3, 4 and headphones.**
- No keyboard. Performance controllers are the **joystick and master volume**;
  control inputs are assignable **footswitch/pedal 1 and 2**.
- **12 W**, **430 (W) × 89 (H) × 406 (D) mm**, **5.1 kg**.
- The service manual does not print connector types for the analog inputs,
  balanced outputs or pedal jacks. Those are not guessed here.

## 3. Sync, Clock & MIDI Routing Rules

- MIDI is 16-channel; the implementation chart gives **default channel 16,
  memorized**. Mode messages are ignored (the chart says "Mode Messages Ignored").
- **MIDI clock is received, not transmitted** (chart: Clock transmit X). Wave
  Sequences can be set to follow MIDI clock by changing **Wave Sequence Sync** from
  INTERNAL to MIDI.
- MIDI THRU is a hardware copy of MIDI IN, so a long chain forwards everything and
  can close a loop if a downstream device echoes back.
- System Exclusive is used for bulk and parameter data; the Version 3 Addendum
  documents the compatibility SysEx format.
- Program Change is received (chart range 0-127).
- Local ON/OFF is listed in the implementation chart; the factory default is not
  stated.

## 4. MIDI CC & NRPN Reference Table

From the printed **MIDI Implementation Chart** (dated Aug 1990). The chart is
image-only and OCR-derived; verify any row against page 66 before relying on it.

| CC# | Parameter | Notes |
| :---: | :--- | :--- |
| 1 | Mod Wheel | Continuous controller. |
| 4 | Foot Control | Assignable pedal input. |
| 6 | Data Entry | Data entry for RPN. |
| 16 | Joy-X | Joystick X axis. |
| 17 | Joy-Y | Joystick Y axis. |
| 100 | RPN LSB | Registered parameter number, low byte. |
| 101 | RPN MSB | Registered parameter number, high byte. |

- The chart also names **Bank Select (MSB)**, but the OCR does not preserve its
  controller number; it is not listed here until verified.
- **No NRPN map is documented** in this guide.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | 16 | 16 (memorized) | Chart default/changed. |
| Mode | - | 1, 3 | Mode messages ignored. |
| Note number | 0-127 | 0-127 | Chart prints 127 as the range. |
| Velocity | Note on/off | Note on/off | |
| Aftertouch | Channel | Channel | Chart lists channel aftertouch. |
| Pitch bend | Yes | Yes | |
| Control change | Yes | Yes | See CC table. |
| Program change | 0-127 | 0-127 | |
| System Exclusive | Addendum | Addendum | Bulk/parameter data. |
| Clock | No | Yes | Wave Sequence Sync can follow it. |
| Song position / song select | - | - | Not documented. |
| Local ON/OFF, All Notes Off, Active Sense, Reset | - | Yes | Chart lists the aux messages. |

## 6. Global Settings & Key Button Combos

| Setting | Options | Default | Where |
| :--- | :--- | :--- | :--- |
| MIDI Channel | 1-16 | **16** | GLOBAL > MIDI Channel |
| Wave Sequence Sync | INTERNAL / MIDI | INTERNAL (implied) | GLOBAL > Wave Sequence Sync |
| Damper assign | SUSTAIN / PERF ADVANCE / EFFECTS SWITCH / OFF | **SUSTAIN** | FOOT > Damper |
| Pedal/SW 1 assign | VOLUME / MODULATION / SUSTAIN / PERF ADVANCE / EFFECTS SWITCH / OFF | not stated | FOOT PEDAL ASSIGN > Pedal 1 |
| Pedal/SW 2 assign | same as above | not stated | FOOT PEDAL ASSIGN > Pedal 2 |
| Local control | ON / OFF | not stated | GLOBAL > Local |

Other operational facts:

- Select Performances with the dial; BANK changes the memory bank.
- The display is a 64 x 240 back-lit LCD with soft-key menus.
- The guide's editing chapters cover Performance, Patch, Effects, Vector Synthesis
  and Wave Sequencing; patch-level parameter pages are in the Reference Guide.

## 7. Complete Manual Reference

Sources for this normalized manual, in order of authority:

1. `manuals/raw/WSPlayersGuide_E.md` — Korg Wavestation **Player's Guide**, by
   Stanley Jungleib (1990). Back panel, MIDI implementation chart, specifications.
2. `WSEX_Owners_Manual.pdf` — the supplied file is the **Version 3 Addendum**:
   EX software enhancements, effects, SysEx compatibility, troubleshooting.
3. `WS_ADPerformanceNote_E.pdf` — **A/D Performance Notes**, a supplement for
   performances, wave sequences, MIDI clock and analog-input hints.
4. `sm-ws-ad.pdf` page 2 — **Wavestation A/D service manual**, the source for the
   analog inputs, output list, 12 W consumption, dimensions and weight. Schematics
   and parts lists are not used.

Known gaps (do not invent):

- **Connector types of the A/D analog inputs, balanced outputs and pedal jacks** —
  the service manual prints the electrical specification, not the jack types.
  The A/D class flags 1/4" TRS / XLR as unconfirmed working assumptions.
- **A/D line voltage and inlet connector type** — not stated.
- **Connector type of DAMPER and PEDAL/SW 1-2 on the keyboard models** — the guide
  says "jack" without a type; not modelled as ports until confirmed.
- **Bank Select CC number, NRPN map, full parameter CC map** — the printed chart
  does not preserve them in OCR; parameter editing is SysEx-based.

