---
device_id: "elektron_model_samples"
manufacturer: "Elektron Music Machines MAV AB"
model: "Model:Samples"
manual_version: "OS 1.13 (updated 2024-10-30)"
---

## 1. Architecture & Signal Flow

Model:Samples is a six-track **sample-based groovebox**. Each track plays one sample through a fixed voice path; there is no synthesis engine beyond sample playback and filtering.

```
Sample (16-bit / 48 kHz / mono)
   |  SAMPLE START · SAMPLE LENGTH · LOOP · REVERSE · PITCH
   v
MULTIMODE FILTER (negative cutoff = low-pass, positive = high-pass) + RESONANCE
   |
   v
AMP ENVELOPE (DECAY) -> PAN -> VOLUME + DIST
   |
   +-> DELAY SEND ---> global Delay ---> delay return --> mixer
   +-> REVERB SEND --> global Reverb --> reverb return -> mixer
                                                            |
                                                            v
                                       MAIN OUT L/R · HEADPHONES · USB audio
```

- **LFO** per track modulates track parameters (destinations shown in the manual's diagram as FADE and ENVELOPE; full destination list in Appendix B, §4).
- **Data hierarchy:** `+Drive` (non-volatile, **1 GB**, holds up to **96 projects** plus the sample bank shared by all projects) → `Project` (96 patterns + general settings; the loaded project is the active working state the unit boots into) → `Pattern` (6 banks A–F × 16 = **96 patterns per project**).
- A pattern holds **up to six samples** (one per track) **plus 20 further samples added by Sample locks**, plus trigs, parameter locks, BPM, length, swing and time signature.
- A project can load **up to 64 MB (about 11 minutes)** of samples into RAM using a maximum of **576 sample slots** (6 banks × 16 patterns × 6 tracks). A sample used on several tracks does not consume extra RAM.
- Samples are **16-bit, 48 kHz, mono** audio files. Importing a sample into a pattern makes it part of that pattern; parameter edits never affect the stored file.
- Samples carry a **hash value** independent of file name and location, so a sample can be renamed or moved and still resolve — but **deleting** a sample removes it from every project and pattern.
- **USB is class-compliant** (no drivers): audio and MIDI stream directly to/from computers, phones and tablets.

## 2. Physical I/O & Electrical Specs

### Rear connectors

| Port | Direction | Signal | Connector | Level / Notes |
| :--- | :--- | :--- | :--- | :--- |
| DC IN | in | power | barrel, center positive 3.5 × 1.35 mm | **5 V DC, 1 A**; supplied **PSU-4** adapter. |
| USB | bidir | usb_data / audio | usb_b (Micro B, Hi-speed USB 2.0) | Class compliant; `USB MODE` = `A+M` (sound card + MIDI interface) or `MID` (MIDI interface only). |
| MIDI OUT / THRU | out | midi | trs_3_5 (dual polarity) | **3.5 mm TRS to female 5-pin DIN cable supplied.** Port behaviour switchable: `OUT` or `THRU` — in THRU it duplicates what arrives at MIDI IN (used for chaining). |
| MIDI IN | in | midi | trs_3_5 (dual polarity) | **Accepts any polarity** (Type A and Type B). |
| MAIN OUT R / L | out | audio | ts_1_4 / trs_1_4 (1/4" phone) | **Impedance balanced**, main output level **+10 dBu**, output impedance **33 Ω** unbalanced. Mono plug = unbalanced. |
| HEADPHONES | out | audio | trs_1_4 (1/4" stereo) | Headphones out level **+6 dBu**, output impedance **1 Ω**; ceiling limited by `HP MAX`. |

**TRS MIDI polarity (from `GLOBAL > MIDI > PORTS`):** the **MIDI IN port is polarity-agnostic** ("accepts any polarity and does not need to be configured"), while the **MIDI OUT polarity is a setting**:

- **STD** – Standard ("Type A", Tip: current sink, Ring: current source, Sleeve: shield)
- **INV** – Inverted ("Type B", Tip: current source, Ring: current sink, Sleeve: shield)

### Front panel

| Item | Detail |
| :--- | :--- |
| Screen | 128 × 64 pixel LCD |
| LEVEL/DATA | Track volume, menu navigation, value entry; secondary = track pan. |
| MAIN VOLUME | Main + headphones volume. Press-and-hold = power on; press-and-hold through the countdown = power off. **Always power off with MAIN VOLUME** — the project's current state is only saved that way; killing power from a strip reverts to the last saved state and loses unsaved edits. |
| TRACK PARAMETER knobs | Six encoders; `[FUNC]`+turn snaps to relevant values. |
| `[WAVE]` | Opens the SAMPLE ASSIGN menu; secondary = **SWING ALL** menu. |
| `[LOOP]` | Toggles loop for the active track; secondary = QUANTIZE menu. |
| `[REVERSE]` | Toggles reverse playback for the active track; secondary = CLICK menu. |
| 16 × `[TRIG]` keys | Trigs/parameter locks, pattern select, chromatic keyboard. |
| 6 × `[T1-6]` pads | Velocity-sensitive; trigger the track's sample and make the track active. |
| REVERB SIZE / DELAY TIME | Global send effects (secondary: reverb tone / delay feedback). |

### Electrical / physical

| Parameter | Value |
| :--- | :--- |
| Native sample format | 16-bit, 48 kHz, mono |
| D/A converters | 48 kHz, 24-bit |
| Power consumption | 2–4 W depending on LED/LCD brightness |
| Dimensions | W 270 × D 180 × H 39 mm (incl. knobs and feet) |
| Weight | ≈ 0.80 kg (1.8 lbs) |
| Max recommended ambient temperature | +40 °C (+104 °F) |

## 3. Sync, Clock & MIDI Routing Rules

Model:Samples has **no internal MIDI merger**. The OUT/THRU jack is a **mode**, and the routing/filter menus decide exactly which classes of message pass in each direction.

### SYNC (`SETTINGS > MIDI > SYNC`)

| Setting | Behaviour |
| :--- | :--- |
| **CLK IN** | ON → responds to MIDI clock **and MIDI transport** messages. |
| **CLK OUT** | ON → transmits MIDI clock **and MIDI transport** messages. |
| **PCH IN** | ON → responds to incoming program change (external pattern selection). |
| **PCH OUT** | ON → sends program change on pattern change. |

### Channels (`SETTINGS > MIDI > IN CHAN` / `OUT CHAN`)

| Setting | Behaviour |
| :--- | :--- |
| **T1-6 IN** | Per-track receive channel for parameter data; `OFF` = no parameter data via MIDI. |
| **FX IN** | Receive channel for DELAY/REVERB parameters; `OFF` = none. |
| **AUTO IN** | Channel for the AUTO channel = the currently active track. |
| **PCH IN** (channel) | Program-change listen channel; `AUTO` = follow the AUTO channel. Must be enabled in SYNC. |
| **T1-6 OUT** | Per-track send channel for knob data; `OFF` = nothing sent. Requires the track's `MOUT` to be checked. |
| **FX OUT** | Send channel for DELAY/REVERB parameters. |
| **PCH OUT** (channel) | Channel used for outgoing program change. |

Any MIDI channel can be assigned to a track, and several tracks may share one — on parameter conflicts **the lowest-numbered track has priority**.

### Ports (`SETTINGS > MIDI > PORTS`)

| Setting | Values | Behaviour |
| :--- | :--- | :--- |
| **INP FROM** | `OFF` / `MID` / `USB` / `M+U` | Receive source; `M+U` = DIN **and** USB. |
| **OUT TO** | `OFF` / `MID` / `USB` / `M+U` | Send destination; `M+U` **slows USB transfer to the maximum MIDI DIN speed**. |
| **OUT POL** | `STD` (Type A) / `INV` (Type B) | MIDI OUT TRS polarity; MIDI IN accepts either. |
| **OUT/THRU** | `OUT` / `THRU` | Jack operates as OUT or THRU. |

For fastest sample transfer over USB, set both `INP FROM` and `OUT TO` to **USB**. Note that **sequencer playback stops while files are being transferred** to the unit.

### Filters (`SETTINGS > MIDI > FILTER`)

| Setting | Behaviour |
| :--- | :--- |
| **RCV NOTE ON** | Enables playing the unit from an external MIDI keyboard/controller. |
| **RCV CC ON** | Enables external control of parameters via MIDI **CC/NRPN** data (no NRPN numbers are published — see §4). |
| **ENCS** | `INT` = knobs affect only the unit and send nothing; `I+E` = knobs also send MIDI to external devices. |

### Note & program-change mapping

| Incoming data | Result |
| :--- | :--- |
| Notes **0–5** (C0–F0) | Trigger the samples of tracks 1–6 (with default channels 1–6), regardless of the active track. |
| Notes **12–60** (C1–C5) | Play the active track's sample in its 49 chromatic variations (as CHROMATIC mode). |
| Program change **0–95** | Selects pattern 1–96 (A01–F16). |
| Notes on the **AUTO channel** | Play the active track chromatically; forwarded to MIDI OUT when the track's `MOUT` is checked. |

### Loop & double-clock hazards

- **`OUT/THRU` = THRU is a saved menu state.** After a session where the jack served as a thru, setting it to OUT while still wired into a chain creates a second transmitter — the silent feedback source.
- **`M+U` on both INP FROM and OUT TO with USB + DIN to the same host** delivers every message twice (double notes, doubled CC ramps, double clock). `M+U` also forces USB down to DIN speed, which makes large `SDS`/SysEx transfers crawl.
- **Both devices with `CLK OUT` on** produces two clock masters. Enable one direction only.
- **`PCH IN` and `PCH OUT` both on between two units** ping-pongs program changes on every pattern switch.
- **SDS / SysEx transfers use the same MIDI stream as clock and CC**; leaving clock running during a big sample dump is the usual cause of dropped transfers (enable SDS handshake — see §5).

## 4. MIDI CC & NRPN Reference Table

Appendix A prints **Control Change numbers only as the "CC MSB" column** — no LSB pairs, no value ranges, and **no NRPN parameter numbers**. All rows are transcribed below; "Range / Values" states what the manual prints plus the MIDI-wide 0–127 value range, which the manual does not override.

### A.1 TRACK PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 3 | - | Note | CC MSB (value 0–127) | Appendix A.1 |
| 94 | - | Mute | CC MSB (value 0–127) | Appendix A.1 |
| 95 | - | Track level | CC MSB (value 0–127) | Appendix A.1 |
| 10 | - | Pan | CC MSB (value 0–127) | Appendix A.1 |
| 16 | - | Pitch | CC MSB (value 0–127) | Appendix A.1 |
| 80 | - | Decay Time | CC MSB (value 0–127) | Appendix A.1 |
| 19 | - | Sample Start | CC MSB (value 0–127) | Appendix A.1 |
| 20 | - | Sample Length | CC MSB (value 0–127) | Appendix A.1 |
| 74 | - | Cutoff | CC MSB (value 0–127) | Appendix A.1 |
| 71 | - | Resonance | CC MSB (value 0–127) | Appendix A.1 |
| 12 | - | Delay Send | CC MSB (value 0–127) | Appendix A.1 |
| 13 | - | Reverb Send | CC MSB (value 0–127) | Appendix A.1 |
| 7 | - | Volume + Dist | CC MSB (value 0–127) | Appendix A.1 |
| 15 | - | Swing | CC MSB (value 0–127) | Appendix A.1 |
| 14 | - | Chance | CC MSB (value 0–127) | Appendix A.1 |

### A.2 PLAYBACK PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 17 | - | Loop | CC MSB (value 0–127) | Appendix A.2 |
| 18 | - | Reverse | CC MSB (value 0–127) | Appendix A.2 |

### A.3 LFO PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 102 | - | Speed | CC MSB (value 0–127) | Appendix A.3 |
| 103 | - | Multiplier | CC MSB (value 0–127) | Appendix A.3 |
| 104 | - | Fade In/Out | CC MSB (value 0–127) | Appendix A.3 |
| 105 | - | Destination | CC MSB (value 0–127) | Appendix A.3 |
| 106 | - | Waveform | CC MSB (value 0–127) | Appendix A.3 |
| 107 | - | Start Phase | CC MSB (value 0–127) | Appendix A.3 |
| 108 | - | Reset | CC MSB (value 0–127) | Appendix A.3 |
| 109 | - | Depth | **CC MSB 109 / LSB 110** | Appendix A.3 |

### A.4 FX PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 85 | - | Delay Time | CC MSB (value 0–127) | Appendix A.4 |
| 86 | - | Delay Feedback | CC MSB (value 0–127) | Appendix A.4 |
| 87 | - | Reverb Size | CC MSB (value 0–127) | Appendix A.4 |
| 88 | - | Reverb Tone | CC MSB (value 0–127) | Appendix A.4 |

**NRPN note:** the only mention of NRPN in the manual is the `RCV CC ON` filter description ("control Model:Samples parameters from an external MIDI device sending CC/NRPN data"). No NRPN parameter-number table is published; none is reconstructed here.

### Modulation destinations (Appendix B)

**LFO:** Pitch · Fine Tune · Decay · Sample Start · Sample Length · Cutoff · Resonance · Delay Send · Reverb Send · Volume + Distortion · Pan · Loop · Reverse

**VELOCITY:** Pitch · Fine Tune · Decay · Sample Start · Sample Length · Cutoff · Resonance · Delay Send · Reverb Send · Volume + Distortion · Pan · Loop · Reverse · LFO Speed · LFO Mult · LFO Fade · LFO Wave · LFO Start Phase · LFO Trig Mode · LFO Depth

## 5. MIDI Implementation Matrix

Model:Samples ships **no printed MIDI implementation chart**. This matrix is derived strictly from explicit manual statements; unstated items are marked as such.

| Function | Transmit | Receive | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | 1–16 per track / FX / PCH (`OUT CHAN`) | 1–16 per track / FX / PCH (`IN CHAN`) | AUTO channel addresses the active track; lowest track number wins conflicts |
| Note On / Off | O — `MOUT` checked on the track (pads, trig keys, sequencer) | O — `RCV NOTE ON` | Notes 0–5 = tracks 1–6; notes 12–60 = active track chromatically |
| Velocity | O — NOTE/VELOCITY/TRIG LENGTH over MIDI | Not stated | Pads are velocity sensitive; incoming velocity response not documented |
| Pitch bend | Not documented | Not documented | |
| Aftertouch | Not documented | Not documented | |
| Control Change | O — `ENCS` = `I+E` and track `MOUT` checked | O — `RCV CC ON` | Full list in §4 |
| NRPN | Not documented | Referenced generically by `RCV CC ON` only; **no NRPN numbers published** | |
| Program Change | O — `PCH OUT` on, on pattern change | O — `PCH IN` on; PC 0–95 selects patterns 1–96 | |
| Bank Select | Not documented | Not documented | |
| MIDI Clock | O — `CLK OUT` on | O — `CLK IN` on | |
| Transport (start/stop/continue) | O — `CLK OUT` on | O — `CLK IN` on | Bundled with clock in the manual's wording |
| Song Position Pointer | Not documented | Not documented | |
| System Exclusive | O — backup project/pattern data | O — backup receive; **OS upgrade via SysEx transfer mode** | |
| **Sample Dump Standard (SDS)** | Not described in manual | **O — SDS and Extended SDS sample transfer** | Requires **SDS Handshake** on fast interfaces (e.g. USB MIDI); Extended SDS header must be enabled to transfer the sample name. Received samples land in the `INCOMING` folder at the +Drive root. Elektron **C6** is the documented sending tool. |
| Local On/Off | X (no such message) | X | `ENCS = INT` is a knob-level "local only" mode |
| All Notes Off / Active Sense / Reset | Not documented | Not documented | |

## 6. Global Settings & Key Button Combos

### CONFIG menu (`[SETTINGS]`)

| Sub-menu | Contents |
| :--- | :--- |
| **11.1 PATTERN** | RENAME · SAVE (project must have been saved at least once; also `[FUNC]`+`[SETTINGS]` held) · RELOAD · CLEAR |
| **11.2 PROJECT** | Manage the 96 projects on the +Drive |
| **11.3 MIDI** | SYNC, IN CHAN, OUT CHAN, PORTS, FILTER — see §3 |
| **11.4 AUDIO** | HP MAX, INT OUT, TRK OUT, DEL OUT, REV OUT, USB GAIN |
| **11.5 SYSEX BACKUP** | Send/receive project or pattern data as SysEx over MIDI or USB |
| **11.6 UPGRADE** | Standard OS upgrade, or SysEx transfer mode |
| **11.7 DEVICE** | USB MODE, LCD, LED, CONTRAST |

**AUDIO sub-menu:**

| Setting | Values | Meaning |
| :--- | :--- | :--- |
| **HP MAX** | level ceiling | Headphone volume limit, independent of MAIN OUT. |
| **INT OUT** | `OFF` / `AUT` / `ON` | Internal audio to MAIN OUT + HEADPHONES; `AUT` mutes internal audio while audio flows over USB. |
| **TRK OUT** | per-track (`[T1-T6]`) | Whether each track contributes to MAIN OUT, HEADPHONES and USB. |
| **DEL OUT** / **REV OUT** | on/off | Whether delay / reverb contribute to MAIN OUT, HEADPHONES and USB. |
| **USB GAIN** | 0 dB … +18 dB | Gain applied to audio arriving from the USB host. |

**DEVICE sub-menu:** `USB MODE` = `A+M` (sound card + MIDI interface) or `MID` (MIDI interface only) · `LCD` and `LED` brightness `LOW/MID/MAX` · `CONTRAST` 1–9.

### STARTUP menu — hold `[FUNC]` at power-on

| Key | Function |
| :--- | :--- |
| `[TRIG 1]` | EXIT |
| `[TRIG 2]` | **EMPTY RESET** — erases all patterns; +Drive data stays intact |
| `[TRIG 3]` | **FACTORY RESET** — re-initialises the active RAM project and +Drive project slot 1. Save your project to a slot **above 1** first. |
| `[TRIG 4]` | **OS UPGRADE** via SysEx (fallback path). `USB MIDI transfer is not possible` here — use MIDI IN. |
| `[PATTERN]` + `[TRACK]` + `[TRIG 3]` | **+Drive reformat + factory reset** — destroys all samples, presets and patterns on the +Drive. |

**Power-off rule:** always power off with MAIN VOLUME held through the countdown. Removing power at the strip reverts the unit to its last saved state and silently discards unsaved edits.

### Key shortcuts (chapter 14)

| Area | Shortcut | Action |
| :--- | :--- | :--- |
| General | `[FUNC]`+`[RECORD]` / `[FUNC]`+`[PLAY]` / `[FUNC]`+`[STOP]` | Copy / Clear / Paste (context-dependent) |
| Track/pattern/bank | `[TRACK]`+`[T1-6]` | Select a track without triggering its sample |
| Track/pattern/bank | `[T1-6]` | Select a track and trigger its sample |
| Track/pattern/bank | `[PATTERN]`+`[TRIG 1-16]` | Select pattern |
| Track/pattern/bank | `[PATTERN]`+`[T1-6]` | Select bank A–F |
| Naming | `[FUNC]`+turn LEVEL/DATA | Choose a letter |
| Naming | `[FUNC]`+press LEVEL/DATA | Toggle upper/lower case |
| Saving | `[FUNC]`+`[SETTINGS]` (short / long) | Temporary-save active pattern / save pattern to project on +Drive |
| Saving | `[FUNC]`+`[PATTERN]` (short / long) | Temporary-reload active pattern / reload pattern from project on +Drive |
| Menu access | `[FUNC]`+`[LOOP]` | QUANTIZE menu |
| Menu access | `[FUNC]`+`[REVERSE]` | CLICK menu |
| Menu access | `[FUNC]`+`[RETURN]` | PAD SETUP menu (also referred to as `[BACK]`) |
| Menu access | `[FUNC]`+`[LFO]` | LFO SETUP menu |
| Menu access | `[FUNC]`+`[TRACK]` | TRACK SETUP menu |
| Menu access | `[FUNC]`+`[WAVE]` | **SWING ALL** menu |
| Menu access | `[FUNC]`+`[RETRIG]` | RETRIG SETUP menu |
| Menu access | `[FUNC]`+`[PAGE]` | Pattern/track SCALE menu |
| Sequencer | `[FUNC]`+`[TEMPO]` | Tap tempo |
| Sequencer | `[TRACK]`+turn LEVEL/DATA | Move all trigs one whole step left/right (GRID RECORDING) |
| Sequencer | `[TRIG]` (hold)+`[RETRIG]` | Open TRIG REPEAT and enable retrig + rate for that trig (GRID RECORDING) |
| Sequencer | `[TRIG]` (hold)+turn SWING | Open TRIG NUDGE and set micro timing (GRID RECORDING) |
| Sequencer | `[FUNC]`+`[REVERSE]` (long press) | Toggle click on/off |
| Recording | `[RECORD]`+`[PLAY]` | Start LIVE RECORDING |
| Recording | `[RECORD]`+`[PLAY]` twice | Toggle quantized LIVE RECORDING |
| Recording | `[TRIG]`+`[PLAY]` | Remove parameter locks in the TRIG NOTE menu on a trig (GRID RECORDING) |
| Mutes | `[FUNC]`+`[T1-6]` | Mute/unmute the sequencer trigs on the tracks |
| Fill | hold `[PAGE]` / `[TRACK]`+`[PAGE]` | Momentary FILL / latch FILL |
| Sounds | `[TRACK]`+`[RECORD]` / `[STOP]` / `[PLAY]` | Copy / paste / clear the active track's Sound |
| Patterns | `[FUNC]`+`[RECORD]`/`[STOP]`/`[PLAY]` (not GRID RECORDING) | Copy/paste/clear pattern sequencer data |
| Patterns | `[PATTERN]`+`[TRIG]` then `[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear the selected pattern |
| Tracks | `[FUNC]`+`[RECORD]`/`[STOP]`/`[PLAY]` (GRID RECORDING) | Copy/paste/clear active track's sequencer data |
| Pages | `[PAGE]`+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear active page's sequencer data |
| Trigs | hold `[TRIG]`(s)+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear selected trig(s) |
| Trigs | hold `[TRIG]` + turn the knob of a locked parameter + `[PLAY]` | Clear that parameter lock on the trig |

## 7. Complete Manual Reference

### 1. Introduction / conventions

Key names in brackets (`[PLAY]`), knobs as `LEVEL/DATA`, LEDs as `<PATTERN PAGE>`, menus as `SETTINGS > MIDI`, parameter names and settings in CAPITALS, with underlined panel text marking `[FUNC]` secondary functions. Screen-message conventions are documented here as well. Manual copyright © 2024 Elektron Music Machines MAV AB, written for OS 1.13, updated 2024-10-30.

### 2. The Model:Samples

A six-voice sample-based groovebox in Elektron's compact "Model" format: one sample per track, one-knob-per-function control, and the same sequencer/parameter-lock philosophy as the rest of the Elektron line. Sample-focused sound shaping is covered by PITCH, SAMPLE START, SAMPLE LENGTH, LOOP, REVERSE, a **multimode filter** (Cutoff + Resonance) and per-track LFO, with DELAY and REVERB as global send effects.

### 3. Panel layout and connectors

**Front panel (as printed):** LEVEL/DATA (track volume, menus, value entry; secondary = pan) · Screen · `[TEMPO]` (secondary = tap) · `[WAVE]` (SAMPLE ASSIGN menu; secondary = SWING ALL) · `[LOOP]` (loop the active track's sample; secondary = QUANTIZE) · `[REVERSE]` (reverse playback; secondary = CLICK) · TRACK PARAMETER knobs (`[FUNC]`+turn snaps to relevant values) · MAIN VOLUME (power on/off via hold; also the only safe power-off path) · REVERB SIZE (secondary = reverb tone) · DELAY TIME (secondary = delay feedback) · `[PAGE]` (<PATTERN PAGE> LEDs; SCALE menu; Fill mode when not in GRID RECORDING) · `[TRIG]` keys · `[T1-6]` pads · `[TRACK]` (select without triggering; secondary = TRACK SETUP) · `[PATTERN]`+`[TRIG 1-16]` pattern select; secondary = reload active pattern · `[RETRIG]` · `[FUNC]` · `[LFO]` (secondary = LFO SETUP) · `[RECORD]` (GRID; `[RECORD]`+`[PLAY]` = LIVE; double `[PLAY]` = quantized LIVE; secondary = copy) · `[PLAY]` (secondary = clear) · `[BACK]` (up a level, revert parameter changes; secondary = PAD CONFIGURATION) · `[STOP]` (secondary = paste) · `[SETTINGS]` (CONFIG menu; secondary = save pattern).

**Rear connectors:** DC IN, USB (Micro B), MIDI OUT/THRU, MIDI IN (both 3.5 mm TRS with supplied DIN adapter cables), MAIN OUT R/L, HEADPHONES — specifications in §2.

**Setting up:** stable surface with cable clearance, all devices off before connecting, then power up with MAIN VOLUME. With the MIDI OUT/THRU port set to THRU it duplicates incoming MIDI for chaining; set it to OUT to control external gear.

### 4. Quick start

4.1 Playing the factory presets · 4.2 playing a sample chromatically · 4.3 muting tracks · 4.4 setting the tempo · 4.5 assigning a sample to a track · 4.6 editing parameters.

### 5. Overview

`+Drive` = 1 GB non-volatile storage with up to 96 projects plus the shared sample bank. `Project` = 96 patterns + general settings; the loaded project is the active working state. `Patterns` = 16 per bank × 6 banks; each pattern holds up to six samples plus 20 more via Sample locks, along with trigs, parameter locks, BPM, length, swing and time signature. `Samples` = up to **64 MB (~11 minutes)** loaded into a project across a maximum of **576 sample slots**.

**Sequencer tracks:** six, each triggering/controlling one sample plus all track parameters. Every track can send its sequencer data over MIDI/USB (`MOUT`) — note and velocity, on the track's MIDI channel. Any MIDI channel can be assigned to a track and several tracks may share one; on parameter conflicts **the lowest-numbered track wins**. Sound architecture: six audio voices plus delay and reverb sends into the mixer and out to the outputs (§1).

### 6. Interacting with the unit

Main screen: active track, level, pan, bank/pattern and pattern name. LEVEL/DATA navigates (turn to browse, press to select/open); `[BACK]` steps up a level. Parameter editing uses the TRACK PARAMETER knobs.

`[FUNC]`+key accesses the underlined secondary function. Copy / clear / paste = `[FUNC]`+`[RECORD]` / `[FUNC]`+`[PLAY]` / `[FUNC]`+`[STOP]`; repeating paste/clear undoes. The **clipboard holds a single item**.

NAMING menu: LEVEL/DATA moves the character cursor, `[FUNC]`+turn selects characters, `[FUNC]`+`[BACK]` deletes backwards; confirm with LEVEL/DATA then YES / ABORT / EDIT. Copy/paste/clear work in the NAMING menu as well.

Class-compliant USB: no drivers; audio and MIDI stream to/from computers, phones and tablets. Backups and sample transfer use **Elektron Transfer** (Windows/macOS): connect USB, pick the USB MIDI ports on the CONNECTION page, then drag and drop on the EXPLORE page.

### 7. Model:Samples controls

`[TRIG]` keys enter trigs and locks, select patterns with `[PATTERN]`, and act as a chromatic keyboard. LEVEL/DATA, MAIN VOLUME and PARAMETER knobs are **relative encoders**. The `[T1-6]` pads are velocity sensitive and set the track active when pressed.

**PAD/VEL menu** (`[FUNC]`+`[BACK]`): `FIX` fixed velocity (1–127, or OFF) · `VDEP` volume velocity-modulation depth (0–127) · `DST` velocity modulation destination · `DDEP` destination depth (−64.0 … 63.0, 0 = none).

**Key behaviour:** track pads act as radio buttons — one active track at a time; `[FUNC]`, `[TRACK]`, `[PATTERN]` and `[RETRIG]` are almost always chorded.

**Chromatic mode** (default): exit GRID/LIVE RECORDING, pick the track with `[TRACK]`+`[T1-6]`, play `[TRIG]` keys — 16 semitones from `[TRIG 1]` to `[TRIG 16]`, `[TRIG 9]` = root when KBT = 0. `KBT` (TRACK SETUP) transposes **−24 … +24** semitones on this device. Chromatic playing records in LIVE RECORDING, and an external keyboard plays the active track chromatically when sending on the AUTO channel — even outside CHROMATIC mode.

**MIDI notes:** notes 0–5 (C0–F0) trigger the samples of tracks 1–6; notes 12–60 (C1–C5) play the active track's sample over 49 chromatic steps; program changes 0–95 select patterns 1–96.

### 8. The sequencer

**Patterns:** 16 per bank × 6 banks = 96 per project; a pattern holds six samples plus up to 20 Sample locks, trigs, parameter locks, BPM, length, swing and time signature.

**Selecting:** `[PATTERN]`+`[T1-6]` = bank, `[PATTERN]`+`[TRIG 1-16]` = pattern; the choice must be made within the documented timeout or it is cancelled. Lit `[TRIG]` keys mark patterns with data; the current pattern blinks; a queued pattern flashes until the running pattern ends.

**Pattern control:** `[PLAY]` starts, `[STOP]` stops (send-effect tails continue; double `[STOP]` for a short fade), `[PLAY]` while running pauses/resumes.

**Editing:** GRID RECORDING (`[RECORD]`) and LIVE RECORDING (`[RECORD]`+`[PLAY]`, quantize toggled by double `[PLAY]`). Trig types: note trigs and lock trigs.

**Track setup** (`[FUNC]`+`[TRACK]`): `KBT` keyboard transpose **−24 … +24** · `MOUT` sends NOTE, VELOCITY and TRIG LENGTH to MIDI OUT on the track's channel · `PAD` default note value of pad trigs (also the note sent over MIDI).

**TRIG NUDGE:** hold `[TRIG]`(s) and turn SWING in GRID RECORDING. **RETRIG SETUP** (`[FUNC]`+`[RETRIG]`): `RTE` rate, `LEN` velocity-curve duration, `A.ON` always-on retrig. **TRIG REPEAT:** hold `[TRIG]`+`[RETRIG]`. **TRIG NOTE:** per-trig note, length and velocity.

**QUANTIZE** (`[FUNC]`+`[LOOP]`): `GLOBAL`, `TRACK 1-6`, `APPLY`, `LIVE-REC`. **CLICK** (`[FUNC]`+`[REVERSE]`): `ON/OFF`, `PRE`, `SIG`, `VOL`. **SCALE** (`[FUNC]`+`[PAGE]`): `MODE`, `LEN`, `SCL`, `CHG`.

**Sample locks:** a pattern can swap the sample per trig using up to 20 additional samples beyond the six track samples. **Conditional locks** and **FILL mode** behave as elsewhere in the Elektron sequencer.

**SWING ALL** (`[FUNC]`+`[WAVE]`): a shared swing value for all tracks — `OFF` or **50–80 %**, default `OFF`. When SWING ALL is set to anything other than OFF, the per-track SWING parameter knob controls the SWING ALL value; setting it back to OFF recalls each track's individual SWING value.

Copy/paste/clear and temporary save/reload work at trig, track, page and pattern level, plus pattern **chains**.

### 9. Track related parameters

`PITCH` bipolar −24 … +24 (four octaves, 0 = unchanged; `[FUNC]` jumps whole octaves) · `DECAY` **0–126, INF** · `SAMPLE START` **0–120** · `SAMPLE LENGTH` **0–120**, measured from the start position (changing start also shifts the length position) · `CUTOFF` bipolar **−64 … +63** — negative = low-pass, positive = high-pass · `RESONANCE` **0–127** · `DELAY SEND` OFF, 1–127 · `REVERB SEND` OFF, 1–127 · `LFO SPEED` bipolar −64 … 63 (negative reverses the cycle) · `VOLUME + DIST` 0–127, default 60, higher values add volume and distortion · `SWING` 50 % … 80 % · `CHANCE` 0 % … 100 % (a trig condition overrides CHANCE).

**Parameter tools:** `[FUNC]` while editing jumps to appropriate values; `[BACK]` reverts a change within roughly three seconds, and parameter-lock changes are revertible while the `[TRIG]` key is held. **CONTROL ALL:** hold `[TRACK]` and turn a TRACK PARAMETER knob to change that parameter on **all tracks in the pattern** — also available for track LEVEL/PAN and for the LOOP and REVERSE settings.

**WAVE** (`[WAVE]`): opens SAMPLE ASSIGN; turn counter-clockwise to scroll up, clockwise to scroll down; press the active track's pad (or the `[TRIG]` keys, outside GRID RECORDING) to audition; press LEVEL/DATA to assign. Hold LEVEL/DATA on a folder for a second for **LOAD WHOLE DIR**, which loads up to six samples by filename suffix 1–6 into the matching tracks and fills blanks with the remaining unloaded samples in the folder. The WAVE parameter **cannot** be parameter locked.

**LOOP** (`[LOOP]`): OFF = one-shot per trig; ON = loops continuously between SAMPLE START and SAMPLE LENGTH, with DECAY setting the loop duration. **REVERSE** (`[REVERSE]`): FORWARD or REVERSE playback. Both can be parameter locked.

**LFO menu** (`[LFO]`): `WAV` (Triangle, Sine, Square, Sawtooth, Envelope, Ramp, Random), `MUL`, `DST`, `DEP` (−64.0 … 63.0). **LFO SETUP** (`[FUNC]`+`[LFO]`): `RST` free/free-running vs restart-on-trig, `FDE` fade in/out bipolar, `SPH` start phase 0–127.

### 10. FX parameters

**REVERB:** `REVERB SIZE` 1–127, INF · `REV TONE` bipolar (positive damps lows, negative damps highs).
**DELAY:** `DELAY TIME` in 128th-note divisions relative to BPM (1 = 1/128 … 128 = 1) · `DEL FEEDBACK` 0–198 (high values give infinite/swelling repeats and can get very loud).

### 11–13. CONFIG menu · SAMPLES · STARTUP menu

CONFIG menu, STARTUP menu and shortcuts are reproduced in §6. **Chapter 12 (SAMPLES)** covers: sample format (16-bit/48 kHz/mono) and hash-based file identity; the 1 GB +Drive library with 576 RAM slots and 64 MB project limit; assigning, deleting and unloading samples (RAM folder); and transfers — **Elektron Transfer** over USB (auto-converts to 16-bit/48 kHz mono; playback stops during transfer; set `INP FROM`/`OUT TO` = USB for maximum speed) or **MIDI SDS / Extended SDS** with SDS handshake and the Extended SDS header enabled (`INCOMING` folder).

### 14–16. Shortcuts · Technical information · Credits

The complete shortcut list is in §6, the electrical/hardware/physical specifications in §2 (impedance-balanced outputs, +10 dBu main / +6 dBu headphones, 48 kHz 24-bit DAC, dual-polarity TRS MIDI, Micro-B USB, PSU-4). Credits list Elektron's product design and development, additional design, documentation and sound design teams, plus website, office address and contact information.





