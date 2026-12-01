# H4MIDI WC — probe log

> **The export files these probes produced were deleted on 2026-12-01.** The table below is the record of what each
> one was and what it proved; the values quoted are what was read from them at the time. Regenerating them needs the
> unit and HxMIDI Tools 8.6. See `README.md`.

Every export in this folder, what it was meant to prove, and what it did prove. All probes ran on the same unit
(serial `00169A52036D938A00005558`, host firmware 4.7, device firmware V7.0) in HxMIDI Tools 8.6, one UI change at
a time. Metadata (`PresetName`, `Activated`) is ignored in every diff.

**The decoder produced by these exports lives in `ROUTER-BITS.md`.**

| File | Starting point | What was done |
| :-- | :-- | :-- |
| `factory_default.hxp` | - | *Reset all to factory defaults*, exported unchanged |
| `probe_00_clear.hxp` | factory | *Clear router*, exported |
| `probe_01_i1_o1.hxp` | factory | Clear, then draw **MIDI In 1 -> MIDI Out 1** |
| `probe_02_i1_o2.hxp` | factory | Clear, then **MIDI In 1 -> MIDI Out 1 + Out 2** |
| `probe_03_i2_o1.hxp` | factory | Clear, then **MIDI In 1 -> Out 1** and **MIDI In 2 -> Out 1** |
| `fanout_in1.hxp` | factory | **MIDI In 1 -> every drawable destination** |
| `fanin_out1.hxp` | factory | **Every source -> MIDI Out 1** |

## Step 1 - drawing a link adds a bit

| Cell | 00_clear | 01_i1_o1 | 02_i1_o2 | 03_i2_o1 |
| ---: | :-- | :-- | :-- | :-- |
| 13 | `10FF` | **`30FF`** | **`70FF`** | `30FF` |
| 14 | `10FF` | `10FF` | `10FF` | **`30FF`** |

- In 1 -> Out 1 adds `0x2000` (bit 13), In 1 -> Out 2 adds `0x4000` (bit 14).
- In 2 -> Out 1 puts the same `0x2000` in cell 14: **each source owns a cell**.
- `FilterChannels`, `FilterStatus` and `Mapper` were byte-identical in every probe - routing and filtering are
  separate layers.

## Step 2 - factory vs clear maps four links

The owner confirmed the factory default connects In 1 -> USB-C Out 1, In 2 -> USB-C Out 2, USB-C In 1 -> MIDI Out 1
and USB-C In 2 -> MIDI Out 2. The delta is exactly six bits:

| Cell | factory | clear | bit | Owner-confirmed link |
| ---: | :-- | :-- | ---: | :-- |
| 8 | `3000` | `1000` | 13 | USB-C In 1 -> MIDI Out 1 |
| 9 | `4000` | `0000` | 14 | USB-C In 2 -> MIDI Out 2 |
| 10 | `8000` | `0000` | 15 | not connected at factory - unknown state |
| 11 | `10000` | `0000` | 16 | not connected at factory - unknown state |
| 13 | `11FF` | `10FF` | 8 | MIDI In 1 -> USB-C Out 1 |
| 14 | `12FF` | `10FF` | 9 | MIDI In 2 -> USB-C Out 2 |

## Step 3 - fan-out maps the destinations

`fanout_in1` changed only cell 13 (`0x11FF` -> `0x7FFF`), adding bits **9, 10, 11, 13, 14**. With bit 8 already
present that is six destinations: bits 8-11 = USB-C Virtual Out 1-4, bits 13-14 = MIDI Out 1-2.

## Step 4 - fan-in maps the sources

`fanin_out1` gave bit 13 to cells **9, 10, 11, 13, 14**; cells 8 and 12 already had it. So cells 8-14 are the seven
sources (USB-C In 1-4, BLE In, MIDI In 1-2), and the untouched cells 0-7 are the eight USB-A host reservations.

## What this established

1. **Cell index = source, bit = destination.** A link is one *bit*; a non-zero cell is not a link. (Earlier notes
   claiming "one cell per link" and "clear leaves a default mesh" were wrong and are withdrawn.)
2. **Sources:** 0-7 USB-A host reservations, 8-11 USB-C Virtual In 1-4, 12 BLE In, 13-14 MIDI In 1-2.
3. **Destinations:** bits 8-11 USB-C Virtual Out 1-4, bits 13-14 MIDI Out 1-2.
4. **Channels are not part of a link.** They are set on the Filter page, per input or output.
5. **`Clear router` is not an empty file:** it removes destination bits but keeps per-source state
   (`0x10FF` in cells 13/14, `0x61FF` in 12, `0x7000` in 0-7, `0x1000` in 8).
6. **The studio preset decodes fully:** cell 13 = `0x2000` (In 1 -> Out 1), cell 14 = `0x6000`
   (In 2 -> Out 1 + Out 2), cell 0 = `0x4000` (host reservation 1 -> Out 2, invisible in the UI).

## Step 5 - the filters (seven probes)

Every probe selected one port, ticked channel 1 (or 2) and one message class, and exported.

| Probe | Port | Cell | `FilterChannels` | `FilterStatus` |
| :-- | :-- | ---: | :-- | :-- |
| `filter_in1_c1` | MIDI In 1 | 13 | `0x0001` (ch 1) | `0x0002` (Note On) |
| `filter_in1_c2` | MIDI In 1 | 13 | `0x0002` (ch 2) | `0x0002` (Note On) |
| `filter_in1_clk` | MIDI In 1 | 13 | `0x0002` (ch 2) | `0x1000` (Clock) |
| `filter_out1_c1` | MIDI Out 1 | 28 | `0x0001` | `0x0002` |
| `filter_ucvi1_c1` | USB-C In 1 | 8 | `0x0001` | `0x0002` |
| `filter_ucvo1_c1` | USB-C Out 1 | 23 | `0x0001` | `0x0002` |
| `filter_umdi1_c1` | USB-A host in 1 | 0 | `0x0001` | `0x0002` |
| `filter_umdo1_c1` | USB-A host out 1 | 15 | `0x0001` | `0x0002` |

Conclusions, all in `FILTER-BITS.md`: index = port (0-29, one block per direction), `FilterChannels` bit *n* = channel
*n+1*, `FilterStatus` bit *n* = the *n*-th message class on the page, both halves required, set bit = blocked.
Indices 30-35 and 36-71 were never written by any probe -> unused.

## Identity fields are not evidence

`filter_in1_c1.hxp` and `filter_in1_c1_2.hxp` are the same edit on the same unit. Their arrays are byte-identical;
only the metadata differs:

| Field | `filter_in1_c1` | `filter_in1_c1_2` |
| :-- | :-- | :-- |
| Product | `H4MIDI-WC` | `H4MIDI WC` |
| Firmware | `7.0` | `4.7` |
| Serial | `001D0011046F8399000015DE` | `00169A52036D938A00005558` |

The owner confirmed one physical unit and the app reports `00169A52036D938A00005558`. So in some exports the app failed
to read the device identity and fell back to the Windows MIDI port name (`H4MIDI-WC`), the device firmware instead of
the host firmware, and a derived serial. The trigger coincides with re-plugging the unit during the host-port probes.

A third twin confirms it a second time: `fanout_in1.hxp` and `fanout_in1_bis.hxp` are the same fan-out, byte-identical in every array, with the two identities (`…15DE` vs `…5558`).

**Rule: diff array content only.** Never derive provenance from `Serial`, `Product`, `Firmware` or `Activated`.

Separately, `factory_default` (Activated `00`) is the only export that carries router bits 15/16; `serialcheck`
(Activated `10`, same serial) does not - so those bits are pristine-factory state, cleared by the first save.

## Still open

| Question | Status |
| :-- | :-- |
| Indices 30-35 and the 36-71 bank | never written in 15 exports covering every block -> unused |
| BLE in/out (12, 27) and the remaining host ports | implied by symmetry; not probed individually |
| `Mapper.cfg1` / `cfg2` layout | optional; one mapper probe would decode it, nothing in the model needs it |

No rig has been written from this preset: the studio setup is pending the Octatrack device class and the
real wiring description.
