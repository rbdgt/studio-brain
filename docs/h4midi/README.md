# H4MIDI WC ? configuration evidence

Vendor artefacts captured from **HxMIDI Tools 8.6** for the studio's **CME H4MIDI WC** (device firmware V7.0, host
firmware 4.7). They live here because the normalized manual (`manuals/cme_h4midi_wc.md`) can only describe the
*software's* shape from prose - the actual option lists are screenshots inside the PDF, which the Docling pass
dropped. These files are the evidence behind every "software" claim in the device class.

**Provenance, not model.** No code path reads this folder: the class declares only that the hardware *can* route
(`routing: programmable`, endpoints, layers, presets) and every rig states its own routes in its setup. These pages
record what the vendor app and the unit actually did, so a claim can be re-checked instead of re-derived.

**The export files were deleted on 2026-12-01** to keep the repository small: 19 `.hxp` preset/probe exports and the
5 app screenshots were removed. What remains is the decode of those exports; every value quoted below and in
`PROBES.md` was read from them before they went. Regenerating them needs the unit and HxMIDI Tools 8.6, so treat the
quotations as the record.

| File | What it is |
| :--- | :--- |
| **`ROUTER-BITS.md`** | **The decoder**: what every source cell and destination bit means, with evidence and confidence |
| `FILTER-BITS.md` | The filter decoder: index = port, channel bit *n* = channel *n+1*, message-class mask |
| `PROBES.md` | The audit trail: what each export was and what it proved |
| this file | What was captured and what it established |

## What was captured (before the exports were removed)

- `FSHLiveConfig.hxp` - the studio preset export: `Router[36]`, `FilterChannels[72]`, `FilterStatus[72]`,
  `Mapper[16]`, `PresetSetting`.
- `factory_default.hxp` - *Reset all to factory defaults*, exported unchanged.
- One-change-at-a-time probes: `probe_00_clear` … `probe_03_i2_o1`, plus `fanout_in1` / `fanin_out1` (they decoded
  both axes) and the filter probes.
- Five screenshots of the app: MIDI Router, MIDI Filter, MIDI Mapper (slot 1), Settings (product/port, preset recall)
  and Firmware.

## What these establish (facts, not guesses)

- **Seven router endpoints**, each renamable in the app:
  - USB-C Virtual In/Out 1-4 (four virtual ports on one USB-C jack)
  - WIDI Core BLE In/Out - greyed: **no WIDI Core module is fitted** in this unit
  - MIDI In 1 / In 2 and MIDI Out 1 / Out 2 (5-pin DIN)
  - In the studio preset the MIDI ports are named In 1 = "Octatrack", In 2 = "Drehbank", Out 1 = "Samples /
    Modular", Out 2 = "Octatrack".
- **Routing is `source cell + destination bit`, not one cell per link** (`ROUTER-BITS.md`): cells 8-11 = USB-C In
  1-4, cell 12 = BLE In, cells 13-14 = MIDI In 1-2, cells 0-7 = USB-A host reservations; bits 8-11 = USB-C Out 1-4,
  bits 13-14 = MIDI Out 1-2. A non-zero cell therefore says nothing about how many links exist.
- **The studio preset decodes completely:** In 1 -> Out 1, In 2 -> Out 1 + Out 2, plus an invisible carry-over
  (host reservation 1 -> Out 2) that the UI does not draw while no host is connected.
- **Channels are filtered on the Filter page**, per input *or* output: 16 channel buttons x 18 message classes
  (Messages 8, Common 4, Real-time 6). The studio preset filters nothing (`FilterStatus` all zero, no checkbox
  ticked) even though two `FilterChannels` cells carry values (28 = `0x70C0`, 29 = `0x8000`).
- **`Clear router` is not an empty file:** it clears destination bits but keeps per-source state and the host
  reservations.
- **Preset recall** is configured but **switched off**: message = Program Change, channel = Any, program number
  range **0-3** (four presets). No factory CC number exists.
- **Mapper page**: 16 slots, each a transformer (message in -> message out, channel min/max + output channel
  min/max, transpose channel, keep original, two value ranges with Follow / Invert / Curve / Compress-Expand).
  All 16 sit at the same defaults except slot 7 (`cfg1 = 0xEF00F08`), i.e. one mapper is set.
- **Versions**: app 8.6, host firmware 4.7, **device firmware V7.0**. The export's `Firmware` field is the host
  firmware, not the device firmware.

## What is NOT decoded yet

1. Bits 15/16, used only by the factory state of USB-C In 3/4 (which had nothing connected). Likely host/BLE
   reservations; a host-device probe would settle it. They never affect a drawn link.
2. What bits 0-7 and bit 12 store per source - leading hypothesis: channel/message defaults.
3. How `FilterChannels` / `FilterStatus` index port, channel, message class and the enable flag (the two Filter
   probes in `PROBES.md`).
4. The byte layout of `Mapper.cfg1` / `cfg2`, and the meaning of `PresetSetting = 0x4300` / `Activated`.

## Ownership of these facts

A preset export is **rig state** (Layer 3), not a device capability: the class says *what is programmable*, a setup
says *what is programmed*. Nothing from these presets belongs in `devices/cme_h4midi_wc.yaml`. The exports also
contain the unit's **serial number**, which is why this folder is the only place it appears.
