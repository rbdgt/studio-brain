---
device_id: "steinberg_ur824"
manufacturer: "Steinberg"
model: "UR824"
manual_version: "Operation Manual (2018)"
---

## 1. Architecture & Signal Flow

The UR824 is a **USB 2.0 audio interface** with 8 analog inputs, 8 analog line
outputs, two optical ports, word clock and DSP mixing (dspMixFx). Eight microphone
preamps feed the analog inputs; the DSP provides channel strips, REV-X reverb and
four monitor mixes. There is **no MIDI I/O** on this unit.

## 2. Physical I/O & Electrical Specs

| Connection | Type | Notes |
| :--- | :--- | :--- |
| MIC/LINE/HI-Z 1-2 | XLR/phone combo, balanced/unbalanced | Front panel; HI-Z switch, PAD (26 dB), +48 V phantom in adjacent pairs. |
| MIC/LINE INPUT 3-8 | XLR/phone combo, balanced/unbalanced | Rear panel. |
| LINE OUTPUT 1-8 | 1/4" phone, balanced/unbalanced | Rear panel; monitor/output routing in dspMixFx. |
| PHONES 1/2 | 1/4" stereo phone | Front panel; each carries one of MIX 1-4. |
| OPTICAL A/B IN/OUT | TOSLINK | Each port is switchable between ADAT and S/PDIF. |
| WCLK IN (OUT) / OUT | BNC | One terminal with an IN/OUT switch, plus a second output. |
| USB 2.0 | USB Type B | Computer or iPad (Camera Connection Kit / Lightning adapter). |
| DC IN 16V | Barrel DC | External 16 V adaptor. |

The manual does not print power consumption, weight or dimensions in the supplied
pages. The WCLK BNC connectors are not modelled as Ports because this schema has no
BNC connector type; they are recorded here and in quirks.

## 3. Sync, Clock & MIDI Routing Rules

- Word clock: WCLK IN/OUT on BNC, with an IN/OUT selector for the shared terminal.
- Optical A/B can carry ADAT or S/PDIF; the format is selected in dspMixFx or the
  Cubase settings. Clock can follow word clock, optical, or USB.
- **No MIDI ports and no MIDI clock.**

## 4. MIDI CC & NRPN Reference Table

Not applicable: the UR824 has no MIDI I/O.

## 5. MIDI Implementation Matrix

Not applicable: no MIDI.

## 6. Global Settings & Key Button Combos

- Front panel: HI-Z, PAD (26 dB attenuation), +48 V, input gain and SIG/PEAK per
  input; PHONES 1/2 level knob.
- Software: dspMixFx UR824 sets input/output routing, channel strip, REV-X and
  MIX 1-4; the Headphones window selects the MIX feeding each phones output.
- Class Compliant mode supports iPad use; USB MIDI is not part of this device.

## 7. Complete Manual Reference

Source: `pdfs_to_process/UR824_OperationManual_en.pdf`, rear/front panel pp. 5-6,
signal-flow appendix pp. 33-39. The manual does not provide power consumption,
weight or dimensions; those are not invented. The WCLK BNC connectors are recorded
but not modelled as Ports.
