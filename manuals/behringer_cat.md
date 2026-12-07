---
device_id: "behringer_cat"
manufacturer: "Behringer"
model: "Cat"
manual_version: "Quick Start Guide V 1.0 (54 pages, 12 languages; the English body is the Controls and Getting-started pages, with the Poly Chain, MIDI and specification pages in English only)"
---

## 1. Architecture & Signal Flow

The Cat is a **duophonic analogue** reproduction of the Octave Cat, in the same 70 HP Eurorack-ready desktop case as
the Model D and the Wasp Deluxe - but with the patch bay the Wasp lacks.

```
  VCO1 (4 wave outputs, each with its own level slider) ─┐
  VCO2 (3 wave outputs, each with its own level slider) ─┼─► VCF (4-pole LP, 24 dB) ─► VCA ─► MAIN OUT
  NOISE ────────────────────────────────────────────────┘        ▲                  ▲
  EXT. AUDIO ──────────────────────────────────────────────────┘                  │
                                                     VCF FC / Q CV in,              VCA CV in,
                                                     keyboard control,              ADSR or AR
                                                     waveform modulation            (or BYPASS)
```

- **Duophonic**: two voices, not one. `KEYBOARD CONTROL` decides what they do - `POLY` gives VCO1 the **highest** note
  held and VCO2 the **lowest** (two notes at once), `MONO` gives both the **lowest**, and `OFF` frees VCO1 from the
  keyboard entirely (a drone against VCO2's note).
- **Two VCOs, each with several waveforms sounding at once**, and **a level slider per waveform** rather than a single
  mix: VCO1 offers sub-octave, sawtooth, triangle and pulse; VCO2 offers sub-octave, square and sawtooth. Every
  waveform also has a **modulation-depth control**, and VCO2 can **sync** VCO1 to itself.
- **One 4-pole low-pass filter (24 dB/oct)** with `FC` and `Q` sliders, a keyboard-tracking amount, and switches that
  patch waveforms into the cutoff frequency with their own depths. At full `Q` the filter self-oscillates.
- **Two transient generators**: a full **ADSR** and a simpler **AR**, and `VCA` selects which one drives the amplifier
  - or `BYPASS`, which removes the VCA from the path so the sound is constant.
- **`ADSR REPEAT`** re-triggers the envelope at the LFO rate, either `GATED` (only while a key is held) or `AUTO`
  (keeps repeating after release); **`SAMPLE + HOLD`** samples either the VCO1 mix or the noise generator, at the LFO
  rate, to produce stepped random patterns.
- **One LFO** (0.03-30 Hz, sine) with an `LFO DELAY` that fades it in after a key is pressed, plus a front-panel LED
  showing its rate.
- **A real patch bay** (the difference from the Wasp Deluxe): six control-voltage **inputs** and four control-voltage
  **outputs**, all 3.5 mm, with the voltage ranges printed in the specification table (§2).
- **No presets.** There is no program memory: the sound is the panel, and the only stored settings are the MIDI
  channel and the Poly Chain mode, both set from a computer (§3).

## 2. Physical I/O & Electrical Specs

### Specification page (verbatim)

| Item | Value |
| :--- | :--- |
| Number of voices | Duophonic |
| Type | Analog |
| Oscillators | 2 (1 Hz to 38.5 kHz in 6 overlapping ranges) (8 Hz to 900 Hz in 6 overlapping ranges) |
| LFO | 1 (0.03 Hz to 30 Hz) |
| VCF | 1 x 4-pole low pass (24 dB/oct. slope) |
| Envelopes | VCA, VCF |
| MIDI in / thru | 2 x 5-pin DIN / 16 channels |
| USB (MIDI) | Type B |
| Main out (high) | 1 x 1/4" TS, unbalanced, max. +10 dBu, 1 kOhm |
| Main out (low) | 1 x 1/4" TS, unbalanced, 30 dB below high output, 750 Ohm |
| Phones | 1 x 1/8" TRS, stereo, max. -10.4 dBu, 8 Ohm |
| Main out (3.5 mm) | 1 x 1/8" TS, unbalanced, max. +9.4 dBu |
| External control inputs | |
| VCO1 CV | 1 x 1/8" TS, unbalanced, control voltage -5 V to +5 V |
| VCO2 CV | 1 x 1/8" TS, unbalanced, control voltage -5 V to +5 V |
| GATE | 1 x 1/8" TS, unbalanced, control voltage more than +2.1 V |
| VCF Fc | 1 x 1/8" TS, unbalanced, control voltage -5 V to +5 V |
| VCF Q | 1 x 1/8" TS, unbalanced, control voltage 0 V to +5 V |
| Ext audio | 1 x 1/8" TS, unbalanced, input impedance 100 kOhm |
| VCA CV | 1 x 1/8" TS, unbalanced, control voltage 0 V to +5 V |
| Internal control outputs | |
| KB CV | 1 x 1/8" TS, unbalanced, 0 V to +8 V |
| Gate | 1 x 1/8" TS, unbalanced, 0 V / +12 V |
| ADSR | 1 x 1/8" TS, unbalanced, 0 V to +8.8 V |
| AR | 1 x 1/8" TS, unbalanced, 0 V to +6.5 V |
| USB type | Class compliant USB 2.0, type B (Windows XP+, Mac OS X 10.6.8+) |
| External power adapter | 12 V DC 1000 mA |
| Power consumption | 6.2 W maximum |
| Operating temperature | 5 to 40 degrees C (41 to 104 F) |
| Dimensions (H x W x D) | 93 x 374 x 136 mm (3.66 x 14.72 x 5.35") |
| Module width | 70 HP |
| Weight | 1.6 kg (3.5 lbs) |
| Shipping weight | 2.5 kg (5.5 lbs) |

### Patch bay (front panel, 3.5 mm) - the printed voltages

| Jack | Direction | Signal | Printed range |
| :--- | :--- | :--- | :--- |
| `KB CV` | out | CV | 0 V to +8 V - the keyboard control voltage, for another module |
| `GATE` | out | gate | 0 V / +12 V - a gate that follows the keyboard |
| `ADSR` | out | CV | 0 V to +8.8 V - the ADSR envelope as a control voltage |
| `AR` | out | CV | 0 V to +6.5 V - the AR envelope as a control voltage |
| `GATE` | in | gate | fires the `GATED` mode of `ADSR REPEAT`; needs more than +2.1 V |
| `VCO1 CV` | in | CV | -5 V to +5 V, added to the VCO1 and VCO2 frequency setting |
| `VCO2 CV` | in | CV | -5 V to +5 V, added to the VCO2 frequency setting |
| `VCF Fc` | in | CV | -5 V to +5 V on the filter cutoff |
| `VCF Q` | in | CV | 0 V to +5 V on the filter resonance |
| `VCA CV` | in | CV | 0 V to +5 V on the VCA volume |
| `EXT. AUDIO` | in | audio | line-level external source into the filter, 100 kOhm |
| `PHONES` | out | audio | 1/8" TRS stereo, max. -10.4 dBu, 8 Ohm |
| `MAIN OUT` | out | audio | 1/8" TS, max. +9.4 dBu - the main output when racked |

Note two jacks share the label `GATE` - one output (0 V/+12 V) and one input (>+2.1 V). They are separate sockets and
the manual prints the same word on both, so this class distinguishes them as `gate_out` and `gate_in`.

### Rear panel

| Socket | Documented as |
| :--- | :--- |
| `MAIN OUT LOW / HIGH` | 1/4" TS, both **mono, not left/right**; LOW is 30 dB below HIGH |
| `MIDI IN` / `MIDI THRU` | 5-pin DIN; THRU is a hardware thru |
| `USB` | USB 2.0 type B, class-compliant USB-MIDI in and out |
| `MIDI CHANNEL` | 4 DIP switches, 1-16 |
| `DC INPUT` | 12 V DC adaptor (100-240 V on the adaptor side) |
| `POWER` | mains switch |

- **The manual's numbered list (items 1-59) covers every jack, including the whole patch bay** - so unlike the Wasp
  Deluxe, nothing here had to be recovered from the panel art. The art was checked anyway and shows the same sockets.
- **`MAIN OUT` (3.5 mm) is the output in a Eurorack case**, where the rear 1/4" jacks are not present.
- The manual prints no connector tolerance beyond "1/8 inch"/"3.5 mm" and "1/4 inch", and no polarity or barrel size
  for the 12 V input.

## 3. Sync, Clock & MIDI Routing Rules

- **There is no external sync of any kind.** The LFO is the machine's only time base (0.03-30 Hz) and it drives the
  `ADSR REPEAT` rate and the sample-and-hold rate - but nothing clock-locks it: no MIDI clock, no clock input, no
  arpeggiator and no tempo. A rig that needs the Cat in time must trigger it (notes, or a gate into the `GATE` input).
- **The MIDI channel has two routes, and the manual describes them inconsistently.**
  - The rear panel has **4 DIP switches** for channels 1-16, and item (57) says the channel "can also be changed using
    MIDI SysEx commands, as shown in the MIDI SysEx tables later in this manual".
  - **Those SysEx tables do not exist.** The only MIDI table in the guide is the five-row message list in §4.
  - "Step 4: Setting the MIDI Channel" says something different again: *"Please use the SynthTool.exe app to
    configure the MIDI Channel number. The MIDI Channel number is saved based on the user configuration, and Channel 1
    is not automatically selected."* So the channel is stored by a **Windows utility**, not by SysEx, and the manual
    prints **no factory channel**.
- **Poly Chain mode is also set with `SynthTool.exe`**, and it is visible on the panel: the `POWER` LED is **amber**
  in normal mode, **red** in poly chain mode while not playing, and **green** in poly chain mode while playing. The
  cover describes a **16-voice** chain.
- **`MIDI THRU` is a hardware thru**: what arrives at MIDI IN leaves again for the next unit in a chain.
- **USB is class-compliant USB-MIDI** with input and output.
- **What the Cat receives over MIDI is a very short list** (§4): note on/off, all notes off and pitch bend. There is no
  CC parameter map, no program change (there is nothing to recall), and the manual never mentions aftertouch or Omni.
  Velocity arrives as part of note-on but the manual says nothing about whether it shapes the sound.
- **The firmware is updateable** from a file downloaded from the manufacturer's site.

## 4. MIDI CC & NRPN Reference Table

**There is no CC parameter map and no NRPN implementation.** The manual's entire MIDI documentation is the message
table below - reproduced verbatim, because it is all the implementation information this instrument has.

### MIDI message table (verbatim)

| | Status | Second | Third | Parameter | Description |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Channel Message | 8n | kk | vv | [0, 7F] | Note Off |
| Channel Message | 9n | kk | vv | [0, 7F] | Note On |
| Channel Message | Bn | 7B | - | - | All Notes Off |
| Channel Message | En | bb | bb | [0, 3FFF] | Pitch Bend |

### Examples (verbatim)

| Function | Command |
| :--- | :--- |
| Note on | `90 3C 64` |
| Note off | `80 3C 40` |
| All notes off | `B0 7B` |

The examples are for MIDI channel 1, as the manual notes. **No other message is documented**: no Control Change for
any parameter, no Program Change, no Bank Select, no channel-mode messages beyond All Notes Off, no SysEx.

## 5. MIDI Implementation Matrix

**The manual contains no implementation chart** - only the message table in §4 - so this matrix records exactly
what that table and the surrounding text say, and nothing else.

| Message class | Documented behaviour |
| :--- | :--- |
| Note on / note off | received (`9n` / `8n`); the **duophonic** allocation follows `KEYBOARD CONTROL` |
| Velocity | carried in note-on (`vv`), but the manual never says whether it shapes the sound |
| Pitch bend | received (`En`, 14-bit, `[0, 3FFF]`) |
| All notes off | received (`Bn 7B`) |
| Other MIDI Controllers | **no CC map exists**; no parameter is addressable by controller number |
| Program change | **not implemented** - there is no program memory |
| Bank select / Omni / aftertouch | **not documented** |
| MIDI clock / transport | **not implemented** - the LFO is the only time base |
| System exclusive | **none documented**, despite item (57) promising "MIDI SysEx tables later in this manual" |
| USB-MIDI | class-compliant input and output |

## 6. Global Settings & Key Button Combos

- **Only two settings are stored**, and both need a computer:
  - **MIDI channel** - 4 rear DIP switches, or `SynthTool.exe`; the manual states that **channel 1 is not
    automatically selected**, i.e. there is no printed factory channel.
  - **Poly Chain mode** - `SynthTool.exe`, shown on the panel by the `POWER` LED: **amber** = normal, **red** = poly
    chain idle, **green** = poly chain playing.
- **Panel switches that decide how a rig hears it** (these are live positions, not stored settings):
  - `KEYBOARD CONTROL` - `MONO` (both VCOs take the lowest note), `POLY` (VCO1 highest, VCO2 lowest: two notes at
    once) or `OFF` (VCO1 ignores the keyboard and drones against VCO2's note).
  - `VCO1 AUDIO` - `OFF` removes VCO1 from the final mix while leaving it available as a modulation source.
  - `VCA` - `ADSR`, `AR` or `BYPASS`; `BYPASS` takes the VCA out of the path, so the instrument sounds continuously.
  - `ADSR REPEAT` - `GATED` (repeats only while a key is held) or `AUTO` (keeps repeating after release).
  - `SAMPLE + HOLD` - samples the `VCO1` mix or the `NOISE` generator, at the LFO rate.
  - `SYNC` - locks VCO1 to VCO2.
  - `OCTAVE SHIFT` (2 octaves) and the `PITCH BEND` slider (1 octave) transpose the whole instrument.
- **The `POWER` LED is the only display**, and it doubles as the Poly Chain indicator. The `LFO` LED shows the LFO rate.
- **The MIDI channel DIP table is a graphic.** Its text capture reduces to the bare numbers 1-16 laid out in a grid, so
  this manual does not pretend to reproduce it: the class models the resulting **channel value**, not the four switch
  positions.
- **No presets and no memory.** Nothing about the sound is recallable, so a rig records only the channel and the poly
  chain state, and the panel has to be photographed.

## 7. Complete Manual Reference

One line per control; the **jacks** are in §2 and are not repeated. The manual's own walkthrough is a tutorial and is
not reproduced.

### Keyboard section

| # | Control | What it does |
| :--- | :--- | :--- |
| 1 | `PITCH BEND` slider | shifts pitch by an octave, up or down |
| 2 | `OCTAVE SHIFT` switch | shifts pitch by 2 octaves |
| 3 | `GLIDE` slider | portamento time; minimum = no glide |
| 4 | `LFO FREQ` slider | LFO repetition rate, and with it the `ADSR REPEAT` tempo and the S+H rate |
| 5 | `LFO` LED | blinks at the LFO rate |

### VCO1 section

| # | Control | What it does |
| :--- | :--- | :--- |
| 6 | `FREQUENCY` (COARSE / FINE) | tunes VCO1 - coarse for the interval, fine for the exact pitch |
| 7 | `KEYBOARD CONTROL` | `MONO` (lowest note), `POLY` (highest, with VCO2 taking the lowest) or `OFF` (free of the keyboard) |
| 8 | `WAVEFORM` switches | patch waveforms into VCO1 |
| 9 | `MODULATION DEPTH` knobs | depth per patched waveform |
| 10 | `PULSE WIDTH` | pulse-width modulation depth, with its source chosen by the switch above it |
| 11 | `SUB OCTAVE` slider | level of a square one octave below the oscillator |
| 12 | `SAWTOOTH` slider | level of the sawtooth |
| 13 | `TRIANGLE` slider | level of the triangle |
| 14 | `PULSE` slider | level of the pulse |

### VCO2 section

| # | Control | What it does |
| :--- | :--- | :--- |
| 15 | `FINE TUNE` | VCO2 pitch |
| 16 | `SYNC` | locks VCO1 to VCO2 |
| 17 | `WAVEFORM` switches | patch waveforms into VCO2 |
| 18 | `MODULATION DEPTH` knobs | depth per patched waveform |
| 19 | `SUB OCTAVE` slider | level of a square one octave below |
| 20 | `SQUARE WAVE` slider | level of the square |
| 21 | `SAWTOOTH` slider | level of the sawtooth |

### VCF section

| # | Control | What it does |
| :--- | :--- | :--- |
| 22 | `VCO1 AUDIO` switch | `OFF` takes VCO1 out of the final audio mix |
| 23 | `KEYBOARD CONTROL` knob | how closely the keyboard tracks the cutoff |
| 24 | `VCF FC MODULATION SOURCE` switches | which waveforms modulate the cutoff |
| 25 | `MODULATION DEPTH` knobs | depth of each of those |
| 26 | `FC` slider | cutoff frequency |
| 27 | `Q` slider | resonance; at maximum the filter self-oscillates and little else passes |

### Transient generators

| # | Control | What it does |
| :--- | :--- | :--- |
| 28-31 | `ADSR` sliders | attack, decay, sustain, release of the four-stage envelope |
| 32 | `ATTACK-RELEASE` sliders | the simpler two-stage envelope |
| 33 | `ADSR REPEAT` switch | `GATED` repeats while a key is held, `AUTO` keeps repeating after release |
| 34 | `SAMPLE + HOLD` switch | source sampled by the S+H: the `VCO1` mix or the `NOISE` generator |
| 35 | `LFO DELAY` slider | fade-in time for the LFO sine after a key is pressed |

### Output section

| # | Control | What it does |
| :--- | :--- | :--- |
| 36 | `POWER` LED | power on (amber), and the Poly Chain indicator (red / green) |
| 50 | `VCA` switch | `ADSR`, `AR` or `BYPASS` - which envelope drives the amplifier, or none |
| 51 | `VCA VOLUME` | final output volume |
| 52 | `NOISE LEVEL` slider | white noise into the filter |
