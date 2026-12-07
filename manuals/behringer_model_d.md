---
device_id: "behringer_model_d"
manufacturer: "Behringer"
model: "Model D"
manual_version: "Quick Start Guide V 7.0 (71 pages, 12 languages; the English body is the panel guide on pp. 12-13, 'Getting started' on p. 30, the SysEx tables on p. 42 and the specifications on pp. 65-66)"
---

## 1. Architecture & Signal Flow

The Model D is a **monophonic analogue** synthesizer that reproduces the Minimoog voice in a desktop case that
also fits a Eurorack rack. There is **no menu, no display and no patch memory**: every sound parameter is the
physical position of a knob or switch, and nothing about the sound can be recalled by MIDI.

```
  OSC 1 ─┐
  OSC 2 ─┤                      ┌── FILTER (ladder, 24 dB/oct)  ── LOUDNESS CONTOUR ── OUTPUT SECTION ── MAIN
  OSC 3 ─┼──► MIXER (5 sources) ─┤   low-pass OR high-pass           (A / D / S)       (volume, mute)
  NOISE ─┤     + OVERLOAD LED    │   cutoff, emphasis, contour
  EXT IN ─┘                      └── FILTER CONTOUR (A / D / S) ──► MOD SOURCES
       ▲                                                                  │
       │ (nothing plugged in: main output is fed back here)               │
       └──────────── internal feedback path ───────────────────────────────┘

  LFO (tri/square, 0.05-200 Hz) ─┐
  OSC 3 or FILTER EG ────────────┴──► MOD MIX ──► MOD DEPTH ──► oscillators / filter (via the two MOD switches)
```

- **Three voltage-controlled oscillators** (0.1 Hz - 20 kHz in six overlapping ranges, 32'/16'/8'/4'/2'/LO), each
  with six wave shapes (triangular, triangular/saw, saw, square, wide pulse, narrow pulse; OSC 3 gets a reverse
  saw instead of triangular/saw). **OSC 3 can be uncoupled from the keyboard** (`OSC 3 CONTROL`), which is what makes
  it usable as a second modulation source.
- **One ladder filter, 24 dB/octave, switched low-pass *or* high-pass** - there is no 12 dB mode and no band-pass.
  Cutoff, emphasis (resonance) and amount of contour are knobs; the **two KEYBOARD CONTROL switches** give 0, 1/3,
  2/3 or full key tracking.
- **Two contours, each Attack / Decay / Sustain**, with a **DECAY switch per contour**: with it ON the contour
  releases over the decay time, with it OFF it drops immediately on release. The filter contour appears at the
  `FILT CONT` jack, the loudness contour at `LOUD CONTOUR`, so either can drive something else.
- **One LFO** (triangular or square, 0.05-200 Hz, up to 300 Hz with external CV) and a **modulation mixer**: the
  sources are OSC 3 *or* the filter envelope on one side and noise/external modulation *or* the LFO on the other,
  mixed by `MOD MIX` and scaled by `MOD DEPTH` (the mod wheel does the same thing over MIDI).
- **Mixer of five sources** - OSC 1, 2, 3, noise (white or pink) and the external input - each with an on/off
  switch and a volume, plus an **OVERLOAD LED** that lights when the mix saturates.
- **Output section**: main volume, headphone volume, a **mute switch** and an **A-440 test-tone switch**. The main
  audio leaves at `MAIN` (3.5 mm) on the front and at `MAIN OUTPUT HIGH` / `LOW` (1/4") on the rear.
- **No presets at all.** There is no program memory, so a "patch" is a photograph of the panel; the only stored
  settings are the MIDI/global ones in the SysEx table (§4).

## 2. Physical I/O & Electrical Specs

Unlike most manuals in this repo, this one prints a **complete specification table** with levels, impedances and
voltages. The numbers below are transcribed from it.

### Specification page (verbatim)

| Item | Value |
| :--- | :--- |
| Number of voices | Monophonic |
| Type | Analog |
| Oscillators | 3 (0.1 Hz to 20 kHz in 6 overlapping ranges) |
| LFO | 1 (0.05 Hz to 200 Hz, up to 300 Hz with external CV input) |
| VCF | 1 switchable low pass or high pass (24 dB/octave slope) |
| Envelopes | VCA, VCF |
| MIDI In/Thru | 5-pin DIN / 16 channels |
| USB (MIDI) | USB 2.0, type B |
| High output | 1/4" TS, unbalanced, max. 0 dBu |
| High output impedance | 1.2 kOhm |
| Low output | 1/4" TS, unbalanced, 30 dB below high output |
| Low output impedance | 1 kOhm |
| Headphones | 3.5 mm TRS, unbalanced, max. -3.5 dBu |
| Headphones output impedance | 8 Ohm |
| USB | Class compliant USB 2.0, type B |
| Supported operating systems | Windows XP or higher; Mac OS X 10.6.8 or higher |
| LFO triangular output | 3.5 mm TS, +/-2 V |
| LFO square output | 3.5 mm TS, +/-2 V |
| Mixer output | 3.5 mm TS, max. 0 dBu |
| Filter contour output | 3.5 mm TS, 0 to +4 V |
| Loudness contour output | 3.5 mm TS, 0 to +4.6 V |
| Main audio output (3.5 mm) | max. 0 dBu |
| Power | External power adaptor 12 V DC, 1000 mA |
| Power consumption | 7 W max. |
| Operating temperature | 5 to 45 degrees C (41 to 113 F) |
| Dimensions (H x W x D) | 90 x 374 x 136 mm (3.5 x 14.7 x 5.4") |
| Module width | 70 HP |
| Weight | 1.7 kg (3.7 lbs) |
| Shipping weight | 2.7 kg (6.0 lbs) |

Knob ranges the same page prints: `TUNE` -2 to +2; `GLIDE` 0 to 10; `MOD DEPTH` 0 to 10; `LFO RATE` 0 to 10;
`RANGE` LO, 32', 16', 8', 4', 2'; `FREQUENCY` (OSC 2 and 3) -7 to +7; all mixer volumes 0 to 10; `CUTOFF` -4 to +4;
`EMPHASIS` 0 to 10; `AMOUNT OF CONTOUR` 0 to 10.

### Front patch points (3.5 mm, Eurorack format)

The owner confirms the front jacks are **Eurorack spec**. The manual prints the voltages above, so this manual
records them per jack instead of collapsing them into one "line level".

| Jack | Direction | Signal | Printed range / behaviour |
| :--- | :--- | :--- | :--- |
| `MOD SOURCE` | in | CV | external modulation source; **with nothing plugged in the internal noise generator is the source** |
| `OSC 1V/OCT` | in | CV | 1 V per octave on all three oscillators |
| `LFO CV` | in | CV | controls the LFO frequency |
| `CUT CV` | in | CV | controls the filter cutoff frequency |
| `FC GATE` | in | gate | external trigger for the **filter** contour |
| `LC GATE` | in | gate | external trigger for the **loudness** contour |
| `LOUD CV` | in | CV | controls the loudness contour |
| `EXT` | in | audio | line-level external audio source, 3.5 mm; **with nothing plugged in the main output is internally connected here** (see the feedback caution) |
| `LFO TRI` / `LFO SQR` | out | CV | +/-2 V each |
| `MIX` | out | audio | the mixer output, max. 0 dBu |
| `FILT CONT` | out | CV | the filter contour, 0 to +4 V |
| `LOUD CONTOUR` | out | CV | the loudness contour, 0 to +4.6 V |
| `MAIN` | out | audio | main output on 3.5 mm TRS, max. 0 dBu |
| `PHONES` | out | audio | 3.5 mm TRS, max. -3.5 dBu, 8 Ohm |

### Rear panel

| Socket | Documented as |
| :--- | :--- |
| `MAIN OUTPUT HIGH` | 1/4" mono line-level output, max. 0 dBu, 1.2 kOhm |
| `MAIN OUTPUT LOW` | 1/4" mono instrument-level output, 30 dB below HIGH, 1 kOhm |
| `MIDI IN` | 5-pin DIN, receives |
| `MIDI THRU` | 5-pin DIN, **a real hardware thru** (passes what arrives at MIDI IN) |
| `USB` | USB 2.0 type B, class-compliant USB-MIDI in and out |
| `MIDI CHANNEL` | 4 DIP switches, 1-16 (see the printed table on p. 15) |
| `DC INPUT` | 12 V DC adaptor input |
| `POWER` | mains switch |

- **The two rear outputs are both mono, "not left/right"** - the manual says so twice, so a stereo image has to be
  built from two Model D units or from `MAIN` plus processing.
- **A wording conflict worth knowing:** the panel guide calls the rear outputs "1/4" **TRS** outputs" while the
  specification page calls them "1/4" **TS**, unbalanced". The spec table wins in this manual's §2 table, and the
  class models them as TS with the conflict recorded.
- **Owner-confirmed (2026-12-07):** the unit is in its **desktop enclosure as shipped**, so the rear 1/4" outputs,
  the MIDI DIP switches and the DC input are all in use. Fitting it into a Eurorack case removes the rear outputs
  and the DIP switches, and then `MAIN` (3.5 mm) becomes the output and the MIDI channel can only be set by SysEx -
  the manual states this in the `MIDI CHANNEL` and `MAIN` entries.
- The front 3.5 mm outputs carry **control voltages, not just audio** (`LFO TRI/SQR`, `FILT CONT`,
  `LOUD CONTOUR`), so patching one into a line input is a level and impedance mismatch, not a signal.

## 3. Sync, Clock & MIDI Routing Rules

- **There is no clock of any kind** - no MIDI clock, no arpeggiator, no sequencer, no tempo. The Model D's only
  sense of time is a contour being triggered: by a MIDI note, or by a gate into `FC GATE` / `LC GATE`. A rig that
  needs it in time drives it from something else.
- **One MIDI channel, 1-16**, chosen by the **4 rear-panel DIP switches** or by SysEx. The manual notes the SysEx
  route is the one to use "when the MODEL D is housed in a Eurorack, and these switches are no longer present" -
  but it never states **which of the two wins** when both are used, so that stays an open question.
- **`MIDI THRU` is a real hardware thru** (it "passes through MIDI data received at the MIDI INPUT"), unlike the
  soft-thru-only units elsewhere in the studio. It carries the incoming stream unchanged, so a Model D in a chain
  forwards without injecting its own data.
- **USB is class-compliant USB-MIDI** (type B, no driver on Windows or macOS) with both an input and an output - so
  the unit can also be played and can send from a computer.
- **No program change, no CC parameter map, no Omni, and no velocity or aftertouch anywhere in the manual.** What it
  receives is notes, pitch bend (with a settable range) and the modulation wheel, which is wired to `MOD DEPTH`.
- **Note priority** decides what happens when more than one note is held: `LAST`, `LOW` (the default) or `HIGH`.
- **Multi-trigger** decides whether a new note re-triggers the contours: with it `OFF` (the default) the unit is
  *legato* - a new note takes the held note's envelopes and only re-attacks once all keys are released; with it `ON`
  every new note fires both contours.
- **Poly chain** turns several Model D units into one polyphonic instrument: each unit must be on the **same MIDI
  channel**, the units are chained with MIDI THRU, and **only the first unit** has `Poly Chain` switched `ON` -
  "turn it OFF when you are done", and with a single unit it must be `OFF` anyway. In poly-chain mode the note
  priority is forced to `LOW`.
- **Three of these settings can also be entered without MIDI** by toggling the `A-440` switch during the first
  5 seconds after power-on (see §6).
- **The firmware is updateable** from a file downloaded from the manufacturer's site; the manual prints the
  procedure in the update package rather than here.

## 4. MIDI CC & NRPN Reference Table

**There is no CC map and no NRPN implementation.** The manual's whole parameter-control surface is MIDI note/pitch
bend/mod wheel plus a **SysEx** command set, which is what this section records in place of a CC table.

### SysEx data format

```
F0 00 20 32 aa bb cc dd ee ff F7
```

| Item | Meaning |
| :--- | :--- |
| `00 20 32` | manufacturer SysEx ID (Behringer GmbH) |
| `aa` | reserved |
| `bb` | device ID `00`-`0F` (must match the hardware device ID) or `7F` to address all devices - "the same as the Poly Chain ID, **not** the MIDI channel" |
| `cc` | main parameter number |
| `dd` | sub parameter number |
| `ee` | parameter value MSB (zero unless the value exceeds 127) |
| `ff` | parameter value LSB (0-127) |

### SysEx command table (verbatim, with the printed defaults)

| cc (main) | dd (sub) | Description | Value range | Default |
| :--- | :--- | :--- | :--- | :--- |
| 0xA Global Setting | 00 | MIDI Channel | 0 to 15 | 0 |
| | 01 | Key Priority (in poly chain mode restricted to LOW) | 0-LOW, 1-HIGH, 2-LAST | 0-LOW |
| | 02 | Multi Trigger | 0-OFF, 1-ON (1.05 style), 2-ON (1.06 style) | 0-OFF |
| | 03 | Pitch Bend semitones (pitch wheel range, effective when the bend range is not fixed) | 0 to 12 | 12 |
| | 06 | MIDI IN Transpose | 0 to 24 (the range is -12 to +12, so 12 is no transpose) | 12 |
| | 07 | MIDI Note Zero Volts | 0 to 127 | 36 |
| | 08 | Poly Chain | 0-OFF, 1-ON | 0-OFF |
| | 09 | Device ID (Poly Chain ID) | 0-15 | 0 |
| | 0A | Enable/Disable MIDI Channel Switches | 0-Enable, 1-Disable | 0-Enable |
| | 0B | Modulation Curve | 0-Soft, 1-Med, 2-Hard | 0-Soft |
| | 0C | Pitch Bend Mode | 0-PitchBend Range Fixed, 1-PitchBend Range Settable | 0-Fixed |
| | 0D | Poly Chain Style | 0-New Style, 1-Old Style | 0-New Style |
| 0xB | | Restore Global Settings | - | - |
| 0xE | | Start User Pitch CV Calibration | - | - |
| 0xF | | Restore Default CV Calibration | - | - |

The Getting started section confirms the modulation curve from the other side: "hard, medium, or soft (the
default), using the SysEx commands". Note that **MIDI Channel 0 means channel 1** - the SysEx values are 0-15.

## 5. MIDI Implementation Matrix

**The manual contains no MIDI implementation chart**, and it names no message beyond the handful below, so this
matrix records what the *text* says. Nothing is inferred from a chart that is not there.

| Message class | Documented behaviour |
| :--- | :--- |
| Note on / note off | received; monophonic, with `Note Priority` and `Multi Trigger` deciding overlap and re-triggering |
| Velocity | **not mentioned anywhere in the manual** - the instrument is velocity-less as far as this book states |
| Pitch bend | received; range 0-12 semitones via SysEx, and `Pitch Bend Mode` decides whether the range is fixed or settable |
| Modulation wheel | received; "the modulation depth can also be adjusted using the modulation wheel on a MIDI keyboard" - no controller number is printed |
| MIDI Controllers (general) | **no CC map exists**; no parameter is addressable by CC number |
| Channel aftertouch | **not documented** |
| Program change | **not implemented** - there is no program memory to change |
| Bank select | **not documented** |
| Omni on/off | **not documented** |
| MIDI clock / transport | **not implemented** - no clock in either direction |
| System exclusive | received (and separable per device): the global settings and the CV calibration of §4 |
| USB-MIDI | class-compliant input and output |

## 6. Global Settings & Key Button Combos

- **Special modes without MIDI.** Within the first 5 seconds after power-on, toggling the `A-440` switch a set
  number of times selects a mode; the `POWER` LED confirms it by flashing:

| Press the A-440 switch | Mode | Power LED flashing |
| :--- | :--- | :--- |
| On and off | Multi-trigger ON | Flashing fast twice |
| | Multi-trigger OFF | Flashing slow twice |
| On and off and on | Note Priority LAST / LOW / HIGH | Flashing 3 times |
| On and off, On and off | Poly Chain ON | Flashing fast four times |
| | Poly Chain OFF | Flashing slow four times |

- **Multi-triggering ON:** a new note changes the pitch *and* re-triggers the filter and loudness contours.
  **OFF (default, legato):** a new note changes pitch but inherits the held note's contours, so it "will not have
  the sound that the attack and decay usually give".
- **Note priority** (default `LOW`): with several notes held, which one sounds.
- **Poly Chain:** all units on one MIDI channel, chained through MIDI THRU, `Poly Chain ON` on the **first** unit
  only, and `OFF` again when finished. With one unit it must be `OFF`.
- **`A-440`** also does its plain job: it "turn[s] on an output tuning signal of 440 Hz concert pitch" - i.e. it can
  put a constant tone on the output, which is both a line check and a way to be confused about why the synth drones.
- **`ON` (item 47)** mutes or un-mutes the main audio output without touching the volume knob.
- **`POWER` (item 43)** is an LED, not a switch - the switch is on the rear panel.
- The channel-select **DIP switch pattern table is a graphic on printed page 15** and is not transcribed here; the
  class models the resulting MIDI channel, not the four switch positions.
- The SysEx global settings themselves (channel, key priority, multi trigger, bend range/mode, transpose, note zero
  volts, poly chain, device id, channel switches, modulation curve) are in §4, because for this machine the SysEx
  table *is* the parameter map.

## 7. Complete Manual Reference

A compact reference: one line per knob or switch. The **jacks** are in §2 (front patch points and rear panel) and
are not repeated here, and the manual's own step-by-step tutorial ("Getting started") is not reproduced - it is a
tutorial, not a fact.

### Controllers section

| # | Control | What it does |
| :--- | :--- | :--- |
| 4 | `OSC3/FILTER EG` | chooses which of the two is the modulation source (one side of the MOD MIX) |
| 5 | `GLIDE` | portamento amount between notes |
| 6 | `TUNE` | master tune of all three oscillators (OSC 3 only if `OSC 3 CONTROL` is on) |
| 7 | `OSCILLATOR MODULATION` | switches oscillator modulation on/off |
| 8 | `MOD MIX` | balances `OSC3/Filter EG` against `Noise/LFO` |
| 9 | `NOISE (MOD SRC)/LFO` | chooses the other side of the MOD MIX |
| 10 | `MOD DEPTH` | modulation depth, from off to maximum (the mod wheel does the same over MIDI) |
| 11 | `WAVE SHAPE` | LFO shape: triangular or square |
| 12 | `LFO RATE` | LFO frequency (0.05-200 Hz; up to 300 Hz with `LFO CV`) |

### Oscillator bank

| # | Control | What it does |
| :--- | :--- | :--- |
| 13 | `OSC 3 CONTROL` | ON: OSC 3 tracks the keyboard (and the wheels); OFF: it is free of keyboard, pitch wheel and mod wheel |
| 14 | `FREQUENCY RANGE` | six ranges per oscillator: LO, 32', 16', 8', 4', 2' |
| 15 | `FREQUENCY ADJUSTMENT` | fine tune OSC 2 and OSC 3, marked in semitones (-7 to +7) |
| 16 | `WAVE SHAPE` | per oscillator: triangular, triangular/saw (OSC 1-2), reverse saw (OSC 3), saw, square, wide pulse, narrow pulse |

### Mixer section

| # | Control | What it does |
| :--- | :--- | :--- |
| 20 | `VOLUME` | level of OSC 1, 2 and 3 |
| 21 | `ON/OFF` | switches the five sources in or out: OSC 1, OSC 2, OSC 3, Noise, External input |
| 22 | `NOISE VOLUME` | level of the internal noise source |
| 23 | `WHITE/PINK` | noise colour |
| 24 | `OVERLOAD` | LED: the mix is saturating the mixer section |
| 25 | `EXT IN VOLUME` | level of the external input - **and, with nothing patched, of the main output fed back into the mixer** |

### Modifiers section

| # | Control | What it does |
| :--- | :--- | :--- |
| 30 | `DECAY` | `LOUDNESS DECAY` and `FILTER DECAY`: ON = the contour releases over its decay time, OFF = drops immediately on release |
| 31 | `KEYBOARD CONTROL` | two switches: both OFF = no key tracking, 1 alone = 1/3, 2 alone = 2/3, both = full |
| 32 | `FILTER MODULATION` | switches filter modulation by the MOD MIX on/off |
| 33 | `FILTER MODE` | low-pass **or** high-pass (there is no other mode) |
| 34 | `LOUDNESS CONTOUR` | `ATTACK`, `DECAY TIME`, `SUSTAIN` for the amplifier contour |
| 35 | `FILTER ENVELOPE` | `ATTACK`, `DECAY TIME`, `SUSTAIN` for the filter contour |
| 36 | `FILTER` | `CUTOFF FREQUENCY`, `FILTER EMPHASIS` (resonance), `AMOUNT OF CONTOUR` |

### Output section

| # | Control | What it does |
| :--- | :--- | :--- |
| 42 | `A-440` | puts a 440 Hz tuning tone on the output; also the power-on mode selector (§6) |
| 43 | `POWER` | LED only |
| 44 | `VOLUME` | main output level |
| 45 | `VOLUME (HEADPHONE)` | headphone level |
| 47 | `ON` | mutes/un-mutes the main audio output |
| 50-53 | rear panel | `MAIN OUTPUT HIGH` / `LOW`, `MIDI CHANNEL` DIP switches, `POWER` switch and `DC INPUT` - see §2 |
