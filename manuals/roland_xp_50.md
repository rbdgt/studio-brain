---
device_id: "roland_xp_50"
manufacturer: "Roland"
model: "XP-50"
manual_version: "Owner's Manual with Quick Start, combined PDF (186 pp, image-only scan); MIDI implementation version 1.00, dated Dec. 15 1994"
---

## 1. Architecture & Signal Flow

The XP-50 is a **61-key music workstation**: a PCM synthesizer sound source that is *"upwardly-compatible with the
JV-1080"* (the manual's own wording) plus a built-in sequencer and a 3.5-inch floppy drive. The specification page
prints `XP-50: Music Workstation (Conforms to General MIDI System Level 1)`, `Sound Generator: PCM Synthesis`,
`Parts: 16 (Part 10 is Rhythm Part)` and `Maximum Polyphony: 64 Voices`.

**Three sections.** Chapter 1 divides the instrument into **controllers** (keyboard, front-panel sliders and the pedals
on the rear panel), the **sound source** (what produces sound, driven by the controllers, the sequencer or incoming
MIDI messages) and the **sequencer** (records controller operations as MIDI messages and can transmit them from
MIDI OUT).

**A Tone** is the smallest unit of sound and is built from `WG` (wave generator: waveform + pitch), `TVF` (filter),
`TVA` (amplifier, volume and stereo position), `ENV` (separate envelopes for WG, TVF and TVA) and `LFO` (cyclic
modulation; to the WG gives vibrato, to the TVA gives tremolo).

**A Patch** is what you play: *"One Patch is created by combining up to 4 Tones"*, and how the four Tones combine is
the `Structure` parameter - **ten Structures** (Type 1-10, applied to the pairs Tone 1+2 and Tone 3+4), including the
Ring Modulator and the Booster (`Booster` gain +6 / +12 / +18 dB for Types 3 and 4). A **Rhythm Set** is a collection
of percussion Rhythm Tones spread across the keyboard, one instrument per key.

**A Part** is a Patch or a Rhythm Set inside the multitimbral sound source: *"Each of the XP-50's 16 Parts can be
controlled independently, and a Patch can be selected for each Part except Part 10. Part 10 is the drum Part, and has
a Rhythm Set assigned to it."* A **Performance** is the 16-Part membership list - which Patch or Rhythm Set each Part
plays, at which level, on which channel.

**Modes.** The mode buttons select how the sound source and the display behave:

| Mode | What it does |
| :--- | :--- |
| **Patch** (`[PATCH]`) | One Patch played from the keyboard, or from an external MIDI device on the Patch receive channel. |
| **Performance** (`[PERFORM]`) | The 16-Part multitimbral sound source; to select a Part while in Performance mode, hold `[PERFORM]` and press `[PATCH]`. |
| **Rhythm Set** (`[RHYTHM]`) | Plays and edits a Rhythm Set from the keyboard; the unit is still a multitimbral sound source, so *the effect settings of the currently selected Performance apply*. |
| **GM** (`[SHIFT]` + `[PERFORM]`) | GM-compatible sound source for playing GM song data. |
| **Sequencer / Microscope / Chain Play** | Record, play back or edit the song; Microscope edits individual events; Chain plays a list of songs. |
| **System** (`[SYSTEM]`) | Settings that affect the whole instrument - display contrast and how MIDI messages are received; some are per mode (pressing `[SYSTEM]` while in Patch, Performance or GM mode opens that mode's first MIDI display). |
| **Utility** (`[DISK/UTILITY]`) | Write, copy, initialise, bulk dump, disk operations and restoring the factory preset. |

**Effects.** Three systems: **EFX** (`40 sets`), **Reverb** (`1 set (8 types)`) and **Chorus** (`1 set`).
In **Patch mode** EFX, Chorus and Reverb are set per Patch and apply to all Tones in it; the Chorus Send amount and
the Reverb Send Level of the Patch decide the effect depth. In **Performance mode** *"the Reverb and Chorus settings
of the Patch assigned to each Part will be ignored; the Reverb and Chorus settings of the Performance will be used"* -
which is why the same Patch sounds different in the two modes. A Rhythm Set has no EFX, Chorus or Reverb settings of
its own, so the Performance's settings always apply, and Part 10 cannot be chosen as the `EFX Source`.

**Output path.** One stereo pair plus headphones: **OUTPUT L (MONO)** and **OUTPUT R**, and a stereo **PHONES** jack.
Where a Tone or Part leaves is the `Output Assign` parameter - `MIX` or `EFX` in Patch mode, `MIX` / `EFX` / `PATCH`
on a Part - and after EFX the destination is set by `EFX OUT` (`Mix Out`, `Chorus`, `Reverb`). There are **no
individual assignable outputs**; the JV-1080's OUTPUT 1/2 pairs do not exist on the XP-50.

```
Tones 1-4 (Patch) --+-- EFX (40 sets) -- EFX OUT (Mix / Chorus / Reverb) --+-- OUTPUT L (MONO) / R
                    |                                                      +-- PHONES (stereo)
  16 Parts ---------+-- Chorus / Reverb sends -----------------------------+
 (Performance / GM)
```

**Memory.** Three kinds: **temporary** (what you are editing; lost at power-off unless written), **rewritable**
(system memory, which survives power-off, and user memory: 128 Patches, 32 Performances, 2 Rhythm Sets) and
**non-rewritable preset** memory (512 Patches, 64 Performances, 8 Rhythm Sets). **Four Wave Expansion Board slots
(A-D)** take SR-JV80 boards; a Patch that uses board waves only plays correctly with that board installed, because
Patches store wave *references*, not wave data. A disk (2DD/2HD) holds song, SMF, chain and data files.

**Sequencer.** One song in internal memory (approx. 20,000 notes, 9,998 measures) in **16 Phrase tracks** (each
holding 16 MIDI channels), one **Tempo track**, one **Beat track** and one **Pattern track** (up to 100 patterns).
Realtime and step recording; Grid, Shuffle and Groove quantize.


## 2. Physical I/O & Electrical Specs

Rear panel, as printed in the panel description and the specification page:

| Connector (manual's own words) | Notes the manual gives |
| :--- | :--- |
| `OUTPUT R` / `OUTPUT L (MONO)` | *"These jacks output the audio signal to your mixer/amp system. For mono output, use the L output jack."* |
| `PHONES` | *"Make sure that your headphones have an impedance of 8-150 ohms."* |
| `PEDAL 1` / `PEDAL 2` | *"Separately sold pedal switches or expression pedals can be connected to these jacks"* - either type fits either jack. |
| `HOLD PEDAL` | *"A separately sold pedal switch can be connected to this jack to function as a hold pedal."* |
| `MIDI IN` / `MIDI OUT` / `MIDI THRU` | `MIDI connectors (IN, OUT, THRU)` on the specification page; the rear-panel illustration labels the three jacks `THRU`, `OUT`, `IN`. |
| `AC inlet` | *"Connect the included power cable to this inlet."* For **117 V models the AC cable is permanently attached** (`Power Cable - not included with XP-50 designed for 117 V power supply`). |

Front and side: the **master volume slider** *"adjusts the overall volume that is output from the rear panel OUTPUT
jacks and PHONES jack"*, two assignable sliders `C1`/`C2`, a pitch bend / modulation lever, the 40 x 2 backlit LCD,
and the 3.5-inch 2DD/2HD floppy drive.

**Specifications (specification page, verbatim figures):**

| Item | Value |
| :--- | :--- |
| Sound generator | `PCM Synthesis` |
| Parts | `16 (Part 10 is Rhythm Part)` |
| Maximum polyphony | `64 Voices` |
| Effects | `EFX: 40 sets`, `Reverb: 1 set (8 types)`, `Chorus: 1 set` |
| Preset memory | `Patches: 512`, `Performances: 64`, `Rhythm Sets: 8` |
| User memory | `Patches: 128`, `Performances: 32`, `Rhythm Sets: 2` |
| Wave Expansion Boards | `Max. 4 Boards (A to D)` |
| Sequencer tracks | `Phrase Tracks (16 MIDI channels per track): 16`, `Pattern Tracks (16 MIDI channels per track): 1`, `Tempo Tracks: 1`, `Beat Tracks: 1` |
| Internal memory | `Songs: 1`, `Note Capacity: approx. 20,000 notes`, `Song Length: 9998 measures` |
| Disk | `3.5 inch Micro Floppy Disk (2DD/2HD)`, `Disk Format: 720 K bytes (2DD), 1.44 M bytes (2HD)`, `Note Storage: approx. 90,000 notes (2DD), approx. 180,000 notes (2HD)`, `Files: max. 99` |
| Resolution | `96 ticks per quarter note` |
| Recording methods | `Realtime, Step` |
| Tempo | `20 to 250`; `5 to 500 (with the Tempo Track)` |
| Time signatures | `1 to 32/16, 1 to 32/8, 1 to 32/4, 1 to 32/2` |
| Keyboard | `61 keys (with velocity and channel aftertouch)` |
| Display | `40 characters, 2 lines (backlit LCD)` |
| Power supply | `AC 117 V, AC 230 V, or AC 240 V` |
| Power consumption | `21 W` |
| Dimensions | `1023 (W) x 348 (D) x 97 (H) mm`, `40-5/16 (W) x 13-3/4 (D) x 3-7/8 (H) inches` |
| Weight | `9.3 kg`, `20 lbs 9 oz` |
| Accessories | `Owner's Manual`, `Quick Start`, `Demo Disk`, `Power Cable` (not included with the 117 V version) |
| Options | `Wave Expansion Boards: SR-JV80 series` |

**No plug type is printed anywhere in this manual.** The connector list says only *"Mix Output jacks (stereo)"*,
*"Headphone jack (stereo)"*, *"Pedal Hold jack"*, *"Pedal jacks (1, 2)"* and *"MIDI connectors (IN, OUT, THRU)"*, and
the rear-panel chapter says *"inlet"* without naming an IEC type - so the 1/4-inch audio/pedal jacks and the inlet

## 3. Sync, Clock & MIDI Routing Rules

**Two different clock worlds, and they do not meet.** The XP-50's **sequencer** has a sync mode
(`SYSTEM > SEQUENCER > SEQ MODE`), and the **effect tempo** (delay times, LFO rates that accept a note value) has its
own clock source per Patch or per Performance. Only the sequencer's sync mode puts MIDI clock on the wire.

**Sequencer sync (`SYSTEM > SEQUENCER > SEQ MODE`)**

| Parameter | Range | What the manual says |
| :--- | :--- | :--- |
| `SyncMode` | `INTERNAL` / `SLAVE` / `REMOTE` | `INTERNAL`: *"The internal sequencer will operate using the internal tempo clock, and will also transmit MIDI clock messages"* - incoming clock is ignored. `SLAVE`: *"The internal sequencer will synchronize to external MIDI clock messages. The internal sequencer will not operate when external MIDI clock messages are not being received."* `REMOTE`: start/stop may be controlled from outside without the sequencer locking to incoming clock. |
| `SyncOut` | OFF / ON | *"If you want synchronization-related MIDI messages (Timing Clock, Start, Continue, Stop) to be transmitted, turn this ON."* |
| `Thru` | OFF / ON | **Soft Thru**: *"re-transmits all messages received at the MIDI IN connector from the MIDI OUT connector without modifying them in any way. Normally you will leave this OFF."* |

- **A Song Position Pointer message moves the song.** *"When a Song Position Pointer message is received from an
  external sequencer, the current position of the song in internal memory will change accordingly."*
- **During Chain Play the sync messages are not received**: *"Continue, Song Position Pointer, Song Select and
  Timing Clock"* are dropped while a Chain is playing.
- **MIDI THRU is a hardware jack** (the specification page lists `MIDI connectors (IN, OUT, THRU)`), so the unit
  forwards whatever arrives at MIDI IN whether or not anything is configured; `Thru` on the SEQ MODE display is the
  *additional* soft-thru on MIDI OUT. The two are independent paths.

**Effect tempo clock (Patch / Performance)**

| Parameter | Range | What the manual says |
| :--- | :--- | :--- |
| `PATCH CLOCK > Source` (`PATCH: COMMON`) | `PATCH` / `SEQUENCER` | `PATCH` = the Patch's own `Tempo` (`20-250`); `SEQUENCER` = use the sequencer's tempo clock. |
| `PERFORM CLOCK > Source` (`PERFORM: COMMON`) | `PERFORM` / `SEQUENCER` | `PERFORM` = the Performance's own `Tempo` (`20-250`); `SEQUENCER` = follow the sequencer. |

There is **no MIDI-clock option in either menu**: a Patch or Performance either uses its own stored tempo or the
sequencer's. A MIDI clock arriving from another device therefore drives the XP-50's sequencer (in `SLAVE` mode), and
only through the sequencer does it reach tempo-synced effect parameters - Patch and Performance modes never follow an
external clock directly.

type are **owner-confirmed**, never inferred here. No output level (dBu/dBV) figure is printed either.


**Channel layers.**

- **Patch mode** has one receive channel and one transmit channel: `Rx-Ch` and `Tx-Ch` (`SYSTEM > MIDI > PATCH MIDI`),
  both `1-16`; `Tx-Ch` can be set to match the receive channel.
- **Performance and GM mode** address **16 Parts**. Each Part has `Channel` (1-16), an `Rx` receive switch and a `Tx`
  transmit switch (`PERFORM: MIDI: MIDI`), and a per-Part `Local` switch that decides whether the keyboard/controllers
  reach *that* Part while its MIDI still goes out of MIDI OUT.
- **`Control Channel`** (`SYSTEM > MIDI > PERFORM MIDI`, 1-16 or OFF) is *"the receive channel used for selecting
  Performances via MIDI (Program Change and Bank Select messages)"*. It is **not** a Part channel, and the manual
  states the collision rule: *"If you set this to the same channel as the receive channel of a Part, Performance
  selection will take priority and it will not be possible to select Patches on that Part via MIDI."*
- **`Local`** (`SYSTEM > MIDI > PATCH MIDI`, `PERFORM MIDI` or `GM MODE MIDI`) decides whether the controller section
  is connected to the internal sound source at all; the per-Part `Local` narrows that to one Part.
- **`Remote`** (remote keyboard switch) lets an external MIDI keyboard play the XP-50 on the *external* keyboard's
  transmit channel.

**System MIDI switches.** Reception and transmission are gated separately:

| Display | Parameter | Range |
| :--- | :--- | :--- |
| `RECEIVE MIDI` | `Program Change` (receive program change switch) | OFF / ON |
| `RECEIVE MIDI` | `Bank Select` (receive bank select switch) | OFF / ON |
| `TRANSMIT MIDI` | `Program` (transmit program change switch) | OFF / ON |
| `TRANSMIT MIDI` | `Bank Sel` (transmit bank select switch) | OFF / ON |
| `TRANSMIT MIDI` | `Active Sensing` (transmit active sensing switch) | OFF / ON |

A Part's own `Program Change` receive switch is ignored unless the system `Program Change` switch is also ON.

**System Exclusive.** `SYS-EXC MIDI`: `Unit#` (the device ID) is `17-32` - note the range, not 1-32 - with `Rx.Exc`
(receive exclusive), `Tx Edit` (transmit a SysEx message for each parameter change while editing) and `Rx.GM`
(receive GM-related exclusive messages). Because `Rx.GM` is a reception switch, an incoming **GM System On** message
can put the unit into GM mode by itself; `GM System Off` puts it back out.

**Bank Select groups.** A Performance can transmit Bank Select and Program Change for the Patch/Rhythm Set of each
Part when the Performance is selected: `PERFORM: MIDI: TRANSMIT > Bank Select Group` is `PATCH` (transmit nothing) or
`BS1`-`BS7`, and `SYSTEM > MIDI > BANK SEL GROUP` gives each of the seven groups its own `Switch`, `MSB` (`0-127`)
and `LSB` (`0-127`). Parts whose `Tx` switch is OFF are skipped.

**Selecting sounds from outside** (Chapter 11's tables): Bank Select MSB/LSB plus Program Change pick a Patch group -
`User`, `Preset A`, `Preset B`, `Preset C`, `Preset D (GM)` and the four Wave Expansion boards (`XP-A`-`XP-D`,
programs 1-128 and 129-256). *"If the XP-50 receives only Program Change messages without receiving Bank Select
messages, it will select sounds only from the currently selected group"*, and the manual's worked example is
`Controller 0 = 81`, `Controller 32 = 0`, `Program 9` for PR-B number 10.


## 4. MIDI CC & NRPN Reference Table

Two sources agree here: the "Data reception (sound source section)" chapter of the MIDI implementation lists each
controller number with its function and effect depth, and the implementation chart prints the same numbers. The
numbers and names below are what both print; the per-number `O`/`X` glyphs on the chart are **not** reliable in this
scan (see the caveat at the end of this section).

| CC# | Parameter (manual's wording) | What the manual says it does |
| :--- | :--- | :--- |
| 0, 32 | `Bank select` | Selects the bank of the Patch or Rhythm Set to be selected; see section 3 for the group table. |
| 1 | `Modulation` | `vv = Modulation depth`, `00H-7FH (0-127)`. |
| 2 | `Breath type` | Breath controller depth. |
| 4 | `Foot type` | Foot controller depth. |
| 5 | `Portamento Time` | Portamento time. |
| 6, 38 | `Data Entry` | Changes the parameter addressed by the selected RPN. |
| 7 | `Volume` | Channel volume; the Part's `Volume` receive switch can refuse it. |
| 8 | `Balance` | Channel balance. |
| 10 | `Panpot` | Stereo position; `L64` is full left, `0` center, `R63` full right. Ignored when the Part's `Pan` receive switch is OFF. |
| 11 | `Expression` | *"If the Volume parameter (SYSTEM: CONTROL: CONTROL SOURCE) is set to VOLUME & EXPRESSION, the volume of the channel of the received message will be adjusted."* |
| 64 | `Hold` (Hold 1 / damper) | *"Not received when the Hold-1 (damper) is OFF."* |
| 65 | `Portamento` | `0-63 = OFF`, `64-127 = ON`. |
| 66 | `Sostenuto` | - |
| 67 | `Soft` | - |
| 69 | `Hold 2` | - |
| 84 | `Portamento Control` | *"The Note On message received immediately after will be played legato."* |
| 91 | `Effect 1 (Reverb Send Level)` | Reverb send level; *"Not received in Patch mode."* |
| 93 | `Effect 3 (Chorus Send Level)` | Chorus send level; *"Not received in Patch mode."* |
| 98, 99 | `NRPN LSB, MSB` (chart wording) | Listed on the chart, but the reception chapter documents **no NRPN** - only RPN. See the caveat. |
| 100, 101 | `RPN LSB, MSB` | Selects the RPN that `Data Entry` (6/38) then changes. |
| 7-31, 64-95 | `CC1` / `CC2` (General purpose controller) | The chart's assignable range: `SYS-CTRL SOURCE` (`SYSTEM: CONTROL`) can bind a system controller to one of these numbers, and a Patch or Performance `Control Source` may then refer to `SYS-CTRL1` / `SYS-CTRL2`. |

**RPNs the unit receives:**

| RPN MSB LSB | Parameter | Note |
| :--- | :--- | :--- |
| `00 00` | Pitch Bend Sensitivity | Semitone steps; the Patch's `Bend Range` parameter is changed with it. |
| `01 00` | Fine Tuning | Master Fine Tuning; in Patch mode the Patch's own Tune changes. |
| `02 00` | Coarse Tuning | Master Coarse Tuning; applied in Performance mode. |
| `7F 7F` | RPN null | Ignored. |

**Channel Mode messages** (received, each listed with its own heading in the implementation chapter):

| CC# | Message |
| :--- | :--- |
| 120 | `All Sound Off` |
| 121 | `Reset All Controllers` - resets pitch bend (`center`), channel pressure, breath, expression, hold, sostenuto, soft and hold 2; *"previously set data will not change"*. |
| 123 | `All Notes Off` |
| 124 | `Omni Off` |
| 125 | `Omni On` |
| 126 | `Mono` |
| 127 | `Poly` - relates to the Patch's `Assign` parameter (`PATCH: CONTROL: KEY MODE & BENDER`, `POLY`/`SOLO`). |

**Reading caveat (recorded, not hidden).** The implementation chart is a printed table inside an image-only page; it
was read twice (once through the Docling OCR pass, once by EasyOCR at 4x on the rendered page) and the two readings
agree on the *numbers* and *names* above but not on every `O`/`X` mark - the transposed `MIDI Implementation` tables
are the most damaged part of this manual. What is quoted here is therefore the reception chapter's own prose plus the
controller names the chart prints; a per-number `O`/`X` claim is made only where the chapter states the behaviour

## 5. MIDI Implementation Matrix

The manual prints **two** charts: `MUSIC WORKSTATION (Sound Source Section)` and
`MUSIC WORKSTATION (Sequencer Section)`, both `Model XP-50`, `Version 1.00`, dated `Dec. 15, 1994`. That split is a
fact worth keeping: the **sound source section recognizes** (it is the synth), while the **sequencer section plus the
controller section transmits** what is played on the keyboard or recorded in a song. The sound source itself puts
nothing on MIDI OUT except System Exclusive (via `Tx Edit`) and Active Sensing (via the transmit switch).

**Sound source section** (`O` = yes, `X` = no, as printed):

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic Channel - Default | X | 1 - 16 | Memorized |
| Basic Channel - Changed | X | 1 - 16 | - |
| Mode - Default | X | Mode 3 | - |
| Mode - Messages Altered | X | Mode 3, 4 (M=1) | `*2` |
| Note Number | X | 0 - 127 | - |
| Velocity - Note ON / Note OFF | X | O | - |
| After Touch - Key's / Ch's | X | O | - |
| Pitch Bend | X | O | - |
| Control Change | X | O | See section 4 |
| Program Change | X | O 0 - 127 | Program No. 1 - 128 |
| System Exclusive | O | O | `Tx Edit` sends parameter changes |
| System Common - Song Pos / Song Sel / Tune | X | `*3` / X / X | - |
| System Real Time - Clock / Commands | X | `*3` / `*4` | - |
| Aux - All Sound Off (120) | X | O | - |
| Aux - Reset All Controllers (121) | X | O | - |
| Aux - Local ON/OFF (122) | X | O | Local is a menu switch, see section 3 |
| Aux - All Notes Off (123-127) | X | O | - |
| Aux - Active Sense | O | O | Transmit switch `Active Sensing` |
| Aux - System Reset | X | X | - |

**Sequencer section** (`O` = yes, `X` = no, as printed):

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic Channel - Default | All channel | All channel / 1 - 16 | *"There is no specific basic channel"* |
| Basic Channel - Changed | X | 1 - 16 | - |
| Mode - Default | Mode 3 OMNI OFF, POLY | Mode 3 | OMNI OFF and POLY ON are transmitted on all channels upon power-up (`*2`) |
| Mode - Messages Altered | X | `*6` | Mode Messages (123-127) are recorded and transmitted, after all currently sounding notes are turned off; the All Notes message itself is not recorded or transmitted |
| Note Number | 0 - 127 | 0 - 127 | - |
| Velocity - Note ON / Note OFF | O | O | - |
| After Touch - Ch's / Key's | O | O | The keyboard sends channel pressure only: *"the XP-50's keyboard is not able to transmit Polyphonic Key Pressure messages"* |
| Pitch Bend | O | O | - |
| Control Change | O | O | `*7` - transmitted/received by the sound source section; the sequencer section uses them for error control if reception is interrupted |
| Program Change | O 0 - 127 | O 0 - 127 | Program No. 1 - 128 |
| System Exclusive | O | O | `*1`, `*5` |
| System Common - Song Pos / Song Sel / Tune | O | `*3` / X / X | Song Position Pointer moves the song (section 3) |
| System Real Time - Clock / Commands | O | `*3` / `*4` | Clock out only with `SyncOut` ON; recognized in `SLAVE` / `REMOTE` |
| Aux - All Sound Off (120) | O | O | - |
| Aux - Reset All Controllers (121) | O | O | - |
| Aux - Local ON/OFF (122) | X | O | - |
| Aux - All Notes Off (123-127) | O | O | `*6` |
| Aux - Active Sense | O | O | - |
| Aux - System Reset | X | X | - |

Footnotes as printed (the numbering is the manual's own, split across the two charts):
`*1` O X is selectable. `*2` Recognized as M-1 even if M+1 / OMNI OFF and POLY ON are transmitted on all channels upon
power-up. `*3` Recognized when the Sync Mode parameter (`SYSTEM: SEQUENCER: SEQ MODE`) is set to SLAVE or REMOTE.
`*4` Recognized when the Sync Mode parameter is set to SLAVE. `*5` Not stored/transmitted when received, but can be
created and transmitted using Microscope. `*6` Mode Messages (123-127) are recorded and transmitted, after all
currently sounding notes are turned off; the All Note message itself is not recorded or transmitted, but it can be
created in Microscope and transmitted. `*7` Transmitted/received by the sound source section; the sequencer section
uses them for error control if reception is interrupted.

Legend as printed: `O : Yes`, `X : No`, `Mode 1 : OMNI ON, POLY`, `Mode 2 : OMNI ON, MONO`,
`Mode 3 : OMNI OFF, POLY`, `Mode 4 : OMNI OFF, MONO`.

**Reading caveat.** Both charts are pictures inside image-only pages. Every function row, number and footnote above
was read twice (Docling OCR, then EasyOCR at 4x on the rendered page) and the two readings agree on rows, numbers and
footnotes; the **individual `O`/`X` glyphs are the least reliable part**, so a mark is only asserted here where the
implementation chapter's own prose confirms the behaviour (SysEx reception and `Tx Edit`, clock in `SLAVE`/`REMOTE`,
Song Position Pointer, all sound off / all notes off, active sensing). Where the glyph could not be confirmed the
cell is left as printed on the chart rather than guessed.

(for example CC 91/93 "not received in Patch mode"). For the same reason the chart's `NRPN LSB, MSB` row is recorded

## 6. Global Settings & Key Button Combos

`[SYSTEM]` opens the system parameters; which display appears first depends on the mode you were in when you pressed
it (Patch, Performance or GM), because `PERFORM MIDI`, `PATCH MIDI` and `GM MODE MIDI` are separate pages. The ranges
below are quoted from the parameter list; **the manual prints no factory value for any of them**, so none is recorded
as a default.

**`SYSTEM SETUP`**

| Parameter | Value |
| :--- | :--- |
| `Patch Remain` | OFF / ON - keeps the previous sound audible while another Patch or Rhythm Set is selected. |
| `Power Up Mode` | `LAST-SET` / `DEFAULT` |

**`CONTRAST`**: `LCD Contrast`.

**`CONTROL`**

| Display | Parameter | Value |
| :--- | :--- | :--- |
| `KEYBOARD` | `Transpose` (switch) | OFF / ON |
| `KEYBOARD` | `Transpose` (value) | semitone steps, down 5 to up 6 |
| `KEYBOARD` | `Sens` | keyboard sensitivity |
| `KEYBOARD` | `Vel` | keyboard velocity: `REAL` or `1-127` |
| `KEYBOARD` | Aftertouch sens | `0-100` |
| `PEDAL 1/2 ASSIGN` | `Assign` | what the pedal does, e.g. `102: TAP-TEMPO` |
| `PEDAL 1/2 ASSIGN` | `Output` | `OFF` / `INT` / `MIDI` / `BOTH` |
| `PEDAL 1/2 ASSIGN` | `Polarity` | `STANDARD` / `REVERSE` |
| `C1`/`C2` slider | `Assign` | what the slider controls |
| `C1`/`C2` slider | `Output` | `OFF` / `INT` / `MIDI` / `BOTH` |
| `HOLD PEDAL` | (assign) | `OFF` / `INT` / `MIDI` / `BOTH` |
| `HOLD PEDAL` | `Polarity` | `STANDARD` / `REVERSE` |
| `SYS-CTRL ASSIGN` | `Control 1` / `Control 2` | which MIDI message is `SYS-CTRL1` / `SYS-CTRL2` |
| `CONTROL SOURCE` | `Hold` | `SOST` / `SOFT` / `HOLD-2` |
| `CONTROL SOURCE` | `Peak` | pedal message that holds the highest value |
| `CONTROL SOURCE` | `Volume` | `VOLUME` or `VOLUME & EXPRESSION` |
| `CONTROL SOURCE` | `Aftertouch` | `CHANNEL` / `POLY` / `CH&POLY` - and the keyboard sends channel pressure only |

**`MIDI`** - `PERFORM MIDI`: `Control Channel` (`1-16` / OFF), `Local`, `Remote`;
`PATCH MIDI`: `Rx-Ch` (`1-16`), `Tx-Ch` (`1-16`), `Local`, `Remote`; `GM MODE MIDI`: `Local`;
`RECEIVE MIDI`: `Program Change`, `Bank Select` (both OFF/ON); `TRANSMIT MIDI`: `Program`, `Bank Sel`,
`Active Sensing` (all OFF/ON); `SYS-EXC MIDI`: `Unit#` (`17-32`), `Rx.Exc`, `Tx Edit`, `Rx.GM` (all OFF/ON except
`Unit#`); `BANK SEL GROUP`: `Number` (`1-7`), `Switch` (OFF/ON), `MSB` (`0-127`), `LSB` (`0-127`).

**`SEQUENCER`** - `SEQ MODE`: `SyncMode` (`INTERNAL` / `SLAVE` / `REMOTE`), `SyncOut` (OFF/ON), `Thru` (OFF/ON, soft
thru), metronome mode and metronome level (`0-7`); `SEQ REC SWITCH` (`ALL` plus per-type filters: `PArt`,
`C.C`, program change, channel aftertouch, `Bend`, `Exc`, each OFF/ON); `MICROSCOPE`: `Auto Calculate Check Sum`
(OFF/ON).

**`TUNE`** - `Master` (master tune), `Shift Key`, `Scale Tune` switch (OFF/ON), `PATCH SCALE` (`-63` to `+63` cents
per note), `KEY SCALE` (per key C-B).
**`PGM CHNG`** - `TRANSMIT PC`: `Channel`, `PC#` (`1-128`), `Bnk-MSB` (`0-127`), `Bnk-LSB` (`0-127`) - lets a front-panel
selection transmit a program change to another device.

**Performance parameters that decide how a rig behaves** (`PERFORM: COMMON`): `PERFORM CLOCK` (`Source`, `Tempo`
`20-250`), **`Key Mode`** (`LAYER` / `SINGLE`), `Key Range` (OFF/ON, `Lower`/`Upper`), and in `EFFECTS` the
`Output Assign` (`MIX` / `EFX` / `PATCH`) with its own level and sends.
Per Part (`PERFORM: MIDI: MIDI`): `Channel` (`1-16`), `Rx`, `Tx`, `Local`, `Volume`, `Hold-1`, `Program Change`,
`Bank Select Group` (`PATCH` or `BS1`-`BS7`), `Transmit Volume`.
Per Part (`PERFORM: PART`): `Group` / `Number` (`001-255`), `Level`, `Pan`, `Coarse`, `Fine` (`-50` to `+50` cents);
`RESERVE`: `Voice Reserve` (`0-64`, and *"it is not possible to make Voice Reserve settings that would cause the total
of all Parts to be greater than 64 voices"*).

as *printed on the chart*, while the reception chapter documents no NRPN parameter - nothing here claims NRPN control
of the XP-50.


**Key button combos and panel routes** (from the front-panel chapter and Chapter 2):

- **Mode**: `[PATCH]`, `[PERFORM]`, `[RHYTHM]`, `[SEQUENCER]`, `[SYSTEM]`, `[DISK/UTILITY]`; **`[SHIFT]` + `[PERFORM]`
  is GM mode**; in Performance mode, hold `[PERFORM]` and press `[PATCH]` to pick a Part; `[EDIT]` lights to make the
  function buttons edit the current mode instead of selecting Parts/Tracks.
- **Parts**: `[1-8/9-16]` switches the group the function buttons address; in Performance Play with `[EDIT]` dark the
  function buttons switch Parts on/off, and with the `RX` or `TX` button lit the same buttons switch that Part's
  receive or transmit switch instead.
- **`[TX]` + `[RX]` together = Local Control on/off** - both indicators lit, then the PART buttons switch each Part's
  Local switch. With `Key Mode = SINGLE` the `Tx` and `Local` switches cannot be switched per Part.
- **`[SHIFT]` + `[RPS]`** transposes the keyboard on/off; **`[SHIFT]` + `[-OCT]` / `[+OCT]`** transposes in semitones;
  `[-OCT]` / `[+OCT]` alone transpose in octaves.
- **`[SHIFT]` + `[EXIT]`** is the **Panic** function (*"to clear the stuck notes"*).
- **`[SHIFT]` + `[METRONOME]`** turns the metronome on/off; **`[SHIFT]` + `[TEMPO/BEAT TRACK]`** restores the initial
  tempo of the song after a manual tempo change.
- **`[SHIFT]` + numeric key** is **Digit Hold**, which holds the 100s and 10s digits so only the 1s digit need be
  pressed to select Patches, Performances or Rhythm Sets.
- **`[EFFECTS ON/OFF]`** turns EFX, Chorus and Reverb off together; a display whose name carries an `X` at the right
  belongs to a switched-off effect.
- **`[DISK/UTILITY]`** holds write/copy, `INIT` (initialise the temporary Patch/Performance/Rhythm Set), `PRESET`
  (restore the factory settings), bulk transfer, and the disk functions (`FORMAT`, `BACKUP`, `VERIFY`, `RENAME`,
  `DELETE`, `INFO`).
- **`[PALETTE]`** opens the Palette display for quick Patch/Performance edits; **`[LOCATE]`** jumps to a measure/beat/
  clock position; **`[TEMPO/BEAT TRACK]`** cycles between the Tempo track, the Beat track and the Phrase tracks.
- **Cursors** move between parameter displays when the left edge of the display shows `l` / `r` arrows; `[VALUE]`
  (Alpha-dial), `[INC]`/`[DEC]` and the numeric keys all set values.


## 7. Complete Manual Reference

**Memory map.** *Temporary* (the sound source's working copy; lost at power-off), *system memory* (settings that
survive power-off), *user memory* (`32 Performances`, `128 Patches`, `2 Rhythm Sets`), *preset memory*
(`512 Patches`, `64 Performances`, `8 Rhythm Sets`, not writable) and the disk. Wave Expansion Boards (SR-JV80, slots
A-D) add Patches and Rhythm Sets that live on the board.

**Disk files.** `SVQ` (song), `MID` (Standard MIDI File), `SVC` (Chain) and `SVD` (data: Patches, Performances,
Rhythm Sets and System settings except sequencer settings). Loadable song types: XP-50 (MRC Pro), SMF format 0,
SMF format 1 and S-MRC (MC series sequencer); savable: XP-50 (MRC Pro), SMF format 0 and format 1.

**Sequencer.** 16 Phrase tracks (16 MIDI channels each) + 1 Pattern track (up to 100 patterns) + Tempo track + Beat
track; one song ~20,000 notes / 9,998 measures; resolution 96 ticks per quarter note; realtime and step recording;
Grid, Shuffle and Groove quantize (Groove templates are written for 4/4 and *"will not produce the desired results when
applied to other time signatures"*); Loop, Mix and Replace recording modes; auto punch-in/out; Microscope editing.

**EFX types (1-40, as listed in the effect chapter):** 1 STEREO-EQ, 2 OVERDRIVE, 3 DISTORTION, 4 PHASER, 5 SPECTRUM,
6 ENHANCER, 7 AUTO-WAH, 8 ROTARY, 9 COMPRESSOR, 10 LIMITER, 11 HEXA-CHORUS, 12 TREMOLO-CHORUS, 13 SPACE-D,
14 STEREO-CHORUS, 15 STEREO-FLANGER, 16 STEP-FLANGER, 17 STEREO-DELAY, 18 MODULATION-DELAY, 19 TRIPLE-TAP-DELAY,
20 QUADRUPLE-TAP-DELAY, 21 TIME-CONTROL-DELAY, 22 2-VOICE-PITCH-SHIFTER, 23 FBK-PITCH-SHIFTER, 24 REVERB,
25 GATE-REVERB, 26 OVERDRIVE CHORUS, 27 OVERDRIVE FLANGER, 28 OVERDRIVE DELAY, 29 DISTORTION CHORUS,
30 DISTORTION FLANGER, 31 DISTORTION DELAY, 32 ENHANCER CHORUS, 33 ENHANCER FLANGER, 34 ENHANCER DELAY,
35 CHORUS DELAY, 36 FLANGER DELAY, 37 CHORUS FLANGER, 38 CHORUS/DELAY, 39 FLANGER/DELAY, 40 CHORUS/FLANGER.
**Reverb** has one set with 8 types (the patch and performance parameter tables print `ROOM1` ... `HALL2`, `DELAY`
and `PAN-DLY`); Chorus has one set whose `Out` parameter wires it against the reverb as `MIX`, `REV` or `M+R`.

**Structure types.** `Structure > Type` is `1-10` per Tone pair; Types 3 and 4 expose `Booster` (`+6` / `+12` / `+18`
dB); `R` in the display means ring modulator, `B` booster. With a Structure of 2-10 the output of Tone 1 (3) is
ignored, because Tone 4 (2) is what leaves the pair, and switching one Tone off reconnects the other in the plain
`WG -> TVF -> TVA` order.

**Patch and Performance factory lists.** Chapter 12 prints the factory Performances (each labelled `SINGLE` or
`LAYER`), the Patch name lists for every bank and the Rhythm Set key maps. That is preset *content*, not machine
capability, so it is not reproduced here.

**About this transcript.** Normalized from the owner's combined Owner's Manual + Quick Start PDF (`XP-50_OM.pdf`,
186 pages) via `manuals/raw/XP-50_OM.md`. The PDF has **no text layer at all** (every page yields empty text), so the
whole manual was transcribed with EasyOCR through `tools/ingest_manual.py` in five page ranges, and the pages that
decided the I/O and implementation facts (rear panel, MIDI implementation charts, specification page) were re-read
separately at 4x. The transcript is noisy in places - `XP-SO` / `XP-JO` for `XP-50`, `ZDD/ZHD` for `2DD/2HD`, and
shredded tables in the MIDI implementation chapter - so figures here are quoted from the legible parts and the two
section 4/5 caveats say exactly where the glyphs could not be trusted.

**Sibling cross-check.** The XP-50's sound source is the JV-1080's, and this transcript was checked against
`manuals/roland_jv_1080.md`: the 40 EFX types, the ten Structure types, the `17-32` SysEx unit number, the GM System
On/Off behaviour and the controller list all match. The **differences** are real hardware facts and are what an
XP-50 class must state: one stereo output pair instead of three, a **hardware MIDI THRU jack** plus a documented
*soft-thru* switch on MIDI OUT, a 61-key keyboard with velocity and channel aftertouch, a built-in sequencer that can
transmit MIDI clock (the JV-1080 never transmits clock), and Part 10 as the fixed Rhythm Part of a 16-Part
Performance.
