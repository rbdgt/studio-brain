---
device_id: "neutrik_nys_spp_l1"
manufacturer: "Neutrik"
model: "NYS-SPP-L1"
manual_version: "NYS-SPP-L1 datasheet (4 pp)"
---

## 1. Architecture & Signal Flow

The NYS-SPP-L1 is a **passive 19-inch 1U patch panel** with 48 PCB-wired balanced
channels: 24 front pairs and corresponding 24 rear pairs. Each channel is a
four-jack group (top rear, top front, bottom front, bottom rear), so the class
models **24 channels × 4 jacks = 96 ports**.

## 2. Physical I/O & Electrical Specs

- **96 × 1/4-inch TRS jacks** (24 channels, four jacks each), balanced.
- **1U 19-inch** reinforced metal housing; no power, no MIDI.
- The **grey jack** is the normalling identification. Inserting a plug there
  isolates the top row from the bottom row.
- Per-channel grounding clips: individual (no clip), chassis common, chassis top
  or chassis bottom.
- Electrical: AES/EBU analog signal type, <10 mΩ contact resistance, 1 kV DC
  dielectric strength, DC to >50 MHz, >1 GΩ insulation, channel separation
  >100 dB @10 kHz / >40 dB @6 MHz, no phantom power pass-through.
- Mechanical: insertion <20 N, withdrawal >10 N, >10,000 mating cycles.

## 3. Sync, Clock & MIDI Routing Rules

None: a patchbay carries analog audio only. It has no clock, MIDI or digital
processing.

## 4. MIDI CC & NRPN Reference Table

Not applicable.

## 5. MIDI Implementation Matrix

Not applicable.

## 6. Global Settings & Key Button Combos

The only configuration is physical:

- Standard delivery is **half-normalled bottom row**: with no plug in the bottom
  front jack, the top rear signal feeds the top front and the bottom rear.
- Flipping the individual PCB changes the normalling; the NYS-SPCR1 module is the
  alternative send/return configuration.
- Grounding is selected per channel with the supplied clips.

## 7. Complete Manual Reference

Source: `pdfs_to_process/nys-spp-l1.pdf` (Neutrik NYS-SPP-L1 datasheet, 4 pp).
The class models the owner's standard configuration: top row input at the rear and
output at the front; bottom row input at the front and output at the rear, with the
bottom row half-normalled to the top rear.
