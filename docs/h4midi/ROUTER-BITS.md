# H4MIDI WC — Router bit map

> Evidence folder: the export files were deleted on 2026-12-01; the citations below name the exports the values were
> read from, not files that still exist here. See `README.md`.

How `Router[36]` in an HxMIDI Tools export is encoded, derived from the exports in this folder. Every claim below
cites the evidence that produced it; nothing here is inferred from the manual (which does not describe the format).

## The encoding in one sentence

**The cell index is the source; a bit inside the cell is a destination.** A link is one bit, never one cell - so
the number of non-zero cells says nothing about the number of links.

```
Router[13] = 0x31FF   ->  source #13 = MIDI IN 1
                         bits 0-7, 12 = per-source state (not routes)
                         bit 13 (0x2000) = routed to MIDI OUT 1
```

## Sources (cell index)

| Cells | Source | Confidence | Evidence |
| :-- | :-- | :-- | :-- |
| 8-11 | USB-C Virtual In 1-4 | high | factory -> clear delta put USB-C In 1 -> MIDI Out 1 in cell 8, In 2 -> Out 2 in cell 9; `fanin_out1` gave cells 9-11 the Out 1 bit |
| 12 | WIDI Core BLE In | medium | already carried the Out 1 bit in every export; untouched by routing edits; module not fitted in this unit |
| 13-14 | MIDI IN 1 / MIDI IN 2 | high | probes 01-03 (drawing a link changes these cells) and the factory -> clear delta |
| 0-7 | USB-A host **reservations** (ports 1-8) | medium | identical `0x7000` in every export, including clear; the app shows "No MIDI device connected" and offers nothing to edit |

## Destinations (bit inside a source cell)

| Bit | Hex | Destination | Confidence | Evidence |
| ---: | :-- | :-- | :-- | :-- |
| 8 | `0x0100` | USB-C Virtual Out 1 | high | factory: MIDI In 1 -> USB-C Out 1 (owner-confirmed) |
| 9 | `0x0200` | USB-C Virtual Out 2 | high | factory: MIDI In 2 -> USB-C Out 2 |
| 10 | `0x0400` | USB-C Virtual Out 3 | high | `fanout_in1` (In 1 -> every destination) |
| 11 | `0x0800` | USB-C Virtual Out 4 | high | `fanout_in1` |
| 13 | `0x2000` | MIDI OUT 1 | high | `probe_01_i1_o1`, `probe_03_i2_o1`, `fanin_out1` |
| 14 | `0x4000` | MIDI OUT 2 | high | `probe_02_i1_o2` |
| 15, 16 | `0x8000`, `0x10000` | **pristine-factory only** | high | present in `factory_default` (Activated `00`) and absent from `serialcheck` (Activated `10`) on the same serial - the first save clears them |
| 0-7, 12 | `0x00FF`, `0x1000` | **per-source state, not routes** | medium | present after *Clear router*, unchanged by every routing edit |

## Worked examples

**`factory_default.hxp`** (owner-confirmed links):

| Cell | Value | Reading |
| ---: | :-- | :-- |
| 8 | `0x3000` | USB-C In 1 -> MIDI Out 1 (+ bit 12 state) |
| 9 | `0x4000` | USB-C In 2 -> MIDI Out 2 |
| 13 | `0x11FF` | MIDI In 1 -> USB-C Out 1 (+ bits 0-7 state) |
| 14 | `0x12FF` | MIDI In 2 -> USB-C Out 2 (+ bits 0-7, 12 state) |

**`FSHLiveConfig.hxp`** (the studio preset):

| Cell | Value | Reading |
| ---: | :-- | :-- |
| 0 | `0x4000` | USB-A host reservation 1 -> MIDI Out 2 - a leftover, invisible in the UI while no host is connected |
| 13 | `0x2000` | MIDI In 1 ("Octatrack") -> MIDI Out 1 ("Samples / Modular") |
| 14 | `0x6000` | MIDI In 2 ("Drehbank") -> MIDI Out 1 **and** MIDI Out 2 |

**`probe_00_clear.hxp`** - *Clear router* is **not** an empty file: cells 0-7, 8, 12, 13 and 14 keep their per-source
state (`0x7000`, `0x1000`, `0x61FF`, `0x10FF`, `0x10FF`). Zero destination bits, non-zero cells.

## Rules for reading an export

1. Diff two exports and look at **bits**, not cells.
2. Ignore bits 0-7 and 12 in cells 8-14; they are per-source state.
3. Ignore cells 0-7 unless the question is about USB-A host reservations.
4. Metadata (`Product`, `Firmware`, `Software`, `Serial`, `PresetName`, `Activated`) is never part of a diff - see `PROBES.md`, "Identity fields are not evidence". `filter_in1_c1` and `filter_in1_c1_2` are the same edit with identical arrays and two different identities.

## Still unknown

- Bits **15/16**: only the factory state of USB-C In 3/4 uses them; a connected USB host device might explain them.
- What bits 0-7 and bit 12 actually store (channel/message defaults is the leading hypothesis; the Filter page is
the place those would be set).
- `FilterChannels[72]` / `FilterStatus[72]` indexing - the two Filter-page probes (`F1`/`F2` in `PROBES.md`) close it.
- `Mapper.cfg1` / `cfg2` byte layout.
