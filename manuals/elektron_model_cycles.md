---
device_id: "elektron_model_cycles"
manufacturer: "Elektron Music Machines MAV AB"
model: "Model:Cycles"
manual_version: "OS 1.13 (updated 2024-10-30)"
---

## 1. Architecture & Signal Flow

Model:Cycles is a six-track FM **groovebox**. It uses the FM engine of the Digitone, radically re-arranged into **six machines** — **Kick, Snare, Metal, Perc, Tone, Chord** — rather than a general-purpose synth engine.

```
6 × FM voice (4 operators per voice)
        |
        +-> 4 macro controls per machine: COLOR, SHAPE, SWEEP, CONTOUR
        |     (each macro sweeps several under-the-hood parameters at once)
        |
        v
   amp envelope (DECAY; GATE mode switches Note-Off / LEN behaviour)
        |
        +-> per-track: PITCH, VOLUME + DIST, PAN, PUNCH (pseudo-comp + distortion)
        |
        +-> DELAY SEND ---> global Delay ---> return --> mixer
        +-> REVERB SEND --> global Reverb --> return --> mixer
                                                            |
                                                            v
                                    MAIN OUT L/R · HEADPHONES · USB audio
```

- **Machines are per track and can be parameter locked**, i.e. a single track can change machine per step. Any machine can be assigned to any track.
- On the **Chord** machine the four FM operators act as individual voices plus a sweeping wavetable for timbral complexity; COLOR = interval mix and osc balance (unison: detune), SHAPE = unison/chord selection, SWEEP = wavetable sweep, CONTOUR = filter cutoff envelope depth.
- For the other machines the manual conveys the COLOR/SHAPE/SWEEP/CONTOUR mappings **only as graphics**; no textual mapping survives in the transcribed manual, so per-machine macro behaviour beyond the Chord machine is not recoverable from text.
- **Per-track LFO**: 7 waveforms (Triangle, Sine, Square, Sawtooth, Envelope, Ramp, Random), adjustable speed multiplier, any modulation destination, bipolar depth (−64.0 … 63.0), reset/fade/start-phase in the LFO SETUP menu. The ENV waveform is one-shot per trig and ignores the RST setting.
- **Data hierarchy:** `+Drive` (non-volatile, holds up to **96 projects** plus a virtually unlimited preset library) → `Project` (96 patterns + general settings; boots to the active project on power-up) → `Pattern` (6 track presets + up to 64 preset-lock slots, i.e. up to **70 presets** per pattern) → 6 banks (A–F) × 16 patterns = **96 patterns per project**.
- A pattern contains: six presets, general trig settings (default pitch, retrig, velocity), parameter settings, delay/reverb FX settings, swing, quantization settings, note trigs, lock trigs, conditional locks, preset locks, machine locks, track length and time signature, BPM, track MIDI on/off, keyboard transpose.
- A preset imported into a pattern becomes an **independent copy** — edits in the pattern never affect the stored +Drive preset.
- **USB is class-compliant** (no drivers): the unit streams both audio and MIDI over USB.

## 2. Physical I/O & Electrical Specs

### Rear connectors

| Port | Direction | Signal | Connector | Level / Notes |
| :--- | :--- | :--- | :--- | :--- |
| DC IN | in | power | barrel, center positive 3.5 × 1.35 mm | **5 V DC, 1 A**. Recommended PSU: **PSU-4/b (5 V DC, 1.2 A)**. |
| USB | bidir | usb_data / audio | usb_b (Micro B, Hi-speed USB 2.0) | Class compliant. Carries MIDI and audio; `USB MODE` selects `A+M` (sound card + MIDI interface) or `MID` (MIDI interface only). |
| MIDI OUT / THRU | out | midi | trs_3_5 (dual polarity) | **3.5 mm TRS to female 5-pin DIN cable supplied.** Port behaviour is switchable: `OUT` or `THRU` (§3). |
| MIDI IN | in | midi | trs_3_5 (dual polarity) | **Accepts any polarity** (Type A and Type B) — no configuration needed. |
| MAIN OUT R / L | out | audio | ts_1_4 / trs_1_4 (1/4" phone) | **Impedance balanced**, main output level **+10 dBu**, output impedance **33 Ω** unbalanced. Mono plug = unbalanced connection. |
| HEADPHONES | out | audio | trs_1_4 (1/4" stereo) | Headphones out level **+6 dBu**, output impedance **1 Ω**. Level ceiling capped by `HP MAX`. |

**TRS MIDI polarity detail (from `GLOBAL > MIDI > PORTS`):**

> **OUT POL** – Output polarity sets the polarity of the MIDI OUT port to accommodate the two different versions of 3.5 mm (Tip/Ring/Sleeve) to female 5 pin DIN cable wiring. **The MIDI IN port accepts any polarity and does not need to be configured.**
> - **STD** – Standard ("Type A", Tip: current sink, Ring: current source, Sleeve: shield)
> - **INV** – Inverted ("Type B", Tip: current source, Ring: current sink, Sleeve: shield)

So: **MIDI IN auto-detects Type A and Type B; MIDI OUT must be set to match the cable in use.**

### Front panel

| Item | Detail |
| :--- | :--- |
| Screen | 128 × 64 pixel LCD |
| LEVEL/DATA | Sets overall volume of active track; menu navigation / value entry. Secondary function = track pan. |
| MAIN VOLUME | Main + headphones volume. Press-and-hold = power on; press-and-hold until countdown finishes = power off (releasing mid-countdown aborts). |
| TRACK PARAMETER knobs | Six parameter encoders; relative encoders that spin endlessly. `[FUNC]` + turn = larger increments. |
| 16 × [TRIG] keys | Trigs/parameter locks; also a 16-note keyboard in CHROMATIC mode. |
| 6 × [T1-6] pads | Velocity-sensitive synthetic rubber pads; trigger the track preset and make the track active. |
| REVERB SIZE / DELAY TIME | Global send-effect controls (secondary: reverb tone / delay feedback). |

### Electrical / physical

| Parameter | Value |
| :--- | :--- |
| D/A converters | 48 kHz, 24-bit |
| Power consumption | 2–4 W depending on LED/LCD brightness |
| Dimensions | W 270 × D 180 × H 39 mm (incl. knobs and feet) |
| Weight | ≈ 0.8 kg (1.8 lbs) |
| Max recommended ambient temperature | +40 °C (+104 °F) |

## 3. Sync, Clock & MIDI Routing Rules

Model:Cycles has **no internal MIDI merger**: incoming MIDI is either acted upon or ignored, and the OUT/THRU jack is a **mode**, not a passive thru.

### SYNC menu (`SETTINGS > MIDI > SYNC`)

| Setting | Behaviour |
| :--- | :--- |
| **CLK IN** | ON → responds to MIDI clock **and MIDI transport** messages from external devices. |
| **CLK OUT** | ON → transmits MIDI clock **and MIDI transport** messages. |
| **PCH IN** | ON → responds to incoming program change messages (to select patterns externally). Channel set in the MIDI CHANNELS menu. |
| **PCH OUT** | ON → sends program change when one pattern changes to another. Channel set in OUT CHAN. |

### Channel assignment

| Setting | Behaviour |
| :--- | :--- |
| **T1-6 IN** | Dedicated receive channel per track for parameter data. `OFF` = no parameter data received via MIDI. |
| **FX IN** | Dedicated receive channel for DELAY and REVERB parameters. `OFF` = none received. |
| **AUTO IN** | Channel for the **AUTO channel**, which addresses the currently active track — lets an external keyboard play whichever track is active. |
| **PCH IN** (channel) | Channel that listens for program change; `AUTO` = use the AUTO channel. Must also be enabled in SYNC. |
| **T1-6 OUT** | Dedicated send channel per track (knob movements). `OFF` = nothing sent. A track must also have `MOUT` checked. |
| **FX OUT** | Send channel for DELAY/REVERB parameters. |
| **PCH OUT** (channel) | Channel used to send program change on pattern change. |

The unit uses the **track-dedicated channels and the AUTO channel** to record external MIDI keyboards/controllers into the sequencer tracks.

### Ports (`SETTINGS > MIDI > PORTS`)

| Setting | Values | Behaviour |
| :--- | :--- | :--- |
| **INP FROM** | `OFF` / `MID` / `USB` / `M+U` | Where MIDI is received from. `OFF` ignores all incoming MIDI; `M+U` listens to DIN **and** USB. |
| **OUT TO** | `OFF` / `MID` / `USB` / `M+U` | Where MIDI is sent. `M+U` **slows USB transfer down to the maximum MIDI DIN speed**. |
| **OUT POL** | `STD` (Type A) / `INV` (Type B) | MIDI OUT TRS polarity; the IN port accepts either. |
| **OUT/THRU** | `OUT` / `THRU` | Whether the MIDI OUT/THRU jack operates as an OUT or a THRU. |

### Filters (`SETTINGS > MIDI > FILTER`)

| Setting | Behaviour |
| :--- | :--- |
| **RCV NOTE** | Enables playing Model:Cycles from an external MIDI keyboard/controller. |
| **RCV CC** | Enables external control of parameters via MIDI **CC/NRPN** data. (The manual documents no NRPN parameter numbers — see §4.) |
| **ENCS** | `INT` = TRACK PARAMETER, FX PARAMETER and LEVEL/DATA knobs affect only the unit and send nothing; `I+E` = knobs also send MIDI to external devices. |

### Note & program-change mapping

| Incoming data | Result |
| :--- | :--- |
| Notes **0–5** (C0–F0) | Trigger the presets of tracks 1–6 respectively (with default channels 1–6), regardless of the active track. |
| Notes **12–60** (C1–C5) | Play the **active** track's preset in its 49 chromatic variations (as CHROMATIC mode). |
| Program change **0–95** | Selects pattern 1–96 (A01–F16). |
| Notes on the **AUTO channel** | Play the active track's preset chromatically; forwarded to MIDI OUT when the track's `MOUT` is checked. |

### Loop & double-clock hazards

- **`OUT/THRU` in THRU mode is a menu setting.** Switching it to OUT while the unit sits in a MIDI chain silently turns a thru path into a second transmitter — the classic silent loop source.
- **`INP FROM`/`OUT TO` = `M+U` with USB and DIN both connected to the same host/interface** makes every message arrive twice (double notes, doubled CC ramps, doubled clock). Choose one transport, or accept the documented USB slowdown.
- **Both ends running `CLK OUT` + `CLK IN`** creates a two-master situation; enable only one clock direction.
- **`PCH OUT` and `PCH IN` both enabled between two Elektron units** creates a program-change ping-pong on every pattern switch.
- `OUT POL` mismatch on the **OUT** side produces unreadable MIDI on the receiving device, while the IN side is polarity-agnostic — which is why a one-directional connection can work while the return path fails.

## 4. MIDI CC & NRPN Reference Table

Appendix A prints **Control Change numbers only as the "CC MSB" column** — no LSB pairs, no value ranges, and **no NRPN parameter numbers**. All rows are transcribed below; "Range / Values" states what the manual prints plus the MIDI-wide 0–127 value range, which the manual does not override.

### A.1 TRACK PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 3 | - | Note | CC MSB (value 0–127) | Appendix A.1 |
| 94 | - | Mute | CC MSB (value 0–127) | Appendix A.1 |
| 95 | - | Track level | CC MSB (value 0–127) | Appendix A.1 |
| 10 | - | Pan | CC MSB (value 0–127) | Appendix A.1 |
| 65 | - | Pitch | CC MSB (value 0–127) | Appendix A.1 |
| 80 | - | Decay Time | CC MSB (value 0–127) | Appendix A.1 |
| 16 | - | Color | CC MSB (value 0–127) | Appendix A.1 |
| 17 | - | Shape | CC MSB (value 0–127) | Appendix A.1 |
| 18 | - | Sweep | CC MSB (value 0–127) | Appendix A.1 |
| 19 | - | Contour | CC MSB (value 0–127) | Appendix A.1 |
| 12 | - | Delay Send | CC MSB (value 0–127) | Appendix A.1 |
| 13 | - | Reverb Send | CC MSB (value 0–127) | Appendix A.1 |
| 7 | - | Volume + Dist | CC MSB (value 0–127) | Appendix A.1 |
| 15 | - | Swing | CC MSB (value 0–127) | Appendix A.1 |
| 14 | - | Chance | CC MSB (value 0–127) | Appendix A.1 |
| 70 | - | Machine Selection | CC MSB (value 0–127) | Appendix A.1 |

### A.2 PLAYBACK PARAMETERS

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 66 | - | Punch | CC MSB (value 0–127) | Appendix A.2 |
| 67 | - | Gate | CC MSB (value 0–127) | Appendix A.2 |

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

**NRPN note:** the only mention of NRPN in the whole manual is the `RCV CC` filter description ("control Model:Cycles parameters from an external MIDI device sending CC/NRPN data"). No NRPN parameter-number table is published, so none is reconstructed here.

### Modulation destinations (Appendix B — not CC numbers, but the valid targets for CC/LFO work)

**LFO destinations:** Pitch · Fine Tune · Decay · Color · Shape · Sweep · Contour · Delay Send · Reverb Send · Volume + Distortion · Pan · Punch · Gate

**Velocity destinations:** Pilot · Fine Tune · Decay · Color · Shape · Sweep · Contour · Delay Send · Reverb Send · Volume + Distortion · Pan · Punch · Gate · LFO Speed · LFO Mult · LFO Fade · LFO Wave · LFO Start Phase · LFO Trig Mode · LFO Depth

(As printed; "Pilot" appears in the velocity list where the LFO list reads "Pitch".)

## 5. MIDI Implementation Matrix

Model:Cycles ships **no printed MIDI implementation chart**. This matrix is derived strictly from explicit statements in the manual; anything not stated is marked as such rather than filled in.

| Function | Transmit | Receive | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | 1–16 per track / FX / PCH, set in OUT CHAN | 1–16 per track / FX / PCH, set in IN CHAN | AUTO channel addresses the active track |
| Note On / Off | O — `MOUT` checked on the track (pads, trig keys, sequencer) | O — `RCV NOTE` active | Notes 0–5 = tracks 1–6; notes 12–60 = active track chromatically |
| Velocity | O — sequencer NOTE/VEL/LEN data over MIDI | Not stated | Pads are velocity sensitive; incoming velocity response is not documented |
| Pitch bend | Not documented | Not documented | |
| Aftertouch | Not documented | Not documented | |
| Control Change | O — when `ENCS` = `I+E` and the track's `MOUT` is checked | O — `RCV CC` active | Full CC list in §4 |
| NRPN | Not documented | Only referenced generically by `RCV CC` ("CC/NRPN data"); **no NRPN numbers published** | |
| Program Change | O — `PCH OUT` on, on pattern change | O — `PCH IN` on; PC 0–95 selects patterns 1–96 | Channel = PCH OUT / PCH IN setting |
| Bank Select | Not documented | Not documented | |
| MIDI Clock | O — `CLK OUT` on | O — `CLK IN` on | |
| Transport (start/stop/continue) | O — `CLK OUT` on | O — `CLK IN` on | Bundled with clock in the manual's wording |
| Song Position Pointer | Not documented | Not documented | |
| System Exclusive | O — backup project/pattern data | O — backup receive; **OS upgrade via SysEx transfer mode** | USB MIDI transfer is **not** possible when upgrading from the STARTUP menu |
| Local On/Off | X (no such message) | X | `ENCS = INT` is a partial "local-only" mode for the knobs |
| All Notes Off / Active Sense / Reset | Not documented | Not documented | |

## 6. Global Settings & Key Button Combos

### CONFIG menu (`[SETTINGS]`)

| Sub-menu | Contents |
| :--- | :--- |
| **12.1 PATTERN** | RENAME (opens NAMING menu) · SAVE (needs the project saved at least once first; also `[FUNC]` + `[SETTINGS]` held 1 s) · RELOAD (from +Drive) · CLEAR |
| **12.2 PROJECT** | Save, load, rename, clear and manage the 96 projects |
| **12.3 MIDI** | SYNC, IN CHAN, OUT CHAN, PORTS, FILTER — see §3 |
| **12.4 AUDIO** | HP MAX, INT OUT, TRK OUT, DEL OUT, REV OUT, USB GAIN |
| **12.5 BACKUP** | Send/receive project or pattern data as **SysEx** via MIDI or USB (requires Elektron Transfer) |
| **12.6 UPGRADE** | Standard OS upgrade, or **SysEx transfer mode** |
| **12.7 DEVICE** | USB MODE, LCD, LED, CONTRAST |

**AUDIO sub-menu in detail:**

| Setting | Values | Meaning |
| :--- | :--- | :--- |
| **HP MAX** | level ceiling | Limits headphone volume independently of MAIN OUT (shown as a headphone symbol while turning MAIN VOLUME). |
| **INT OUT** | `OFF` / `AUT` / `ON` | Internal audio to MAIN OUT + HEADPHONES. `AUT` mutes internal audio when audio is being sent/received over USB. |
| **TRK OUT** | per-track toggle (`[T1-T6]`) | Whether each track contributes to MAIN OUT, HEADPHONES and USB. |
| **DEL OUT** | on/off | Whether the delay contributes to MAIN OUT, HEADPHONES and USB. |
| **REV OUT** | on/off | Whether the reverb contributes to MAIN OUT, HEADPHONES and USB. |
| **USB GAIN** | 0 dB … +18 dB | Gain of audio arriving **from** the USB host (affects only the analog MAIN/HEADPHONES path). |

**DEVICE sub-menu:** `USB MODE` = `A+M` (sound card **and** MIDI interface) or `MID` (MIDI interface only) · `LCD` brightness `LOW/MID/MAX` · `LED` brightness `LOW/MID/MAX` · `CONTRAST` 1–9.

### STARTUP menu — hold `[FUNC]` at power-on

| Key | Function |
| :--- | :--- |
| `[TRIG 1]` | EXIT the STARTUP menu |
| `[TRIG 2]` | **EMPTY RESET** — erases all patterns; +Drive data intact |
| `[TRIG 3]` | **FACTORY RESET** — overwrites and re-initialises the active RAM project *and* +Drive project slot 1. Save your project to a slot **higher than 1** first. |
| `[TRIG 4]` | **OS UPGRADE** via SysEx (for when the normal UPDATE menu cannot be used). `USB MIDI transfer is not possible` in this mode — use the MIDI IN port. |
| `[PATTERN]` + `[TRACK]` + `[TRIG 3]` | **Total +Drive reformat + factory reset** — wipes every preset and pattern, restoring factory content only. |

### Key shortcuts (chapter 14, complete)

| Area | Shortcut | Action |
| :--- | :--- | :--- |
| General | `[FUNC]`+`[RECORD]` / `[FUNC]`+`[PLAY]` / `[FUNC]`+`[STOP]` | Copy / Clear / Paste (action depends on the active page or mode) |
| General | `[FUNC]`+`[RETURN]` (hold 1 s) | Toggle fixed velocity on/off |
| Track/pattern/bank | `[TRACK]`+`[T1-6]` | Select a track **without** triggering its preset |
| Track/pattern/bank | `[T1-6]` | Select a track **and** trigger its preset |
| Track/pattern/bank | `[PATTERN]`+`[TRIG 1-16]` | Select pattern |
| Track/pattern/bank | `[PATTERN]`+`[T1-6]` | Select bank A–F |
| Presets | `[TRACK]`+`[RECORD]` / `[STOP]` / `[PLAY]` | Copy / paste / clear track preset |
| Naming | `[FUNC]`+turn LEVEL/DATA | Choose a letter |
| Naming | `[FUNC]`+press LEVEL/DATA | Toggle upper/lower case |
| Saving | `[FUNC]`+`[SETTINGS]` (short) | Temporary-save the active pattern |
| Saving | `[FUNC]`+`[PATTERN]` (short) | Temporary-reload the active pattern |
| Saving | `[FUNC]`+`[SETTINGS]` (long) | Save pattern to project |
| Saving | `[FUNC]`+`[PATTERN]` (long) | Reload pattern from project |
| Menu access | `[FUNC]`+`[PUNCH]` | QUANTIZE menu |
| Menu access | `[FUNC]`+`[GATE]` | CLICK menu |
| Menu access | `[FUNC]`+`[RETURN]` | PAD SETUP menu (the manual also refers to this key as `[BACK]`) |
| Menu access | `[FUNC]`+`[LFO]` | LFO SETUP menu |
| Menu access | `[FUNC]`+`[TRACK]` | TRACK SETUP menu |
| Menu access | `[FUNC]`+`[RETRIG]` | RETRIG SETUP menu |
| Menu access | `[FUNC]`+`[PAGE]` | Pattern/track SCALE menu |
| Sequencer | `[FUNC]`+`[TEMPO]` | Tap tempo |
| Sequencer | `[TRACK]`+turn LEVEL/DATA | Move all trigs one whole step left/right (GRID RECORDING) |
| Sequencer | `[TRIG]` (hold)+`[RETRIG]` | Open TRIG REPEAT menu and enable retrig for that trig (GRID RECORDING) |
| Sequencer | `[FUNC]`+`[GATE]` (long) | Toggle click on/off |
| Recording | `[RECORD]`+`[PLAY]` | Start LIVE RECORDING |
| Recording | `[RECORD]`+`[PLAY]` twice | Toggle quantized LIVE RECORDING |
| Recording | `[TRIG]`+`[PLAY]` | Remove parameter locks in the TRIG NOTE menu on a trig (GRID RECORDING) |
| Mutes | `[FUNC]`+`[T1-6]` | Mute/unmute tracks |
| Fill | hold `[PAGE]` | FILL mode while held |
| Fill | `[TRACK]`+`[PAGE]` | Latch/unlatch FILL mode |
| Sounds | `[TRACK]`+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear active track's Sound |
| Patterns | `[FUNC]`+`[RECORD]`/`[STOP]`/`[PLAY]` (not in GRID RECORDING) | Copy/paste/clear the pattern's sequencer data |
| Patterns | `[PATTERN]`+`[TRIG]` then `[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear the selected pattern |
| Tracks | `[FUNC]`+`[RECORD]`/`[STOP]`/`[PLAY]` (in GRID RECORDING) | Copy/paste/clear active track's sequencer data |
| Pages | `[PAGE]`+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear active page's sequencer data |
| Trigs | hold `[TRIG]`(s)+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy/paste/clear selected trig(s) |
| Trigs | hold `[TRIG]` + turn the knob of a locked parameter + `[PLAY]` | Clear a specific parameter lock on that trig |

## 7. Complete Manual Reference

### 1. Introduction / conventions

Key names appear in brackets (`[PLAY]`); knobs as `LEVEL/DATA`; LEDs as `<PATTERN PAGE>`; menus as `SETTINGS > MIDI`; parameter names and settings in CAPITALS. Underlined panel text marks `[FUNC]` secondary functions. A bird icon marks tips.

### 2. The Model:Cycles

A groovebox in the full sense: it makes a wide sound palette **without samples**, using FM — specifically the Digitone FM engine, re-arranged into six machines (Kick, Snare, Metal, Perc, Tone, Chord). Each machine is a unique mapping of the engine with four macro controls (COLOR, SHAPE, SWEEP, CONTOUR) that move several hidden parameters at once, balancing one-knob-per-function immediacy with depth. Manual copyright © 2024 Elektron Music Machines MAV AB; written for OS 1.13, last updated 2024-10-30.

### 3. Panel layout and connectors

**Front panel controls (as printed):** LEVEL/DATA (track volume; menus; secondary = pan) · Screen · `[TEMPO]` (secondary = tap) · `[MACHINES]` (secondary = PRESET menu) · `[PUNCH]` (pseudo-compression + distortion; secondary = QUANTIZE) · `[GATE]` (gate mode; secondary = CLICK) · TRACK PARAMETER knobs (`[FUNC]`+turn = larger increments) · MAIN VOLUME (press-hold to power on; press-hold through countdown to power off) · REVERB SIZE (secondary = reverb tone) · DELAY TIME (secondary = delay feedback) · `[PAGE]` (<PATTERN PAGE> LEDs show page count/active page; secondary = SCALE menu; also activates Fill mode when not in GRID RECORDING) · `[TRIG]` keys (trigs, parameter locks, pattern select with `[TRACK]`/`[PATTERN]`/`[T1-6]`, keyboard in CHROMATIC mode; lit red = trig, flashing red = parameter lock) · `[T1-6]` pads (trigger + activate track; secondary = mute; `[PATTERN]`+`[T1-6]` = bank A–F) · `[TRACK]` (select track without triggering; secondary = TRACK SETUP) · `[PATTERN]`+`[TRIG 1-16]` = pattern; secondary = reload active pattern · `[RETRIG]` (hold + `[T1-6]` retrigs; secondary = RETRIG SETUP; `[TRIG]`+`[RETRIG]` = TRIG REPEAT) · `[FUNC]` (secondary-function modifier) · `[LFO]` (secondary = LFO SETUP) · `[RECORD]` (GRID; `[RECORD]`+`[PLAY]` = LIVE; double `[PLAY]` = quantized LIVE; secondary = copy) · `[PLAY]` (start; press again = pause; secondary = clear) · `[BACK]` (up one menu level; revert parameter changes; secondary = PAD CONFIGURATION) · `[STOP]` (secondary = paste) · `[SETTINGS]` (CONFIG menu: patterns, projects, MIDI, device config, OS updates; secondary = save pattern).

**Rear connectors:** DC IN (PSU-4), USB (Micro B, class compliant), MIDI OUT/THRU and MIDI IN (3.5 mm TRS to female 5-pin DIN cables included), MAIN OUT R/L (1/4", unbalanced mono plug or balanced TRS), HEADPHONES (1/4" stereo). Full electrical detail in §2.

**Setting up:** place on a stable surface with room for cabling, switch all devices off before connecting, then power up.

### 4. Quick start

4.1 Playing the factory patterns · 4.2 playing a preset chromatically · 4.3 muting tracks · 4.4 setting the tempo · 4.5 loading a preset to a track · 4.6 editing parameters (turn TRACK PARAMETER knobs; `[FUNC]`+turn for coarse steps).

### 5. Overview

**+Drive** = non-volatile storage, up to 96 projects plus a virtually unlimited preset library available to all projects. **Project** = 96 patterns + general settings; the loaded project *is* the active working state and is what the unit boots into. **Patterns** = 16 per bank × 6 banks; each holds up to 70 presets (6 track presets + 64 preset-lock slots), trigs, parameter locks, BPM, length, swing and time signature. **Presets** = a collection of track parameter settings stored in the +Drive Sound library; an imported preset becomes an independent copy inside the pattern.

**Sequencer tracks:** six tracks, each triggering/controlling one preset plus preset-locked presets and all track parameters. Every track can also **send its sequencer data** out over MIDI/USB (`MOUT`): note, note length and velocity. Any MIDI channel can be assigned to a track and several tracks may share a channel — on parameter conflicts the **lowest-numbered track wins**.

**Sound architecture:** six audio voices plus two send effects (delay and reverb); the signal exits through the delay/reverb returns into the mixer.

### 6. Interacting with the unit

Main screen shows current bank/pattern, active track, track pan, track level and pattern name. Navigate with LEVEL/DATA (turn to browse, press to select/open); `[BACK]` steps up (hold `[BACK]` in the preset browser to jump to the top). Parameter editing uses the TRACK PARAMETER knobs.

`[FUNC]` combinations: hold `[FUNC]`, then short-press the second key. Copy = `[FUNC]`+`[RECORD]`, paste = `[FUNC]`+`[STOP]`, clear = `[FUNC]`+`[PLAY]`; repeating a paste/clear combination undoes it. **The clipboard holds one item only** — you cannot hold a trig and a pattern at the same time.

NAMING menu: turn LEVEL/DATA to move between character positions, `[FUNC]`+turn to pick a character, `[FUNC]`+`[BACK]` deletes the character before the cursor, then press LEVEL/DATA and choose YES / ABORT / EDIT. Copy/paste/clear work inside the NAMING menu too, and repeating paste/clear undoes.

Class-compliant USB: no drivers needed; audio and MIDI stream directly to/from computers, phones and tablets. Backups use **Elektron Transfer** (Windows/macOS, from the Elektron support site): connect USB, select the device's USB MIDI port(s) on the CONNECTION page, then drag and drop projects/presets between device and computer on the EXPLORE page.

### 7. Model:Cycles controls

`[TRIG]` keys place trigs, play chromatically, select patterns with `[PATTERN]`, and indicate trig positions. LEVEL/DATA, MAIN VOLUME and PARAMETER knobs are **relative encoders** that spin endlessly. The `[T1-6]` pads are velocity-sensitive synthetic rubber; pressing one triggers the track preset and makes it active.

**PAD/VEL menu** (`[FUNC]`+`[BACK]`): `FIX` fixed pad velocity (1–127, or OFF for dynamic) · `VDEP` volume (amp) velocity-modulation depth (0–127) · `DST` velocity modulation destination · `DDEP` destination depth, bipolar (−64.0 … 63.0, 0 = none). Holding `[FUNC]`+`[BACK]` for a second toggles fixed velocity.

**Key behaviour:** the track-selection pads behave as radio buttons — exactly one track is active. `[FUNC]`, `[TRACK]`, `[PATTERN]` and `[RETRIG]` are almost always used in combination with another key.

**Chromatic mode** (the default mode): leave GRID/LIVE RECORDING, select the track with `[TRACK]`+`[T1-6]`, then play `[TRIG]` keys — `[TRIG 1]`…`[TRIG 16]` span 16 semitones and `[TRIG 9]` plays the root note when KBT = 0. Transpose with `KBT` in the TRACK SETUP menu (**−60 … +60** semitones). Chromatic notes can be recorded in LIVE RECORDING. An external keyboard plays the preset chromatically when it transmits on the AUTO channel — and that works even when the unit is not in CHROMATIC mode.

**External MIDI note mapping:** notes 0–5 (C0–F0) trigger tracks 1–6; notes 12–60 (C1–C5) play the active track in 49 chromatic steps; program changes 0–95 select patterns 1–96.

### 8. Presets

Each track holds one preset; pressing `[T1-6]` plays it, `[TRIG]` keys play it chromatically. A preset lives in the +Drive library and is managed through the PRESET menu: FILE menu, FOLDER menu, SAVE menu, load-to-track-from-+Drive, save-to-+Drive, and a LOCKS folder for preset locks.

### 9. The sequencer

**Patterns:** 16 per bank, 6 banks = 96 per project; contents listed in §1. Pattern switching is seamless and also possible via program change; pattern copy/clear can be performed without leaving the active pattern.

**Selecting:** `[PATTERN]` then `[T1-6]` chooses a bank, then `[TRIG 1-16]` chooses a pattern; you must choose within **four seconds** or the change is cancelled (a screen message counts the timeout). Lit `[TRIG]` keys mark patterns containing data; the current pattern's key blinks; a queued pattern flashes its position until the running pattern ends.

**Pattern control:** `[PLAY]` starts, `[STOP]` stops (delay/reverb tails keep ringing; press `[STOP]` twice quickly for a short fade-out of the send effects). Pressing `[PLAY]` while running pauses; pressing again resumes. `<PATTERN PAGE>` LEDs show page count and the currently playing page.

**Editing:** GRID RECORDING (`[RECORD]`) and LIVE RECORDING (`[RECORD]`+`[PLAY]`, quantization toggled by a double `[PLAY]`). Trig types: **note trigs** (play the preset) and **lock trigs** (parameter locks without a note).

**Track setup** (`[FUNC]`+`[TRACK]`): `KBT` keyboard transpose (−60 … +60) · `MOUT` sends NOTE, VELOCITY and TRIG LENGTH to MIDI OUT on the track's channel (when checked, pads, trig keys in CHROMATIC mode, mutes, TRACK PARAMETER/FX knobs and forwarded AUTO-channel notes all send MIDI, while the sequencer data still plays the internal preset) · `PAD` default note value of pad trigs (also the MIDI note the pad sends).

**TRIG NUDGE:** in GRID RECORDING, hold `[TRIG]`(s) and turn SWING to offset micro timing.

**RETRIG SETUP** (`[FUNC]`+`[RETRIG]`): `RTE` retrig rate (1/1, 1/2, 1/3, 1/4, 1/5, 1/6, 1/8, 1/10, 1/12, 1/16, 1/20, 1/24, 1/32, 1/40, 1/48, 1/64, 1/80 — 1/16 = one trig per step, 1/12 or 1/24 for triplets) · `LEN` duration of the retrig velocity curve (0,125 … INF) · `A.ON` retrig always on when the track pad is pressed. Retrigs are stored per track in the active pattern. **TRIG REPEAT:** hold `[TRIG]` + `[RETRIG]` to open it and enable repeat for that trig.

**TRIG NOTE menu:** default note pitch, length and velocity per trig (the data `MOUT` transmits).

**QUANTIZE menu** (`[FUNC]`+`[PUNCH]`): `GLOBAL` and `TRACK 1-6` correct unquantized trigs towards the grid in real time; `APPLY` makes it permanent and resets both values to 0; `LIVE-REC` quantizes live-recorded trigs (`[RECORD]`+double `[PLAY]` toggles it).

**CLICK menu** (`[FUNC]`+`[GATE]`): `ON/OFF`, `PRE` (one-bar preroll, LIVE RECORDING only), `SIG` time signature, `VOL`.

**SCALE menu** (`[FUNC]`+`[PAGE]`): `MODE` PATTERN or TRACK · `LEN` step length · `SCL` 1/8X, 1/4X, 1/2X, 3/4X, 1X, 3/2X, 2X (2X raises base resolution to 32nd notes; 3/4X helps with triplets) · `CHG` change length (OFF = INF in TRACK mode, = LEN in PATTERN mode). Extending pattern length auto-copies existing pages.

**Sequencer features:** parameter locks (hold `[TRIG]` + turn a knob) · preset locks (up to 64 extra presets per pattern) · machine locks (`[TRIG]` + `[MACHINES]` twice opens the machine menu for that trig) · conditional locks · FILL mode · copy/paste/clear at trig/track/page/pattern level · temporary save/reload · pattern **chains**.

### 10. Track related parameters

`PITCH` bipolar −24 … +24 (four octaves, 0 = unchanged) · `DECAY` amp decay length 0–127 · `COLOR`, `SHAPE`, `SWEEP`, `CONTOUR` (machine-dependent macros) · `DELAY SEND` OFF, 1–127 · `REVERB SEND` OFF, 1–127 · `LFO SPEED` bipolar −64 … 63 (negative = reverse cycle; 8/16/32 give straight-beat sync) · `VOLUME + DIST` 0–127, default **60**, higher values add volume and distortion · `SWING` 50 % … 80 %, default 50 % · `CHANCE` 0 % … 100 %, default 100 % (conditional locks override CHANCE).

`PUNCH` (`[PUNCH]`) adds pseudo-compression + distortion (accent-like) and can be parameter locked. `GATE` (`[GATE]`): OFF = envelope goes straight to decay and ignores Note Off and LEN; ON = envelope held at maximum until pad release or LEN, then decays.

**LFO menu** (`[LFO]`): `SPD` speed · `WAV` Triangle, Sine, Square, Sawtooth, Envelope, Ramp, Random · `MUL` multiplier (X-prefixed values follow the current tempo; others use a fixed 120 BPM) · `DST` destination (hold `[LFO]` + turn a TRACK PARAMETER knob to assign) · `DEP` −64.0 … 63.0. LFO menu parameters can be parameter locked. The ENV waveform is one-shot per trig (RST ignored) and can be used for slower attacks (GATE on, FIX off, WAV ENV, MUL x1, DST DIST, DEP −64, where SPEED/MUL set attack length).

**LFO SETUP** (`[FUNC]`+`[LFO]`): `RST` free-running (OFF, default) or restart on trig (ON) · `FDE` fade in/out, bipolar −64 … 63 (positive = fade out) · `SPH` start phase 0–127 (0 = cycle start, 64 = centre). **These cannot be parameter locked.**

### 11. FX parameters

**REVERB:** `REVERB SIZE` 1–127, INF · `REV TONE` bipolar −64 … 63 (positive damps lows, negative damps highs; accessed with `[FUNC]`+turn REVERB SIZE).

**DELAY:** `DELAY TIME` 1.00–128.00, relative to BPM in 128th notes — 1 = 1/128, 2 = 1/64, 3 = 1/64., 4 = 1/32, 6 = 1/32., 8 = 1/16, 12 = 1/16., 16 = 1/8, 24 = 1/8., 32 = 1/4, 48 = 1/4., 64 = 1/2, 96 = 1/2., 128 = 1 · `DEL FEEDBACK` 0–198 (high settings give infinite/swelling delays and can get very loud; accessed with `[FUNC]`+turn DELAY TIME).

### 12. CONFIG menu · 13. STARTUP menu · 14. Shortcuts

See §6 — the CONFIG menu (PATTERN, PROJECT, MIDI, AUDIO, BACKUP, UPGRADE, DEVICE), the STARTUP menu (destructive resets + SysEx OS upgrade) and the full shortcut table are reproduced there.

### 15. Technical information · 16. Credits

See §2 for the electrical, hardware and physical specifications (impedance-balanced outputs, +10 dBu main / +6 dBu headphones, 48 kHz 24-bit DAC, dual-polarity TRS MIDI, Micro-B USB, PSU-4/b). Product design and development, additional design, documentation and preset sound design are credited to the Elektron team; contact information, office address and website are listed in the printed manual.






