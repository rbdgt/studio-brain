---
device_id: "behringer_neutron"
manufacturer: "Behringer"
model: "Neutron"
manual_version: "NEUTRON User Manual (34 pages, English only) with the QSG_BE_0718-AAB_NEUTRON_WW Quick Start Guide as the second source for the panel drawing"
---

## 1. Architecture & Signal Flow

The Neutron is a **paraphonic, semi-modular analogue** synthesizer in an 80 HP Eurorack-ready desktop case - the
largest patch bay of the Behringer family in this studio, and the first one here that is **paraphonic** (two notes,
sharing one filter and one amplifier).

```
  OSC 1 (range 32'/16'/8' or ±10 oct) ─┐
  OSC 2 (range 32'/16'/8' or ±10 oct) ─┼─► OSC MIX ─► VCF (state-variable, LP/BP/HP) ─► OVERDRIVE ─► VCA ─► DELAY ─► OUTPUT
  NOISE ──────────────────────────────┘        ▲  ▲                            ▲         ▲        ▲
                                          FREQ MOD  RESONANCE              drive     VCA CV   DELAY TIME
  ENVELOPE 1 / ENVELOPE 2 (E GATE, but they can also be triggered by MIDI gate) drive VCA and VCF
  LFO (5 shapes, blendable, one-shot, key sync) ─► pitch, shape, PWM, filter, delay
  SAMPLE & HOLD (with its own clock input) ─► stepped random
  utilities: INVERT, 2 ATTENUATORS (one with CV), SLEW, 2 SUMMERS (A+B), MULT (1 in, 2 outs), ASSIGN
```

- **Two analogue VCOs**, each tuned ±1 octave in the 32'/16'/8' ranges or about ±10 octaves when all range LEDs are
  lit, blended by `OSC MIX`, with
  waveform shaping (`SHAPE 1/2`, `PULSE WIDTH 1/2`), sync and a per-oscillator **autoglide**.
- **One state-variable filter** (low-pass, band-pass, high-pass - the mode is a long-press option, §6) with
  `FREQ MOD` and `RESONANCE`, followed by a **dedicated overdrive** stage and the **VCA**.
- **A bucket-brigade delay** (the manual has a calibration procedure for it, §6) with its own `DELAY TIME` CV input.
- **Two envelopes** with `E GATE 1/2` trigger inputs, and the option to re-trigger them per note.
- **An LFO with five shapes** that can be **blended** rather than switched, run in one-shot mode, key-synced, or
  synced to MIDI clock.
- **A sample & hold** with its own clock input, and a **MIDI GATE** output that turns MIDI notes into a gate.
- **Utility section**: an inverter, two attenuators (attenuator 1 has a CV input), a slew limiter, two two-input
  summers, a buffered multiple, and an **ASSIGN** output whose source is selectable (OSC 1 CV, OSC 2 CV, note-on
  velocity, mod wheel or aftertouch).
- **No presets.** The sound is the panel; the stored state is the SysEx global table (§4), which is unusually large
  for this family - nineteen documented settings, most with a printed default.

## 2. Physical I/O & Electrical Specs

Specification page: dimensions 94 x 424 x 136 mm, weight 2.0 kg, **80 HP**, external 12 V DC / 1000 mA adaptor,
power consumption 7.5-9 W typical, operating temperature 5-40 degrees C. The manual prints **every patch-point
voltage**, which is what makes this class worth having:

### Patch bay inputs (TS 3.5 mm)

| Jack | Documented range |
| :--- | :--- |
| `OSC 1`, `OSC 2`, `OSC 1&2` | 1 V per octave (the third moves both) |
| `INVERT IN` | inverts the voltage |
| `SHAPE 1`, `SHAPE 2` | -5 V to +5 V |
| `PULSE WIDTH 1`, `PULSE WIDTH 2` | -5 V to +5 V |
| `VCF IN` | signal input |
| `FREQ MOD` | -5 V to +5 V |
| `RESONANCE` | -5 V to +5 V |
| `OVERDRIVE IN` | signal input |
| `VCA IN` | signal input |
| `VCA CV` | -9 V to +9 V |
| `DELAY IN` | signal input |
| `DELAY TIME` | -5 V to +5 V |
| `E GATE 1`, `E GATE 2` | -5 V to +5 V, envelopes trigger at 1.5 V |
| `SAMPLE & HOLD IN` | signal input |
| `SAMPLE & HOLD CLOCK` | -5 V to +5 V, triggers at 3 V |
| `LFO RATE`, `LFO SHAPE` | -5 V to +5 V |
| `LFO TRIG` | -5 V to +5 V, triggers at 1.6 V |
| `MULT IN` | duplicated on both MULT outputs |
| `ATT 1 IN`, `ATT 1 CV` | signal input / -5 V to +5 V |
| `ATT 2 IN` | signal input (no CV input - attenuator 2 is manual) |
| `SLEW IN` | signal or CV |
| `SUM1 (A)`, `SUM1 (B)`, `SUM2 (A)`, `SUM2 (B)` | signal or CV |

### Patch bay outputs (TS 3.5 mm)

| Jack | Documented range |
| :--- | :--- |
| `OSC 1`, `OSC 2`, `OSC MIX` | max. +14 dBu |
| `VCF 1`, `VCF 2` | max. +12 dBu |
| `OVERDRIVE`, `VCA`, `NOISE` | max. +18 dBu |
| `OUTPUT` | max. +15 dBu (post delay, duplicated on the rear 1/4-inch jack) |
| `ENV 1`, `ENV 2` | 0 V to +9 V |
| `INVERT` | inverts signals up to ±9.5 V |
| `LFO` | -5 V to +5 V |
| `LFO UNI` | 0 V to +5 V (unipolar copy) |
| `SAMPLE & HOLD` | tracks the input up to a maximum of 9.5 V |
| `MULT 1`, `MULT 2` | track the input up to a maximum of 9.5 V |
| `MIDI GATE` | 0 V to +3.3 V |
| `ATT 1` | -9.5 V to +9.5 V, depending on the input signal |
| `ATT 2` | maximum depends on the input signal |
| `SLEW`, `SUM 1`, `SUM 2` | -9.5 V to +9.5 V, depending on the inputs |
| `ASSIGN` | 0 V to +5 V; source selectable (§6) |

### Rear panel

| Socket | Documented as |
| :--- | :--- |
| `OUTPUT` | 1/4" TS mono - the main output, duplicated on the patch bay as a 3.5 mm jack |
| `INPUT` | 1/4" TS mono - external audio, injected into the VCF |
| `PHONES` | 1/4" jack, with **its own level control** (independent of the main volume) |
| `MIDI IN`, `MIDI THRU` | 5-pin DIN; the THRU is a hardware thru |
| `MIDI CHANNEL` | 4 DIP switches, 1-16 (plus a printed table) |
| `USB` | class-compliant USB 2.0 type B, MIDI in and out |
| `DC INPUT` | 12 V DC adaptor (supplied) |
| `POWER` | mains switch |

- **The manual warns explicitly** that the 3.5 mm inputs only accept the printed voltages and that over-voltage can
  damage the Neutron or the connected unit. With ±9 V rails on `VCA CV` and ±9.5 V elsewhere, that is not theoretical.
- **Both the rear 1/4-inch `OUTPUT` and the patch-bay `OUTPUT` carry the same post-delay signal**, so they are one
  output in two formats, not two outputs.
- **The rear `INPUT` and the patch-bay `VCF IN` are different jacks**: the rear one is the 1/4-inch external audio
  input, the patch-bay one is the filter's signal input for anything patched there.

## 3. Sync, Clock & MIDI Routing Rules

- **MIDI clock is received and not sent.** The LFO is the only tempo-related element: `Set LFO ignore MIDI CLK sync`
  decides whether the LFO follows incoming MIDI clock or its own rate, and the default is to **follow the clock**.
  Nothing in the manual documents the Neutron transmitting clock, a transport or song position.
- **MIDI channel: 4 rear DIP switches, or SysEx.** Sending the channel by SysEx **automatically disables the DIP
  switches, and that persists across power cycles** - the manual prints this as a note on the command itself, and
  gives a separate "setting MIDI channel (auto disable dip switches)" procedure for racked units.
- **Paraphonic, two notes**, and a **Poly Chain** for stacking units: unhandled notes pass to the next Neutron in the
  chain, and when the chain runs out the notes are dropped rather than stolen. Every unit needs the same MIDI
  channel; the last unit's Poly Chain setting decides whether the overflow is forwarded onwards or steals its own
  last note.
- **`MIDI GATE` is an output**, 0 to +3.3 V - MIDI notes become a patch cable, which is what makes the Neutron usable
  as a MIDI-to-gate interface for the rest of a modular rig.
- **`E GATE 1/2` inputs trigger the envelopes at 1.5 V**, so a gate from anywhere (including this unit's own MIDI
  GATE) can fire them.
- **The ASSIGN output is a MIDI-aware CV source**: its source can be OSC 1 CV, OSC 2 CV, **note-on velocity**, **mod
  wheel** or **aftertouch**, so MIDI expression reaches the patch bay through one jack rather than a CC per
  destination.
- **The MIDI CC surface is two controllers** (mod wheel CC 1 with CC 33 as LSB, damper CC 64) - see §4 - plus
  SysEx for the global table.
- **Firmware and calibration**: the manual includes a software-update section and a **bucket-brigade delay
  calibration** procedure, plus an `ASSIGN out` calibration via SysEx (§4).

## 4. MIDI CC & NRPN Reference Table

**No NRPN implementation.** Two MIDI Control Change functions only, plus a SysEx global table.

### The complete CC list (verbatim)

| CC | Function | Behaviour |
| :--- | :--- | :--- |
| 1 (with 33 as LSB) | Modulation wheel or lever | routed to the `ASSIGN` output when that is the selected source |
| 64 | Damper pedal on/off (sustain) | sustain |

### SysEx: general format and commands

The message frame is `F0 00 20 32 28 ID <command> <data> F7`. **The device ID is not the MIDI channel**: it is 0-15
(default 0) or `7F` to address every Neutron at once.

| Purpose | Command |
| :--- | :--- |
| Set global setting | `F0 00 20 32 28 ID 0A <param> <value> F7` |
| Restore global settings | `F0 00 20 32 28 ID 0B F7` (does **not** erase calibration data) |
| Calibration mode | `F0 00 20 32 28 ID 10 <...> F7` |
| Software version request | `F0 00 20 32 28 ID 73 F7` |
| Software version response | `F0 00 20 32 28 ID 74 MM NN F7` (protocol version, then an ASCII version string) |
| Global setting update | `F0 00 20 32 28 ID 5A MM <...> F7` |

### Global setting commands (verbatim, with the printed defaults)

| Setting | Sub-command | Values | Default |
| :--- | :--- | :--- | :--- |
| MIDI channel | `0A 00 MM` | 0-F = channel 1-16; **disables the DIP switches permanently** | none printed |
| Key priority | `0A 01 MM` | 0 = LO, 1 = HI, 2 = Last | **2 = Last** |
| Pitch bend range | `0A 03 MM` | 0-24 semitones | **2** |
| ASSIGN out | `0A 04 MM` | 0 = OSC 1 CV, 1 = OSC 2 CV, 2 = note-on velocity, 3 = mod wheel, 4 = aftertouch | **0 = OSC 1 CV** |
| Envelope retriggering | `0A 05 MM` | 1 = enabled, 0 = disabled | **0 = disabled** |
| Reset min/max MIDI notes | `0A 06 MM` | value unused | - |
| Poly Chain mode | `0A 08 MM` | 0 = disabled, 1 = enabled | **0 = disabled** |
| Device ID | `0A 09 MM` | 0-F | none printed |
| OSC 1 autoglide | `0A 24 MM` | 0-24, where 12 = none (range is -12 to +12) | **12 = no autoglide** |
| OSC 2 autoglide | `0A 25 MM` | as above | **12 = no autoglide** |
| OSC 1 range | `0A 26 MM` | 0 = 32', 1 = 16', 2 = 8', 3 = ±10 octave mode | none printed |
| OSC 2 range | `0A 27 MM` | as above | none printed |
| OSC key split | `0A 28 MM` | 0 = off, or 24-88 as the split note (the start of OSC 2's range) | **0 = off** |
| LFO shape blend | `0A 30 MM` | 1 = no blend, 0 = blend | **0 = blend** |
| LFO one-shot mode | `0A 31 MM` | 1 = enabled, 0 = disabled | **0 = disabled** |
| LFO rate key track | `0A 32 MM` | root MIDI note 12-108, 0 = disabled | none printed |
| LFO depth | `0A 34 MM` | 0 = 20%, 1 = 40%, 2 = 60%, 3 = 80%, 4 = 100% | **4 = 100%** |
| LFO ignore MIDI clock sync | `0A 35 MM` | 0 = follow clock, 1 = ignore | **0 = follow clock** |
| LFO key sync | `0A 37 MM` | 0 = enabled, 1 = disabled | **0 = enabled** |
| LFO shape order (slot index + shape) | `0A 38 MM NN` | slot 0-4, shape 0-4 | none printed |
| Restore LFO shape order | `0A 39 MM` | value unused | - |
| LFO shape phase | `0A 3A MM NN` | shape index 0-4, phase 0-7 in eighths of 2*pi | none printed |
| LFO retrigger | `0A 3B MM` | 0 = overlapping notes do not retrigger the LFO, 1 = they do | none printed |

### Calibration commands (verbatim)

| Command | String |
| :--- | :--- |
| ASSIGN out calibration, 1 V | `F0 00 20 32 28 ID 10 20 F7` |
| ASSIGN out calibration, 4 V | `F0 00 20 32 28 ID 10 21 F7` |
| Calibration +V | `... 10 23 <N> F7` (N optional, 2-7F, larger step) |
| Calibration -V | `... 10 22 <N> F7` |
| Save and exit | `F0 00 20 32 28 ID 10 24 F7` |

The manual notes that all SysEx payload values are hexadecimal and provides a decimal-to-hex table for the ones
marked with an asterisk (MIDI channel, pitch bend range and key split), which take a MIDI note or channel number.

## 5. MIDI Implementation Matrix

**The manual has no implementation chart**; what it documents is below, and nothing else is claimed.

| Message class | Documented behaviour |
| :--- | :--- |
| Note on / note off | received; **paraphonic** - two notes, then the Poly Chain takes over |
| Velocity | received, and usable as a CV source through `ASSIGN out = note-on velocity` |
| Pitch bend | received; range 0-24 semitones (default 2) set by SysEx |
| Modulation wheel (CC 1, LSB 33) | received, routed to `ASSIGN` when that source is selected |
| Damper pedal (CC 64) | received (sustain) |
| Other MIDI Controllers | **none documented** - the manual states there are two CC functions |
| Aftertouch | usable as an `ASSIGN` source; no separate message table is printed |
| Program change | **not documented** - there are no programs to recall |
| Bank select / Omni | **not documented** |
| MIDI clock | **received** (the LFO can follow it); no transmission documented |
| System exclusive | received: the global table and the calibration commands of §4 |
| USB-MIDI | class-compliant input and output |

## 6. Global Settings & Key Button Combos

- **The stored state is the SysEx global table** of §4: channel, key priority, bend range, ASSIGN source, envelope
  retrigger, Poly Chain, device ID, both oscillator autoglides, both oscillator ranges, the key split, and the six LFO
  settings (blend, one-shot, rate key track, depth, clock-sync ignore, key sync, retrigger).
- **Three of them are also reachable from the panel** and are worth knowing without a computer:
  - **`ASSIGN` source**: hold `OSC SYNC` until both `RANGE` buttons flash, then the selected source is shown by the
    flashing LFO-shape LED, cycling clockwise from the sine shape.
  - **VCF mode** is a **long press** of the `VCF MODE` control (the manual lists it among the user-configurable
    options), so low-pass, band-pass and high-pass are not a front-panel switch.
  - **MIDI channel**: the four rear DIP switches, or SysEx - and the SysEx route **permanently disables the switches**.
- **Poly Chain** is enabled for every unit in the chain; unhandled notes pass along the chain and are dropped at the
  end, and the last unit's setting decides whether the overflow is forwarded or steals its own last note.
- **No presets**: the panel is the sound. A patch is a photo of the sliders plus a note of the SysEx globals.
- **The bucket-brigade delay has its own calibration procedure**, and `ASSIGN out` can be calibrated in 1 V and 4 V
  steps over SysEx (§4) - both are service-level acts, not rig settings.

## 7. Complete Manual Reference

The **jacks** are all in §2 with their voltage ranges and are not repeated here.

- **Oscillators**: per-oscillator tune (about ±1 octave in 32'/16'/8' modes, about ±10 octaves with every range LED
  lit), range buttons, autoglide, `SHAPE` and `PULSE WIDTH` with their modulation depths, sync, and `OSC MIX` to blend
  the two.
- **Filter**: cutoff (`FREQ`), `RESONANCE`, `FREQ MOD` depth, and the **mode** - low-pass, band-pass or high-pass -
  chosen by a long press rather than a switch.
- **Overdrive**, then **VCA** (`VOLUME`), then the **delay** with `TIME`/`FEEDBACK`-style controls and its own CV input;
  the manual carries a calibration for the bucket brigade.
- **Two envelopes** with attack/decay/sustain/release, `E GATE 1/2` trigger jacks, and an optional retrigger per note.
- **LFO**: five shapes that can be **blended**, rate, depth (20-100% via SysEx), key sync, one-shot mode, clock sync,
  and shape order/phase as slot-based SysEx settings.
- **Sample & hold** with its own clock input, and a **noise** source with its own output jack.
- **Utilities**: inverter, attenuator 1 (with CV) and attenuator 2 (manual), slew limiter, two summers, one buffered
  multiple, and the MIDI-aware `ASSIGN` output.
- **Panel feedback**: the range LEDs show the octave range, and the LFO-shape LEDs double as the `ASSIGN` source
  display when `OSC SYNC` is held.
