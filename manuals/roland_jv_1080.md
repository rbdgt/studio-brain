---
device_id: "roland_jv_1080"
manufacturer: "Roland"
model: "JV-1080"
manual_version: "Owner's Manual (cover: \"JV-1080 4x EXPANSION\"); MIDI Implementation version 1.00"
---

## 1. Architecture & Signal Flow

The JV-1080 is an **expandable 64-voice, 16-part multitimbral synthesizer module** with no keyboard and no audio input.
The cover describes it as a `Multi-timbral Synthesizer module (Conforms to General MIDI System)`; the implementation
chart prints `Model JV-1080` and `Version : 1.00`.

**Voice structure.** A **Patch** is the normal unit of play and is built from **up to four Tones**
(`A "Patch" is ... a combination of up to four "Tones"`). Tone pairs are combined by `Structure type 1&2` /
`3&4` (independent, booster, ring-modulated and filter-merged variants), each pair with its own `Booster level`.
Tones 1-4 are toggled live with `TONE SWITCH [1]`-`[4]`.

**Play modes.** Panel buttons select the mode; `[SHIFT]` + `[PERFORM]` is GM mode.

| Mode | Structure |
| :--- | :--- |
| **Patch** (`[PATCH]`) | One Patch, i.e. up to four Tones, on a single receive channel. |
| **Performance** (`[PERFORM]`) | One Performance of **16 Parts**; each Part carries a Patch (Part 10 carries the Rhythm Set). This is the mode for a sequencer or multi-Patch layering. |
| **Rhythm Set** (`[RHYTHM]`) | Edits and plays the Rhythm Set assigned to **Part 10** of the Performance - the mode calls Part 10 to the screen. |
| **GM** (`[SHIFT]+[PERFORM]`) | 16 GM Parts, GM sound set. |
| **System** (`[SYSTEM]`) | Global parameters that stay in force across modes and survive power-off. |
| **Utility** (`[UTILITY]`) | Data management: write, copy, bulk dump, card operations, factory preset. |

**Effects.** Three systems: **EFX** (40 types, a multi-effector), **Chorus** (1 type) and **Reverb** (1 type).
In **Patch** mode EFX/Chorus/Reverb are set per Patch. In **Performance** and **GM** mode they are set per
Performance, and *"the effect settings for the Patches assigned to each Part are ignored"* - a documented trap when
a rig moves from Patch to Performance mode. The Rhythm Set mode references the Performance settings.

**Output path.** Three independent stereo output pairs - **MIX OUT**, **OUTPUT 1**, **OUTPUT 2** - described as
*"These independent output jacks let you add different external effects to different sounds"*. Where a sound leaves
is a per-lane parameter, `Output Assign - MIX/EFX/OUTPUT1/OUTPUT2`, present per Tone, per Part and per Rhythm Tone;
selecting `EFX` routes through the multi-effector and the destination is then set by `EFX OUT`
(`Output Assign - MIX/OUTPUT1/OUTPUT2`). A Part set to `PATCH` inherits its Patches' own Tone-level output settings;
any other Part value **disables** the Tone output settings for that Part.

**Expansion.** Four Wave Expansion Board slots (`SR-JV80 series`), one PCM card slot (`SO-PCM1 series`) and one
DATA card slot (`PN-JV80 series`, `M-256E / 512E`).

```
                 +--------------------- EFX (40 types) ---- OUTPUT 1 L/R
Tones 1-4 ---+---|                                          OUTPUT 2 L/R
(Patch)      |   +--------------------- Chorus ------------> MIX OUT L/R
             |   +--------------------- Reverb ------------> PHONES (stereo)
  16 Parts --+
 (Performance/GM mode)
```

## 2. Physical I/O & Electrical Specs

Rear panel, as printed in the panel description and the specification page:

| Connector (manual's own words) | Notes the manual gives |
| :--- | :--- |
| `MIX OUT Jack (L, R)` | Stereo output of the JV's audio signals to an amp or mixer; for monaural output connect the external device to the **L** jack. Level follows the front-panel `[VOLUME]` knob. |
| `OUTPUT 1 Jack (L, R)` | Stereo output of *"dry sounds (without effects) or effect sounds only"*. Level **cannot** be adjusted by `[VOLUME]`. |
| `OUTPUT 2 Jack (L, R)` | Same description and same fixed level as OUTPUT 1. |
| `Headphone Jack (Stereo)` | Fed by `[VOLUME]`. The manual asks for headphones with an impedance between **8 and 15 ohms**. |
| `MIDI Connectors (IN, OUT, THRU)` | A hardware THRU jack is a listed connector. |
| `Wave Expansion Board Slot` | 4 in total. |
| `Card Slot (PCM, DATA)` | Two slots, one per card series. |
| `AC Inlet` | The unit ships with an `AC Cord`; no external adapter is involved. |

**Specifications (specification page, verbatim figures):** Parts **1 to 16**; maximum polyphony **64 Voices**;
effects `EFX: 40 types`, `Chorus: 1 type`, `Reverb: 1 type`; display `40 characters, 2 lines (backlit LCD)`;
`Power Supply AC 120V, AC 220 V or AC 240 V`; `Power Consumption 16 W (AC120V), 17 W (AC220V, AC240V)`
(the scan prints `16 VV`, a W/V glyph swap); `Dimensions 482(W) x 281(D) x 88(H) mm` - `EIA-2U rack mount type`;
`Weight 5.0 kg`.

**Connector types for the audio jacks are not printed anywhere in this manual** - the specification page says only
`Jack`, so no plug type is asserted here. The same applies to the AC inlet: the manual prints `AC Inlet` and lists an
`AC Cord` accessory, but names no IEC type.

## 3. Sync, Clock & MIDI Routing Rules

- **The tempo clock is internal and drives Tone/EFX parameters** (delay time, LFO rate and similar), not a
  sequencer: `Default Tempo` is **20 to 250 bpm**, set per Patch and per Performance Common. In Performance mode the
  Patches' own `Default Tempo` values are ignored in favour of the Performance Common value.
- **It is never transmitted.** The manual states twice (Performance and Patch MIDI sections) that
  *"this tempo clock is not output from MIDI OUT"*, and the implementation chart marks `System Real Time : Clock`
  as received with `Commands` (`Start/Stop/Continue`) not received. The JV-1080 therefore cannot be a rig's clock
  master; it can only follow one.
- **Clock source is a per-mode menu:** `Clock Source - INT/MIDI` in Performance MIDI and Patch MIDI. In **GM mode**
  it is *"always fixed to MIDI"*; if no MIDI clock arrives the parameters fall back to a calculation that treats the
  note duration as if the tempo were 120 bpm.
- **THRU is a hardware jack.** The chart marks `Local ON/OFF` as not received, so there is no local-control menu and
  no soft-thru switch: what arrives at MIDI IN is acted on by the unit, while the THRU jack carries the input on.
- **Two channel layers coexist.**
  - *Performance mode:* each **Part** has its own `MIDI Channel - 1 to 16` plus a `MIDI Receive Switch`; a separate
    system-level **`Control Channel - 1 to 16/OFF`** switches Performances. *"If you set [a Part] to the same channel
    as Control Channel ... then the Control Channel setting takes priority and when a program change message is
    received the Performance will be switched, too."*
  - *Patch mode:* one system-level `Patch Receive Channel - 1 to 16`.
- **Implementation chart headline:** Basic Channel received `1-16, OFF` and `Memorized`, transmitted none; Mode
  received `Mode 3`, `Mode 3,4 (M=1)`; Note Number received `0-127`, transmitted none; Program Change received
  `O *1`, transmitted none. **The unit transmits no notes, no CC and no program change** - MIDI OUT carries SysEx
  only (parameter changes when `Tx.Exc` is `ON`, plus bulk dumps).
- **SysEx addressing** uses `Unit Number - 17 to 32` (note the range), matched against the other device's ID, with
  `Rx.Exc` and `Tx.Exc` as separate switches and a separate `Rx.GM` for GM system messages.
- **The Stack function** chains up to **eight** JV-1080s (`OFF/1 of 2/2 of 2/1 of 3/.../8 of 8`) so several units
  share the incoming note stream. It does not work for Patches or Rhythm Tones with Solo or Portamento switched on:
  *"Rhythm Sets are played on the first JV-1080, and Patches for which Solo or Portamento has been turned on are
  played on the second JV-1080."*

## 4. MIDI CC & NRPN Reference Table

The chart on the implementation page lists the control numbers the JV-1080 recognizes. Per-parameter rows in the
body of the manual add the behaviours below the table. Two footnotes are printed on the chart and are reproduced
verbatim: **`*1` Can be set to O or X manually and memorized**, **`*2` Can be changed manually and memorized**.

| CC# | Parameter (chart wording) | Chart mark | Behaviour documented in the body |
| :--- | :--- | :--- | :--- |
| 0-95 | (assignable) | `O *2` | Any control change `#00 - # 95`, the pitch bender or aftertouch can be chosen as **System Control Source 1/2**, and a Patch/Performance/EFX Control Source may then refer to `SYS-CTRL1`/`SYS-CTRL2`. |
| 0 | Bank select (MSB) | `*1` | Part of the Bank Select pair used to select Patches, Performances and Rhythm Sets. |
| 32 | Bank select (LSB) | `*1` | Second half of the pair; a `Program Change` sent without a preceding Bank Select selects within the memory currently in use. |
| 1 | Modulation | `*1` | **Fixed** as `Patch Control Source 1`: *"Patch Control Source 1 is set to Modulation (Control Change 1) and cannot be changed."* |
| 2 | Breath | `*1` | Selectable as a Control Source. |
| 4 | Foot | `*1` | Selectable as a Control Source. |
| 5 | Portamento time | `*1` | - |
| 6, 38 | Data entry | `*1` | Changes the parameter addressed by RPN MSB/LSB. |
| 7 | Volume | `*1` | Per-Part `Receive Volume` switch can disable it for that Part. |
| 8 | Balance | `*1` | - |
| 10 | Panpot | `*1` | - |
| 11 | Expression | `*1` | Selectable as a Control Source. |
| 64 | Hold 1 | `*1` | Per-Part `Receive Hold 1` switch; also the `HOLD-1` option of Tap/Hold/Peak Control Source. |
| 65 | Portamento | `*1` | - |
| 66 | Sostenuto | `*1` | `SOST` option of Tap/Hold/Peak Control Source. |
| 67 | Soft pedal | `*1` | `SOFT` option of Tap/Hold/Peak Control Source. |
| 69 | Hold 2 | `*1` | `HOLD-2` option of Tap/Hold/Peak Control Source. |
| 84 | Portamento control | `*1` | *"The on-note glides to the pitch of the note turned on next."* |
| 91 | General purpose effects 1 (Reverb) | `O` | Sets the reverb send level; *"when received in patch mode, will not affect the reverb send level."* |
| 93 | General purpose effects 3 (Chorus) | `O` | Sets the chorus send level; *"when received in Patch mode, will not affect the chorus send level."* |
| 100, 101 | RPN LSB / RPN MSB | `O` | Selects the RPN parameter, which Data Entry (6/38) then changes. |

**No NRPN table is printed in this manual.** The chart's own rows name only `RPN LSB`/`RPN MSB`.

**Reading caveat (recorded, not hidden).** The scanned copy carries an OCR text layer whose glyphs in this table are
partly damaged: the `O` / `X` marks per control number are not reliably separable in places. What is certain and
recorded above is the *list* of recognized control numbers, the chart's two footnotes, and the behaviours quoted
from the manual body; a per-number `O`/`X` claim is only made where the glyph is legible (91, 93, 100/101). Anything
this manual does not settle is treated as unsettled.

## 5. MIDI Implementation Matrix

Transcribed from the chart (`Model JV-1080`, `Version : 1.00`), with `O` = yes, `X` = no as printed in the legend.

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic Channel - Default | X | 1 - 16, OFF | Memorized |
| Basic Channel - Changed | X | 1 - 16, OFF | Memorized |
| Mode - Default | X | Mode 3 | - |
| Mode - Messages Altered | X | Mode 3, 4 (M=1) | - |
| Note Number - True Voice | X | 0-127 | - |
| Velocity - Note ON / Note OFF | X | O | - |
| After Touch - Key's / Ch's | X | O `*1` | - |
| Pitch Bend | X | O `*1` | Resolution: 9 bits |
| Control Change | X | O (see section 4) | `*1` / `*2` footnotes as listed above |
| Program Change | X | O `*1` 0-127 | Program Number 1 - 128 |
| System Exclusive | (see note) | O `*1` | `Tx.Exc` sends parameter changes and bulk dumps |
| System Common - Song Pos / Song Sel / Tune | X | X | - |
| System Real Time - Clock | X | O `*1` | Tempo clock for Tone/EFX only; never transmitted |
| System Real Time - Commands | X | X | No Start/Stop/Continue |
| Aux - All Sound OFF | X | O | - |
| Aux - Reset All Controllers | X | O | - |
| Aux - Local ON/OFF | X | X | No local-control setting exists |
| Aux - All Notes OFF | X | O (123-127) | - |
| Aux - Active Sense | X | O | - |
| Aux - Reset | X | X | - |

Legend as printed: `O: Yes`, `X: No`, `Mode 1: OMNI ON, POLY`, `Mode 3: OMNI OFF, POLY`.

**Note on the SysEx row.** The chart's Transmitted cell for `System Exclusive` is empty in the scan; the body of the
manual settles it: `Tx.Exc - Transmit System Exclusive - OFF/ON` *"determines whether that information is sent (ON)
or not sent (OFF) as a SysEx message"* when a Patch or Rhythm Set parameter changes, and the Utility mode provides
`BULK DUMP`. Every other transmitted cell on the chart is a printed `X` - this module sends no notes, CC or program
change at all.

## 6. Global Settings & Key Button Combos

**System mode (`[SYSTEM]`)** - *"The parameters you set here affect the entire JV-1080 ... These settings remain in
memory even if you end your session without performing a write operation."*

| Parameter | Range / options | Manual's note |
| :--- | :--- | :--- |
| `LCD Contrast` | 1 to 10 | Display brightness only. |
| `Powerup Mode` | DEFAULT / LAST | DEFAULT shows the Patch `USER:001` Play screen; LAST returns to the Patch, Performance or GM Play screen that was selected before power-off. |
| `Patch Remain Switch` | OFF / ON | Keeps the previous Patch/Rhythm Set sounding while another is selected. |
| `Rhythm Edit Source` | PANEL / PANEL&MIDI | Whether Rhythm Tones can also be chosen from a MIDI keyboard. |

**Performance MIDI (`[SYSTEM]` while in Performance mode)**

| Parameter | Range / options | Manual's note |
| :--- | :--- | :--- |
| `Control Channel` | 1 to 16 / OFF | Switches Performances; takes priority over a Part on the same channel when a program change arrives. Nothing is received when `OFF`. |
| `Clock Source` | INT / MIDI | INT = built-in tempo clock, MIDI = external clock. *Not* transmitted on MIDI OUT. |
| `Stack` | OFF / 1 of 2 / 2 of 2 / 1 of 3 / ... / 8 of 8 | Up to eight chained units; OFF makes each unit play every incoming note. |

**Patch MIDI (`[SYSTEM]` while in Patch mode)**

| Parameter | Range / options | Manual's note |
| :--- | :--- | :--- |
| `Patch Receive Channel` | 1 to 16 | The MIDI receive channel in Patch Play mode. |
| `Clock Source` | INT / MIDI | As above. |
| `Stack` | as above | As above. |

**GM mode MIDI:** `Clock Source` is *"always fixed to MIDI"*; `Stack` as above.

**System Exclusive MIDI**

| Parameter | Range / options | Manual's note |
| :--- | :--- | :--- |
| `Unit Number` | **17 to 32** | Matches the device ID of the other device exchanging SysEx. |
| `Rx.Exc` | OFF / ON | Receive System Exclusive. |
| `Tx.Exc` | OFF / ON | Send a SysEx message when a Patch or Rhythm Set parameter changes. |
| `Rx.GM` | OFF / ON | Receive GM messages; required to play a GM score or to let a GM message switch the unit to GM mode. |

**Control sources** - `Tap Control Source`, `Hold Control Source` and `Peak Control Source` each take
`OFF / HOLD-1 / SOST / SOFT / HOLD-2`, i.e. CC 64, 66, 67 or 69. The manual's own footnote: *"When each Control
Source has been set to HOLD-1, you should also set Hold 1 for Receive MIDI to ON. When set to SOST, SOFT, or HOLD-2,
set Control Change for Receive MIDI to ON."*

**Receive MIDI (system-wide, one OFF/ON switch per message class):** `P.C` Program Change, `Bnk` Bank Select,
`C.C` Control Change, `Vol` Volume, `Hid` Hold 1, `Bnd` Bender, `Mod` Modulation, `Aft` Aftertouch.

**Per-Part settings (Performance mode)**

| Parameter | Range / options | Manual's note |
| :--- | :--- | :--- |
| `MIDI Channel` | 1 to 16 | Receive channel for that Part. |
| `MIDI Receive Switch` | OFF / ON | Whether the Part receives MIDI at all; *"changes automatically if you switch PART SWITCH [1/9] to [8/16] on or off"* in Performance Play. |
| `Receive Volume` | OFF / ON | Ignored when the system `Vol` switch is OFF. |
| `Receive Hold 1` | OFF / ON | Ignored when the system `Hid` switch is OFF. |
| `Receive Program Change` | OFF / ON | Ignored when the system `P.C` switch is OFF. |

**Front panel and button combinations**

- `[PERFORM]` Performance mode, `[PATCH]` Patch mode, `[RHYTHM]` Rhythm Set mode, `[SYSTEM]` System mode,
  `[UTILITY]` Utility mode, **`[SHIFT]` + `[PERFORM]`** GM mode.
- `TONE SWITCH [1]`-`[4]` toggle the four Tones; `TONE SELECT [1]`-`[4]` choose which Tone is edited.
- `PART SWITCH [1/9]`-`[8/16]` switch Parts on and off in Performance Play (and rewrite each Part's
  `MIDI Receive Switch`).
- `[VOLUME]` sets MIX OUT and PHONES only; OUTPUT 1 and OUTPUT 2 are fixed level.
- `[1-8/9-16]` toggles the display between Parts/Tones 1-8 and 9-16; `[PALETTE]`, `[PARAMETER]`,
  `FUNCTION SELECT` buttons, `[VALUE]` knob and `[INC]`/`[DEC]` buttons do the editing.
- Utility holds the data operations: write, copy, block copy, bulk dump, card read/write/initialise/swap and
  `FACTORY PRESET` (return to factory defaults).

## 7. Complete Manual Reference

**Memory (specification page).** Internal System 1; Patch User 128, Preset A/B/C/D 128 each (D is the General MIDI
Sound Set); Performance User 32, Preset A 32, Preset B 32; Rhythm Set User 2, Preset A/B/C/D 2 each (D is the
General MIDI Percussion Map). Data cards (`PN-JV80`, `M-256E`/`512E`) and PCM cards (`SO-PCM1`) extend this.

**EFX types (1-40, as listed in the spec Remarks):** 1 Stereo Equalizer, 2 Overdrive, 3 Distortion, 4 Phaser,
5 Spectrum, 6 Enhancer, 7 Auto-Wah, 8 Rotary, 9 Compressor, 10 Limiter, 11 HEXA Chorus, 12 Tremolo Chorus,
13 Space D, 14 Stereo Chorus, 15 Stereo Flanger, 16 Step Flanger, 17 Stereo Delay, 18 Modulation Delay,
19 Triple Tap Delay, 20 Quadruple Tap Delay, 21 Time Control Delay, 22 2 Voice Pitch Shifter,
23 Feedback Pitch Shifter, 24 Reverb, 25 Gate Reverb, then the serial pairs 26 Overdrive->Chorus,
27 Overdrive->Flanger, 28 Overdrive->Delay, 29 Distortion->Chorus, 30 Distortion->Flanger, 31 Distortion->Delay,
32 Enhancer->Chorus, 33 Enhancer->Flanger, 34 Enhancer->Delay, 35 Chorus->Delay, 36 Flanger->Delay,
37 Chorus->Flanger, and the parallel pairs 38 Chorus/Delay, 39 Flanger/Chorus, 40 Chorus/Flanger.
Each type exposes one or two editable parameters on the top line of the display; the parameter set is fixed per type.

**Tone editing notes worth keeping.** A Patch's character comes from PCM waveforms, and the manual separates
**one-shot** waveforms (short decays, including instrument attacks and percussion) from **looped** waveforms (the
sustaining body of a sound). An envelope cannot lengthen a one-shot waveform's decay, and the manual advises leaving
the filter open through the attack so the sampled attack is heard intact. `FXM` can create upper partials the
waveform does not contain; for overall brightness the manual points at the enhancer or equalizer instead of the TVF.

**Data operations (Utility).** Write, copy and block copy of Patch/Performance/Rhythm data, `BULK DUMP` to another
device, DATA-card read/write/initialise/swap, and `FACTORY PRESET`. Performances are stored as `USR`/`CRD` while the
Patches their Parts point at keep their own names - the manual warns that copying a Performance between media can
therefore change which Part points at which Patch number.

**About this transcript.** Normalized from the owner's scan `Roland-JV-1080 OM.pdf` (186 pages) via
`manuals/raw/Roland-JV-1080 OM.md`. The scan carries an OCR layer with damaged glyphs (`JV-IDBD` for `JV-1080`,
`16 VV` for `16 W`, `Ulbsl oz` for `11 lbs 1 oz`, and the shredded tables of the implementation chapter). Figures in
sections 2 and 6 are quoted from the legible parts; the section 4/5 caveats state exactly where the glyphs could not
be trusted. The owner's library holds a second copy of the same manual without a text layer (`JV-1080_OM.pdf`); the
readable copy was used.
