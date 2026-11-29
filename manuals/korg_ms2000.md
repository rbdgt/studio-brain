---
device_id: "korg_ms2000"
manufacturer: "Korg"
model: "MS2000"
manual_version: "Owner's Manual (English), covering MS2000 and MS2000R"
---

## 1. Architecture & Signal Flow

The MS2000 is a **4-voice analog-modelling synthesizer** in two forms: the **MS2000** keyboard (44 keys, no
aftertouch) and the **MS2000R** rack (five-space, no keyboard but a `KEYBOARD` key that turns `SELECT [1]-[16]`
into a mini keyboard). This unit is the **keyboard** version (owner-confirmed 2026-11-29).

**Program structure.** *"A synth program consists of timbres, effects, and an arpeggiator."* A program holds **two
timbres**; the voice mode (Single / Split / Dual) decides whether the second one is used. The spec page states it
plainly: *"Multi-timbral capability: maximum two timbres (for Split/Dual) 4 voices, 2 oscillators + noise
generator, EG x 2, LFO x 2, virtual patch x 4, MOD sequence (maximum 16 steps x 3)"*.

Each timbre is: `OSC1` + `OSC2` + `NOISE` -> `MIXER` -> `FILTER` (LPF/BPF/HPF with cutoff, resonance, EG1 intensity
and keyboard tracking) -> `AMP` (level, pan, EG2/gate switch), with two EGs, two LFOs, four **virtual patch**
slots (EG/LFO/velocity as sources) and a three-track **MOD SEQUENCE** per timbre.

**Programs and effects:** 128 programs (16 x 8 banks). Effects are a modulation effect (chorus/flanger,
ensemble, phaser), a delay (stereo, cross, L/R with tempo sync) and a two-band EQ.

**Vocoder programs** are the other program type: 4 voices, 1 oscillator + noise, a **16-band vocoder** with
per-band level and pan plus formant shift. `AUDIO IN 1` is the carrier and `AUDIO IN 2` (MIC/LINE switch) is the
modulator. In synth programs the same two jacks can be used as an oscillator 1 waveform source instead.

**Arpeggiator:** six types, range 1-4 octaves, tempo 20-300, gate 0-100 %, target Both/Timbre 1/Timbre 2,
key sync and resolution 1/24-1/4, swing -100...+100 %.

## 2. Physical I/O & Electrical Specs

Rear panel, with the manual's own section numbering. **The manual prints only "jack"/"connector" and impedance
figures - never a plug type**; the owner confirmed all of them are **1/4 inch**, with `PHONES` a 1/4 inch stereo
TRS (2026-11-29).

| Jack / connector | Manual's wording | Type |
| :--- | :--- | :--- |
| `OUTPUT L/MONO`, `R` | *"Connect these to your powered monitor speakers, stereo amp, mixer, or multitrack recorder. If you are playing in mono, make connections to the L/MONO jack."* | 1/4" (owner) |
| `AUDIO IN 1` | For synth programs an external synth/audio device; **as oscillator 1's waveform source**. For vocoder programs, the **carrier** input. | 1/4" (owner) |
| `AUDIO IN 2` | Synth: combines with AUDIO IN 1. Vocoder: **mic input / modulator**. A `[AUDIO IN 2 Level]` switch selects `MIC` or `LINE`. | 1/4" (owner) |
| `ASSIGNABLE SWITCH` | *"Connect a switch pedal here."* Function chosen on Global Page 6B. | 1/4" (owner) |
| `ASSIGNABLE PEDAL` | *"Connect a volume pedal (expression pedal) here."* Function chosen on Global Page 6A. | 1/4" (owner) |
| `MIDI IN` / `OUT` / `THRU` | A real **hardware THRU**: *"MIDI data received at MIDI IN is re-transmitted without change from this connector."* | DIN 5 |
| `DC 9V` | *"Connect the included AC adapter here."* A cable hook is provided. | barrel |
| `PHONES` | On the MS2000 this jack is on the **front panel**; the MS2000R has it on the rear. | 1/4" stereo TRS (owner) |

**Specification page (verbatim figures):** 4 voices; 44 keys, **no aftertouch**; 128 programs; `DC 9V, 8 W`;
adapter **included** (`AC adapter (DC9V)`); display *"16 character (8 x 5 pixel) x 2 line LCD module (with
backlight)"*; inputs `AUDIO IN 1` 39 kOhm, max -3.5 dBu; `AUDIO IN 2` LINE 39 kOhm / MIC 22 kOhm, max -33 dBu;
outputs `L/MONO, R` output impedance 1.1 kOhm (MONO: 550 Ohm), **maximum output level +6.5 dBu**; headphones
10 Ohm, 35 mW into 33 Ohm. Dimensions `MS2000: 737.8 (W) x 371.3 (D) x 147.7 (H) mm`, `MS2000R: 482.0 x 233.2 x
87.1 mm [five-space rack mount]`; weight `MS2000: 7.1 kg`, `MS2000R: 2.8 kg`.

**Power.** The manual prints `DC 9V, 8 W` and ships an AC adapter, but **no polarity**. Owner-confirmed
2026-11-29: **9 V DC, centre negative**. The current rating is not printed and was not read off the adapter, so
it is left unrecorded.

## 3. Sync, Clock & MIDI Routing Rules

**Two levels of addressing.** A **global MIDI channel** (Global Page 3A, `01...16`) carries program changes,
system exclusive and the performance data of any timbre set to follow it. Independently, **each timbre has its own
MIDI channel** (`LCD Edit Page 03B: VOICE > MIDI ch`), which can be `GLB` or a fixed number. That is what makes
Split/Dual genuinely two-part: if both timbre channels are set to the global channel the two layers answer
together, and if they are set to different numbers each answers on its own.

**Local control** (Page 3B) disconnects keyboard, wheels and panel from the tone generator: *"This setting prevents
notes from being sounded in duplicate when an external sequencer is connected and the performance data is echoed
back."*

**Clock** (Page 3C) - `Internal`, `External`, `Auto`:

| Value | Manual's meaning |
| :--- | :--- |
| `Internal` | *"The MS2000/MS2000R will be the master (the controlling device). A connected external MIDI device ... will synchronize to the sequence or arpeggiator."* |
| `External` | *"The MS2000/MS2000R will be the slave ... sequences and arpeggiator will synchronize to the MIDI clock from a connected external MIDI device."* |
| `Auto` | *"When MIDI clock data is input ... the MS2000/MS2000R will automatically operate with the External setting. Normally, it will operate with the Internal setting."* |

With `Tempo Sync` on for LFO1/LFO2, the LFO rate follows the same clock. `Auto` is the trap: the unit silently
switches from master to follower as soon as any clock appears on MIDI IN.

**MIDI filtering** (Page 4) is a four-way gate: `ProgChg`, `CtrlChg`, `P.Bend`, `SystemEx`, each `DIS` or `ENA`,
controlling transmission **and** reception together.

**Virtual-patch MIDI sources** (Page 3D/3E): `MIDI1` and `MIDI2` each select what feeds those modulation slots -
pitch bend or a control change (`P.Bend...CC#95`). Factory values: `MIDI1 = P.Bend`, `MIDI2 = CC#01`.

**Bulk dump** (Page 3F) transmits `1PROG` (291 bytes, under a second), `PROG` (37,157 bytes, ~15 s), `GLOBAL`
(227 bytes, under a second) or `ALL` (37,383 bytes, ~15 s) on the global channel; receiving requires
`MIDI FILTER > SystemEx = ENA`.

## 4. MIDI CC & NRPN Reference Table

**This manual prints no machine-readable CC table, and no NRPN at all.** The control-change system has two halves:

1. **Fixed, documented numbers** - the pedal and wheel functions the manual names explicitly:

| Function | CC number | Source |
| :--- | ---: | :--- |
| Modulation | 1 | Page 3E factory `MIDI2 = CC#01` |
| Breath | 2 | Page 6A `BreathC` |
| Foot Pedal | 4 | Page 6A `FootPdl` |
| Volume | 7 | Page 6A `Volume` |
| Panpot | 10 | Page 6A `Panpot` |
| Expression | 11 | Page 6A `Exp Pdl` |

2. **A fully assignable map** - `Global Page 5: CTRL CHANGE` lets a MIDI control change number be assigned to
   each front panel knob, range `[OFF, CC#00...CC#95]`, with an `*` shown when a number is used twice. The
   **factory** assignments are printed on the MIDI implementation chart, which exists only as an **image**: the
   extraction produced no text for it, so no factory CC number is claimed here beyond the six above.

**No NRPN/RPN is documented anywhere** in this manual.

## 5. MIDI Implementation Matrix

The manual's `MIDI Implementation Chart` (page 77) **did not extract any text** - it is a scanned table. Nothing
below claims a per-message O/X mark; every row is a statement from the body text, with its section.

| Message | Receive | Transmit | Source |
| :--- | :--- | :--- | :--- |
| Note On/Off | yes | yes | "About MIDI": performance data on the timbre/global channel |
| Velocity | yes | yes | keyboard; velocity is a virtual-patch source |
| Aftertouch (channel) | yes (as a modulation source) | yes, when the pedal is set to `A.Touch` | Page 3D/E, Page 6A |
| Pitch bend | yes | yes (PITCH BEND wheel) | body text |
| Control Change | yes when `CtrlChg = ENA` | yes when `CtrlChg = ENA` | Page 4B |
| Program Change | yes when `ProgChg = ENA` | yes when `ProgChg = ENA` | Page 4A |
| MIDI Clock | yes in `External`/`Auto` | yes in `Internal` | Page 3C |
| SysEx (program/global dump) | yes when `SystemEx = ENA` | yes (`MIDI Dump`) | Page 3F/4D |
| Local On/Off | yes | n/a | Page 3B |
| MIDI THRU | hardware jack | - | rear panel |
| Start / Stop / Song Position | not documented | not documented | - |

## 6. Global Settings & Key Button Combos

Global mode pages, as documented (ranges verbatim). This is the machine-level state a rig may have to set.

| Page | Setting | Options as printed | Notes |
| :--- | :--- | :--- | :--- |
| 2A | MemoryProtect | ON / OFF | OFF allows writing to internal memory |
| 2B | PageMemory | ON / OFF | Remembers the last page you were on |
| 2C | PageJump | ON / OFF | Panel knobs jump the LCD to that parameter |
| 3A | MIDI Ch | `01...16` | The global channel (PC, SysEx, GLB timbres) |
| 3B | Local | ON / OFF | OFF disconnects keyboard/wheels from the engine |
| 3C | Clock | Internal / External / Auto | See §3 |
| 3D | MIDI1 | `P.Bend...CC#95` | Virtual-patch source; factory **P.Bend** |
| 3E | MIDI2 | `P.Bend...CC#95` | Virtual-patch source; factory **CC#01** |
| 3F | MIDI Dump | 1PROG / PROG / GLOBAL / ALL | Sizes and times in §3 |
| 4A | ProgChg | DIS / ENA | Transmit **and** receive |
| 4B | CtrlChg | DIS / ENA | Transmit **and** receive |
| 4C | P.Bend | DIS / ENA | Transmit **and** receive |
| 4D | SystemEx | DIS / ENA | Needed to receive a dump |
| 5A | Ctrl Change | knob + `OFF`, `CC#00...CC#95` | Per-knob CC assignment; `*` marks a duplicate |
| 6A | A.Pedal | Volume / Exp Pdl / Panpot / A.Touch / BreathC / FootPdl | Factory **Exp Pdl** |
| 6B | A.SwFunc | Damper / Prog +/- / Oct +/- / Portmnt / Arpegio | Factory **Damper** |
| 6C | A.Switch | `-` / `+` | Switch polarity; `-` for a Korg PS-1 or none |
| 6D | A.SwMode | UnLatch / Latch | Factory **UnLatch** |

**Not modelled in the class, and why:** `MIDI1`/`MIDI2` offer `P.Bend` plus *any* number from CC#00 to CC#95 - an
open range the setting schema cannot enumerate without inventing values, so the pair is described here and in the
class's quirks instead. `PageMemory`, `PageJump`, `Preload`, `Mst.Tune` and the dump sizes are editing/utility
functions, not rig state.

**Front-panel gestures worth knowing** (Basic Guide): `[GLOBAL]` enters Global mode; `[+/YES]` / `[-/NO]` and the
dial set values; `[WRITE]` stores a program; the arpeggiator has `[ON/OFF]`, `[LATCH]` and its own `TEMPO`. The
MS2000R turns `SELECT [1]-[16]` into a mini MIDI keyboard with the `[KEYBOARD]` key.

## 7. Complete Manual Reference

**Source.** `Y:\Gear_Synth_Korg_MS2000\MS2000_R_OM_E.pdf` (4.08 MB), ingested with
`python tools/ingest_manual.py` (**text layer present, no OCR**) to `manuals/raw/MS2000_R_OM_E.md` (7,162 lines).
`KORG_MS2000_SERVICE_MANUAL.pdf` sits in the same folder and was **not needed**: the owner's manual carries a full
specification page.

**Chapter map:** Basic Guide (front/rear panel, connections, playing, editing, global parameters) - Parameter Guide
(every program parameter by page, then Global Pages 1-6, then MIDI) - Appendices (specifications, MIDI
implementation chart, index).

**Oddities and gaps, recorded rather than smoothed over:**

1. The PDF is named `MS2000_R_OM_E` but the text covers **both** instruments throughout ("MS2000/MS2000R"), with
   per-model dimensions, weights and the `PHONES` jack location. The class models the **keyboard** version, which is
   what the owner has.
2. **No plug type is printed anywhere** - only "jack"/"connector" plus impedance figures. The 1/4 inch types (and
   the 1/4 inch stereo TRS on `PHONES`) are **owner-confirmed 2026-11-29**.
3. **No supply polarity** is printed; **9 V DC centre negative** is owner-confirmed the same day. The adapter's
   current rating is unrecorded.
4. The **MIDI implementation chart page is an image** and produced no text, so no per-number CC default and no O/X
   marks are claimed. The six fixed CCs in §4 are the ones the body text names.
5. The service manual in the same folder remains unused: nothing in the class depends on a schematic.
