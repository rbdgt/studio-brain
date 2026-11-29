---
device_id: "clavia_nord_drum_3p"
manufacturer: "Clavia"
model: "Nord Drum 3P"
manual_version: "User Manual, OS Version 1.x, Edition C"
---

## 1. Architecture & Signal Flow

The Nord Drum 3P is a **six-channel digital drum synthesizer with six built-in pads**, one stereo output pair and
a kick-trigger input. Each channel is an independent drum voice; the manual calls the six addressable lanes
"Channels" and the six playing surfaces "pads", and they are **not** permanently wired to each other:

- `PL` (Pad Layout) selects one of **four layouts** mapping Channels 1-6 onto the six pads, *"four different
  layouts for how the Nord Drum 3P Channels 1 to 6 are assigned to the six pads"*.
- A **kick trigger pedal** attached to the KICK input is *"always paired with Channel 1"*.

**Per-channel voice structure.** Every channel has its own **Noise** section (filter type, frequency, resonance,
dynamic filter, decay mode, decay), **Tone** section (spectra/resonance model, wave, frequency, dynamic filter,
decay, bend amount/time, pitch), **Click**, **Mix** (channel level and pan, noise/tone/click balance), and the
shared **EQ and effects** (EQ frequency/gain, distortion amount/type, reverb, delay). Sound values are **kit
content**: they live in the 50 Drum Kits, not in this class.

**Kits and memory.** *"A retrieved bank will contain all the 50 Drum Kits"*; `STORE KIT` and `STORE DRUM` write a
kit, and **Memory Protect is On when the unit is shipped** (`Pr`), so a unit that has never had it switched off
cannot store anything.

## 2. Physical I/O & Electrical Specs

Appendix I prints the connections in words. **Every connector type below is the manual's own wording** - this unit
is one of the few that states its plug types:

| Jack | Manual's wording |
| :--- | :--- |
| HEADPHONES | *"1/8 inch stereo headphone jack."* |
| LEFT and RIGHT OUT | *"1/4 inch unbalanced line level outputs for amplifier or recording equipment. The Nord Drum 3P is a stereo instrument with separate signal paths for left and right audio channels."* |
| KICK input | *"¼ inch unbalanced line level input for Kick trigger pedals or pads."* - *"The attached Kick trigger is always paired with Channel 1."* |
| MIDI IN | Used for receiving MIDI data and for **OS updates**. |
| MIDI OUT | Sends what is played on the pads, and is used for the Program/SysEx dump. |
| DC input | *"Connect the Nord Drum 3P power supply to the DC 12V 500 mA power input."* |

**Power, verbatim:** *"If the original supply is not available, use only a 12 volt DC, 500 mA adapter, with a
barrel type plug that has the positive current on the tip. The outer diameter of the plug is 5.5 millimeter and
the inner diameter is 2.1 millimeter."* - so **12 V DC / 500 mA, centre positive, 5.5 x 2.1 mm**.

**Stand holder:** included, with four Phillips screws; *"The diameter is 23 millimeter (0.9 inches) which will fit
most general purpose clamps."*

**Not printed anywhere:** weight, dimensions and power consumption - this manual has **no specification page**.
No MIDI THRU connector is listed, and no clock/transport connector exists.

## 3. Sync, Clock & MIDI Routing Rules

There are **two ways to address the unit** (chapter 4):

| Mode | What it does |
| :--- | :--- |
| **Global MIDI Channel** (`GL`) | *"all MIDI notes and Control Change messages will be transmitted and received on a single MIDI channel"*. Range `L.1 - L.16, L.Of`; the factory channel is **10**. |
| **Individual MIDI Channels** (`Ch`) | One channel per drum channel, `Ch.1 - Ch.16, Ch.Of`, *"By using the individual MIDI Channels ... all parameters on all Nord Drum 3P Channels can be controlled."* |

**The CC-focus rule.** *"There are more parameters in the Nord Drum 3P channels than there are available MIDI
Control Change numbers. The Channel Select buttons on the panel will therefore be used to set the transmitting and
receiving Nord Drum 3P channel focus of the CC messages."* CC **70** carries that focus: pressing the right Channel
Select button three times to select channel 4 *"transmits CC 70, value 71"* on the global channel, after which the
parameter CC (for example CC 14, Noise Filter Frequency) applies to that channel. **One CC number therefore means
different things depending on the last CC 70 value** - a sequencer that replays parameter CCs without the CC 70
that preceded them will edit the wrong drum.

**Notes.** Each channel answers one note number (`nt`), factory **60, 62, 64, 65, 67 and 69** for channels 1-6.
On an individual channel, *"you can control the Tone pitch of the Nord Drum 3P channel with the actual MIDI Note
Numbers"* (set Tone Pitch to 60 to match a keyboard).

**Program change and control change** are separately switchable: `PC.Of`, `PC.S`, `PC.r`, `PC.Sr` and `CC.Of`,
`CC.S`, `CC.r`, `CC.Sr` - each can be Off, Send only, Receive only or both.

**Local control** is `Lo.On` / `Lo.Of`. Two documented traps: *"If Local is Off and MIDI is not routed back to the
Nord Drum 3P, the controls on the panel will be inoperable"*, and *"MIDI Local will revert to On when the unit is
turned on"* - the one setting that does not survive power-off.

**No MIDI THRU and no clock.** The manual lists only MIDI IN and MIDI OUT, and documents **no MIDI clock, start or
stop handling anywhere**; its timing is internal, with `Tap BPM` for the delay. A rig must not assume it follows a
clock, and it cannot forward MIDI to a third unit.

**SysEx** sends and receives a single Drum Kit dump (`SHIFT` + MIDI until `Send`, then `DRUM KIT SELECT`); whole
banks move through the Nord Drum 3 Manager application over MIDI. Power-up into `SHIFT` + `DRUM KIT SELECT` starts
the unit in OS-update mode.

## 4. MIDI CC & NRPN Reference Table

The manual prints one table, **`MIDI CC LIST`, verbatim and complete (36 rows)**. There are no NRPN messages
documented anywhere.

| MIDI CC | Parameter |
| ---: | :--- |
| 0 | Bank Select MSB |
| 7 | Level |
| 10 | Pan |
| 12 | Reverb Type |
| 13 | Reverb Color |
| 14 | Noise Filter Frequency |
| 15 | Noise Filter Type |
| 16 | Noise Dyn Filter |
| 17 | Noise Filter Resonance |
| 18 | Noise Level |
| 19 | Tone Level |
| 20 | Noise Decay Mode |
| 21 | Noise Decay |
| 23 | Dist Amount |
| 24 | Dist Type |
| 25 | EQ Frequency |
| 26 | EQ Gain |
| 30 | Tone Spectra |
| 31 | Tone Pitch MSB |
| 32 | Bank Select LSB |
| 44 | Delay Rate |
| 45 | Delay Feedback |
| 46 | Tone Wave |
| 47 | Delay Amount |
| 48 | Reverb Amount |
| 49 | Tone Decay Mode |
| 50 | Tone Decay |
| 52 | Tone Freq |
| 53 | Tone Dyn Filter |
| 54 | Tone Bend Amount |
| 55 | Tone Bend Time |
| 56 | Click Level |
| 57 | Click Type |
| 59 | Mono Group |
| 63 | Tone Pitch LSB |
| 70 | Channel Select |

**CC 70 is not a parameter.** It sets which of the six channels the parameter CCs (7-63) address, so the table
above is only complete together with that focus rule (§3).

## 5. MIDI Implementation Matrix

The manual prints **no implementation chart**; every row below is a documented statement, with its section.

| Message | Receive | Transmit | Source |
| :--- | :--- | :--- | :--- |
| Note On/Off | yes (global or individual channel) | yes (pads) | ch. 4, `nt` |
| Velocity | yes | yes | ch. 4, dynamics (`Dy`) |
| Aftertouch | not documented | not documented | - |
| Pitch bend | not documented | not documented | - |
| Control Change | yes when `CC` is `r`/`Sr` | yes when `CC` is `s`/`Sr` | ch. 4, `CC` |
| Program Change | yes when `PC` is `r`/`Sr` | yes when `PC` is `s`/`Sr` | ch. 4, `PC` |
| Bank Select (CC 0 / 32) | listed in the CC table | listed in the CC table | ch. 4 |
| MIDI Clock / Start / Stop | **not documented** | **not documented** | no clock section exists |
| SysEx | Drum Kit dump in | Drum Kit dump + Program Dump out | ch. 4 |
| Local On/Off | yes (`Lo`) | n/a | SYSTEM |
| MIDI THRU | **no such connector** | - | Appendix I |

## 6. Global Settings & Key Button Combos

Shift-held functions on the lower button row (the manual's `SYSTEM`, `PAD MODE` and immediate actions):

| Group | Setting | Options as printed | Notes |
| :--- | :--- | :--- | :--- |
| SYSTEM | `Pr` Memory Protect | On / Off | *"When the Nord Drum 3P is shipped, Memory Protect is set to On"* |
| SYSTEM | `PL` Pad Layout | PL1 - PL4 | Maps Channels 1-6 onto the six pads (table below) |
| SYSTEM | `Lo` Local Control | `Lo.On` / `Lo.Of` | Reverts to **On** at every power-up |
| SYSTEM | `GL` Global MIDI Channel | `L.1 - L.16`, `L.Of` | Factory **10** |
| SYSTEM | `Ch` Individual MIDI Channels | `Ch.1 - Ch.16`, `Ch.Of` | Per drum channel |
| SYSTEM | `nt` MIDI Note | `n.0 - 127` | Factory 60, 62, 64, 65, 67, 69 for channels 1-6 |
| SYSTEM | `PC` Program Change | `PC.Of`, `PC.S`, `PC.r`, `PC.Sr` | Off / send / receive / both |
| SYSTEM | `CC` Control Change | `CC.Of`, `CC.S`, `CC.r`, `CC.Sr` | Off / send / receive / both |
| SYSTEM | Send Dump | action | Press `DRUM KIT SELECT` to start |
| PAD MODE | `Ty` Pad Mode Type | `ty.St` (sticks) / `ty.Ha` (hands) | Kick input shows `ty.rO` - `ty.Ya` instead |
| PAD MODE | `Dy` Dynamics | `dy.Li`, `dy.L1`-`dy.L3`, `dy.O1`-`dy.O2` | Six curves, per channel |
| PAD MODE | Pad Thres | 1 - 20 | Per pad **and** separately for the kick trigger |
| PAD MODE | Pad Sens | 1 - 20 | Per pad **and** separately for the kick trigger |
| Actions | Copy / Paste / Swap / Init Sound / Panic / Solo / Edit All Ch | - | `Edit All Ch` makes a copy paste to **all six** channels |

**Pad Layout table, verbatim** (header = pad, rows = PL1…PL4):

|   | 1 | 2 | 3 | 4 | 5 | 6 |
| :--- | ---: | ---: | ---: | ---: | ---: | ---: |
| PL1 | 4 | 5 | 6 | 1 | 2 | 3 |
| PL2 | 3 | 2 | 1 | 6 | 5 | 4 |
| PL3 | 6 | 5 | 4 | 3 | 2 | 1 |
| PL4 | 6 | 5 | 4 | 3 | 2 | 1 |

**Dynamics curves, verbatim descriptions:**

| Value | Manual's description |
| :--- | :--- |
| `dy.Li` | *"This curve has a linear correspondence between velocity and output level."* |
| `dy.L1`-`dy.L3` | *"The Logarithmic curves offer a compressed dynamic response."* |
| `dy.O1`-`dy.O2` | *"The Offset Level curves has little dynamic response, useful when you want even levels."* |

## 7. Complete Manual Reference

**Source.** `Y:\Gear_Synth_Clavia_NordDrum3\Nord Drum 3P English User Manual v1.x Edition C.pdf` (6.24 MB),
ingested with `python tools/ingest_manual.py` (**text layer present, no OCR**) to
`manuals/raw/Nord Drum 3P English User Manual v1.x Edition C.md` (1,249 lines).

**Chapter map:** 1 Introduction · 2 Overview (panel, LED displays) · 3 Using the Nord Drum 3P (channels and signal
flow, drum kits, drum select, pad follow, mono group, edit all, solo, channel/noise/tone/click/mix/EQ/effects
parameters, drum kit, reverb, delay, global settings, pad mode, init sound, OS update) · 4 MIDI · Appendix I
connections/assembly · Appendix II Nord Drum 3 Manager · Appendix III index.

**Oddities recorded, not smoothed over:**

1. Page 1 of the PDF carries the header *"Nord Electro 5 User Manual OS v1.X | 1"* - a Clavia template artefact in
   their own manual, not a different instrument. The title block on the same page reads "Nord Drum 3P".
2. The PL3 and PL4 rows come out identical in the text extraction (both `6 5 4 3 2 1`); the manual's layout table is
   an image, so this row cannot be trusted further than the extraction. Nothing in the class depends on it.
3. There is **no specification page**: no weight, dimensions or power-consumption figure exists to record.
4. No MIDI clock, transport or THRU is documented anywhere, which is why the class claims none.
