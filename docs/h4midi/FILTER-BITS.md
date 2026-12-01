# H4MIDI WC — Filter bit map

> Evidence folder: the export files were deleted on 2026-12-01; the citations below name the exports the values were
> read from, not files that still exist here. See `README.md`.

How `FilterChannels[72]` and `FilterStatus[72]` are encoded, derived from the filter probes in this folder. The
Filter page sets both **per port** (input *or* output); routing is a separate layer (`ROUTER-BITS.md`).

## The encoding in one sentence

**The array index is the port; `FilterChannels[port]` is a channel mask and `FilterStatus[port]` is a message-class
mask.** A filter only acts when **both** are non-zero; a set bit means *blocked*.

```
FilterChannels[13] = 0x0001   -> port 13 = MIDI IN 1, channel mask bit 0 = channel 1
FilterStatus[13]   = 0x0002   -> message mask bit 1 = Note On
                                  => "Note On on channel 1 is filtered on MIDI IN 1"
```

## Port index (same numbering for both arrays)

| Index | Port | Evidence |
| ---: | :-- | :-- |
| 0-7 | USB-A host **in** 1-8 | `filter_umdi1_c1` -> index 0 |
| 8-11 | USB-C Virtual **In** 1-4 | `filter_ucvi1_c1` -> index 8 |
| 12 | BLE In | implied by the symmetric layout |
| 13-14 | MIDI **In** 1-2 | `filter_in1_c1` -> index 13 |
| 15-22 | USB-A host **out** 1-8 | `filter_umdo1_c1` -> index 15 |
| 23-26 | USB-C Virtual **Out** 1-4 | `filter_ucvo1_c1` -> index 23 |
| 27 | BLE Out | implied by the symmetric layout |
| 28-29 | MIDI **Out** 1-2 | `filter_out1_c1` -> index 28 |
| 30-35 | unused | never written in any export |
| 36-71 | unused second bank | never written across 15 exports covering every block |

The order matches the Router's source numbering for inputs (13 = MIDI In 1), which is why the two arrays share it.

## `FilterChannels` — channel mask

Bit *n* = MIDI channel *n + 1*, so `0xFFFF` is all 16 channels.

| Probe | Value at its port | Reading |
| :-- | :-- | :-- |
| `filter_in1_c1` | `0x0001` | channel 1 |
| `filter_in1_c2` | `0x0002` | channel 2 |

## `FilterStatus` — message-class mask

Bit *n* = the *n*-th class in the Filter page, top to bottom (0-indexed). Verified with Note On (bit 1) and Clock
(bit 12); the rest follow the page order the manual prints.

| Bit | Class | | Bit | Class | | Bit | Class |
| ---: | :-- | :-- | ---: | :-- | :-- | ---: | :-- |
| 0 | Note Off | | 6 | Pitch Bend | | 12 | Clock |
| 1 | Note On | | 7 | System Exclusive | | 13 | Start |
| 2 | Key Pressure | | 8 | MIDI Time Code | | 14 | Continue |
| 3 | Program Change | | 9 | Song Pointer | | 15 | Stop |
| 4 | Control Change | | 10 | Song Select | | 16 | Active Sense |
| 5 | Channel Pressure | | 11 | Tune Request | | 17 | System Reset |

## Rules

1. **Both halves must be non-zero.** A channel mask with no message class does nothing (see the studio preset below).
2. A set bit = the message is **blocked** on that channel for that port (the manual: filters "block certain types of
   MIDI messages in a selected input or output from passing through").
3. Diff exports by array cell and bit; ignore all metadata (`Serial`, `Product`, `Firmware`, `Activated`).
4. The two arrays are written by the Filter page only; routing edits never touch them (all routing probes left them
   byte-identical).

## Worked example - the studio preset

`FSHLiveConfig.hxp` has `FilterChannels[28] = 0x70C0` (bits 6, 7, 12, 13, 14 -> channels 7, 8, 13, 14, 15) and
`FilterChannels[29] = 0x8000` (bit 15 -> channel 16), with `FilterStatus` zero on both. Index 28/29 are MIDI OUT 1
and MIDI OUT 2, so the preset carries **channel selections on the two DIN outputs with no message class ticked** -
configured, but filtering nothing. That matches the Filter-page screenshot, where no checkbox is ticked.

## Still unknown

- Indices **30-35** and the **36-71 bank**: never written; treated as unused padding.
- BLE in/out (12, 27) and the remaining host ports are implied by symmetry, not probed individually.
- The message-class names above are the app's page labels; the manual groups them as Messages / Common / Real-time.
