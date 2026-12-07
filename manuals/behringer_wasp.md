---
device_id: "behringer_wasp"
manufacturer: "Behringer"
model: "Wasp Deluxe"
manual_version: "Quick Start Guide (15 pages covering 6 languages; the English body is pp. 9-12 plus the Eurorack installation and specification pages)"
---

## 1. Architecture & Signal Flow

The Wasp Deluxe is a **monophonic analogue** synthesizer in the EDP Wasp tradition, built in the same desktop case
as the Behringer Model D and equally fittable into a 70 HP Eurorack rack. It has **no presets**, no display and - unlike
the Model D - **no CV or gate patch points at all**: its 3.5 mm jacks are audio in, audio out and headphones.

```
  OSC 1 (upper)  FT, WIDTH %, WAVEFORM, PITCH ─┐
  OSC 2 (lower)  FT, WIDTH %, WAVEFORM ─────────┼──► MIX (OSC1 / OSC2 / EXT.) ──► FILTER ──► VCA ──► MAIN
  NOISE (control osc.)  ────────────────────────┘     ▲                          │            │
  EXT. AUDIO ─────────────────────────────────────────┘                          │            │
                                                          CONTROL ENV (A/D/DELAY)─┘            │
                                                                        VCA ENV (A/D/SUSTAIN, HOLD) ──┘

  CONTROL OSCILLATOR: not audible. FREQUENCY, PITCH MOD. and a 6-way waveform switch (sine, rising saw,
  falling saw, square, NOISE, RND) modulate the oscillators' pitch and the filter.
```

- **Two "digitally controlled" oscillators** (the specification page's wording), upper and lower, each with an `FT`
  pitch knob, a `WIDTH %` knob, a `WAVEFORM` knob (unaltered sine in the OFF position, then sawtooth, square and an
  `ENH` enhancer setting) and, for the second, a `PITCH` knob that offsets it against the first.
- **`MIX`** blends `OSC 1`, `OSC 2` and the `EXT.` input - the external audio jack is the third sound source, not a
  patch point for CV.
- **A control oscillator that makes no sound of its own**: `NOISE` level, `FREQUENCY` (its speed), `PITCH MOD.` and
  a six-position waveform switch - `sine`, rising sawtooth, falling sawtooth, square, `NOISE` and `RND` (random).
  It is what makes the Wasp's swoops and stepped effects.
- **One multimode VCF with four modes** - `LO` (low-pass), `BAND` (band-pass), `NOTCH` and `HI` (high-pass) - with
  `FREQ.` for cutoff and `Q`, which **does two different things**: it sets the width for band-pass and notch, and
  the slope for low-pass and high-pass.
- **Two envelope generators**: `VCA ENV.` (`ATTACK`, `DECAY`, `SUSTAIN LEVEL/REPEAT`, plus a `HOLD` switch) and
  `CONTROL ENV.` (`ATTACK`, `DECAY`, `DELAY/REPEAT`, which delays the filter attack by up to 1 second).
- **`SUSTAIN LEVEL/REPEAT` is a dual-purpose control**: full counter-clockwise the note *repeats*, and `ATTACK` and
  `DECAY` then set the repeat speed rather than a held level.
- **Poly Chain** turns several units into a polyphonic instrument - the cover calls it a **16-voice** chain - at the
  cost of one voice per unit, exactly as on the Model D.

## 2. Physical I/O & Electrical Specs

### Specification page (verbatim)

| Item | Value |
| :--- | :--- |
| Number of voices | Monophonic |
| Type | Analog |
| Oscillators | 2 digitally controlled oscillators |
| LFO | 1 (0.5 Hz to 100 Hz) |
| VCF | 1 switchable Lo, Band, Notch and Hi |
| Envelopes | VCA, VCF |
| MIDI in / thru | 5-pin DIN / 16 channels |
| USB (MIDI) | USB 2.0, type B |
| Main out (high) | 1 x 1/4" TS, unbalanced, max. 0 dBu |
| High output impedance | 1.3 kOhm |
| Main out (low) | 1 x 1/4" TS, unbalanced, 27 dB below high output |
| Low output impedance | 1 kOhm |
| Main Audio out | 3.5 mm TRS, unbalanced, max. 0 dBu |
| Phones | 3.5 mm TRS, unbalanced, max. -2 dBu @ 32 Ohm |
| Phones output impedance | 25 Ohm |
| USB type | Class compliant USB 2.0, type B |
| Supported operating systems | Windows XP or higher; Mac OS X 10.6.8 or higher |
| External power adapter | 12 V DC 1000 mA |
| Power consumption | 2 W |
| Operating temperature range | 5 to 40 degrees C (41 to 104 F) |
| Dimensions (H x W x D) | 87 x 374 x 136 mm (3.4 x 14.7 x 5.4") |
| Module width | 70 HP |
| Weight | 1.6 kg (3.5 lbs) |
| Shipping weight | 2.5 kg (5.5 lbs) |

### Jacks

| Jack | Where | Documented as |
| :--- | :--- | :--- |
| `MAIN OUT HIGH` | rear | 1/4" TS line-level mono, max. 0 dBu, 1.3 kOhm |
| `MAIN OUT LOW` | rear | 1/4" TS instrument-level mono, 27 dB below HIGH, 1 kOhm |
| `MIDI IN` | rear | 5-pin DIN |
| `MIDI THRU` | rear | 5-pin DIN, hardware thru |
| `USB` | rear | USB 2.0 type B, class-compliant USB-MIDI in and out |
| `MIDI CHANNEL` | rear | 4 DIP switches, 1-16 |
| `DC INPUT` | rear | 12 V DC adaptor input |
| `POWER` | rear | mains switch |
| `OSC 1` | top | 3.5 mm audio output - the **raw upper oscillator, before the mixer and the filter** |
| `OSC 2` | top | 3.5 mm audio output - the **raw lower oscillator, before the mixer and the filter** |
| `EXT. AUDIO` | top | 3.5 mm line-level audio input - the third sound source; **with nothing plugged in the main audio output is internally connected here** |
| `MAIN AUDIO` | top | 3.5 mm TRS unbalanced, max. 0 dBu |
| `PHONES` | top | 3.5 mm TRS, max. -2 dBu at 32 Ohm, with its own volume knob |

- **Both rear outputs are mono, "not left/right"** - the same wording as the Model D, and the same consequence: no
  stereo image without a second unit or outboard processing.
- **There are no CV or gate jacks** - nothing on this instrument can be voltage-controlled from outside, and it
  cannot send a control voltage either. It is a Eurorack-format synth in that sense, not a semi-modular one.
- **But it does have audio patch points**: the two raw oscillator outputs (`OSC 1`, `OSC 2`), the `EXT. AUDIO`
  input and the `MAIN AUDIO` output. Two of those are taps taken **before the mixer and the filter**, so whatever
  the panel's MIX and FILTER settings do, what leaves `OSC 1` and `OSC 2` is unaffected - a rig can feed two
  destinations independently from one voice.
- **The two oscillator outputs are documented ONLY as silkscreen.** They are printed on the panel drawing (p. 7)
  between `MIDI THRU` and `EXT. AUDIO`, but the numbered text list (items 1-37) has no entry for them: it goes
  from (30) `MIDI THRU` straight to (31) `EXT. AUDIO`. No level, impedance or description is printed anywhere in
  the guide, and the other two files in the folder do not cover them either (one is a blank patch sheet, the other
  is the service manual for the ORIGINAL EDP Wasp). Their function is therefore recorded from the panel art plus
  the owner's reading of the hardware, not from the manual's prose.
- **The headphone jack is called 1/8" in the panel text and 3.5 mm on the specification page** - the same jack under
  two names, which is why this manual normalises to 3.5 mm everywhere.

### Fitting it into a Eurorack case

The manual documents the conversion in detail: remove 8 top-panel screws, unplug two cables, take the assembly out,
and connect the supplied **10-pin to 16-pin adapter ribbon** to connector **X23** on the main PCB, where pins 3-8 are
ground and pins 9-10 are **+12 V DC** (the case's supply must manage 1 A). Then:

- the **3.5 mm `MAIN AUDIO` jack replaces the rear 1/4" outputs**, which are no longer present;
- the **MIDI channel is automatically channel 1**, because the DIP switches are gone - and to change it you must
  first disable the switches by SysEx, then send the channel by SysEx (see §6).

## 3. Sync, Clock & MIDI Routing Rules

- **No clock of any kind** - no MIDI clock, no arpeggiator, no sequencer, no tempo. The VCA envelope is the only
  time base, and it is triggered by notes.
- **One MIDI channel, 1-16**, from the **4 rear DIP switches** or from SysEx. Racked in a Eurorack case the switches
  are gone, the unit **boots on channel 1**, and the channel can only be changed by SysEx - after first disabling
  the (absent) switches, which is the two-step procedure §2 quotes.
- **`MIDI THRU` is a hardware thru**: it passes what arrives at MIDI IN to the next unit in the chain.
- **USB is class-compliant USB-MIDI** with in and out, so a computer can play it and it can send.
- **Poly Chain** makes several units polyphonic - up to **16 voices** according to the cover. Rules the manual
  states: every unit must be on the **same MIDI channel**; the chain runs MIDI THRU to MIDI IN; **`Poly Chain` is
  switched on for the first unit**, and **the device IDs are set per unit** so the chain can address them.
  The manual's own note gives the numbering as first = Device ID 0, second = 1, third = 3 - transcribed as printed,
  because a step of 0, 1, 3 looks like a typo rather than a rule.
- **Poly chain changes note behaviour**, and the manual prints both tables rather than describing them:
  - *Old style (v1.0.5)*: unit 3 takes the third note only while three notes are held; the earlier units keep
    sounding the notes they already hold.
  - *New style (v1.0.6)*: unit *n* sounds only the *n*-th simultaneous note, so each unit is silent until its turn
    comes. "Turning on the Poly Chain will affect the note priority function."
- **Retriggering style** likewise has two firmware behaviours, printed as a two-row table: with old style, releasing
  the first of two held notes re-triggers; with new style it does not. This is what the `Multi Trigger` setting
  chooses.
- **No program change, no CC map, no velocity and no Omni are documented anywhere** - the machine answers notes,
  pitch bend and the modulation wheel, and everything else is SysEx.
- **The firmware is updateable** from a file downloaded from the manufacturer's site.

## 4. MIDI CC & NRPN Reference Table

**There is no CC map and no NRPN implementation.** As on the Model D, the parameter surface is a **SysEx** command
set, recorded here in place of a CC table.

### SysEx data format

```
F0 00 20 32 aa bb cc dd ee ff F7
```

`00 20 32` is the manufacturer ID (Behringer GmbH), `aa` is reserved, `bb` is the device ID (`00`-`0F`, or `7F` for
all devices - "the same as the Poly Chain ID. It is not the MIDI Channel"), `cc`/`dd` are the main/sub parameter
numbers and `ee`/`ff` are the value MSB and LSB. **All command parameters are hexadecimal.**

### SysEx command table (verbatim, with the printed defaults)

| cc (main) | dd (sub) | Description | ff (parameter range) | Default |
| :--- | :--- | :--- | :--- | :--- |
| | 00 | MIDI Channel | 0 to 15 | 0 |
| | 01 | Key Priority (in poly chain mode restricted to LOW) | 0-LOW, 1-HIGH, 2-LAST | 0-LOW |
| | 02 | Multi Trigger | 0-OFF, 1-ON (1.05 style), 2-ON (1.06 style) | 0-OFF |
| | 03 | Pitch Bend semitones (pitch wheel range; effective when the bend range is not fixed) | 0 to 12 | 12 |
| 0xA Global Setting | 06 | MIDI IN Transpose | 0 to 24 (range -12 to +12, so 12 is no transpose) | 12 |
| | 07 | MIDI Note Zero Volts | 0 to 127 | 36 |
| | 08 | Poly Chain | 0-OFF, 1-ON | 0-OFF |
| | 09 | Device ID (Poly Chain ID) | 0-15 | 0 |
| | 0A | Enable/Disable MIDI Channel Switches | 0-Enable, 1-Disable | 0-Enable |
| | 0B | Modulation Curve | 0-Soft, 1-Med, 2-Hard | 0-Soft |
| | 0C | Pitch Bend Mode | 0-PitchBend Range Fixed, 1-PitchBend Range Settable | 0-Fixed |
| | 0D | Poly Chain Style | 0-New Style, 1-Old Style | 0-New Style |
| 0xB | | Restore Global Settings | | |
| 0xE | | Start User Pitch CV Calibration | | |
| 0xF | | Restore Default CV Calibration | | |

### Command examples (verbatim)

| Function | SysEx command string |
| :--- | :--- |
| Set MIDI Channel to 13 | `F0 00 20 32 00 7F 0A 00 00 0C F7` |
| Set Key Priority to last | `F0 00 20 32 00 7F 0A 01 00 02 F7` |
| Turn on Multi Trigger (1.05 style) | `F0 00 20 32 00 7F 0A 02 00 01 F7` |
| Set Pitch Bend semitone to 11 | `F0 00 20 32 00 7F 0A 03 00 0B F7` |
| Set MIDI IN Transpose to +8 | `F0 00 20 32 00 7F 0A 06 00 14 F7` |
| Set Note C5 as Zero Volts | `F0 00 20 32 00 7F 0A 07 00 48 F7` |
| Turn on Poly Chain | `F0 00 20 32 00 7F 0A 08 00 01 F7` |
| Set Device ID to 5 | `F0 00 20 32 00 7F 0A 09 00 05 F7` |
| Disable MIDI Channel Switches | `F0 00 20 32 00 7F 0A 0A 00 01 F7` |
| Set Modulation Curve to Medium | `F0 00 20 32 00 7F 0A 0B 00 01 F7` |
| Make pitch bend range effective | `F0 00 20 32 00 7F 0A 0C 00 01 F7` |
| Set poly chain style to old style | `F0 00 20 32 00 7F 0A 0D 00 01 F7` |

Note the address byte: the examples use `bb = 7F`, i.e. "all devices", rather than the unit's own ID.

## 5. MIDI Implementation Matrix

**The manual contains no MIDI implementation chart.** This matrix records only what its text states.

| Message class | Documented behaviour |
| :--- | :--- |
| Note on / note off | received; monophonic, with `Key Priority`, `Multi Trigger` and poly chain deciding overlap |
| Velocity | **not mentioned anywhere in the manual** |
| Pitch bend | received; 0-12 semitones via SysEx, fixed or settable by `Pitch Bend Mode` |
| Modulation wheel | **not documented** - the panel has no modulation-depth control the manual ties to a wheel |
| MIDI Controllers | **no CC map exists** |
| Channel aftertouch | **not documented** |
| Program change | **not implemented** - there are no programs to change |
| Bank select / Omni | **not documented** |
| MIDI clock / transport | **not implemented** |
| System exclusive | received: the global settings of §4, plus the CV-calibration commands |
| USB-MIDI | class-compliant input and output |

## 6. Global Settings & Key Button Combos

- **The stored settings are the SysEx globals** of §4 (MIDI channel, channel switches, key priority, multi trigger,
  bend semitones and mode, MIDI IN transpose, note zero volts, poly chain and its style, device ID, modulation
  curve), all with the printed defaults.
- **There is no A-440 switch on this instrument.** The manual's SysEx note refers to "the recommended A-440 method"
  for switching Poly Chain on, but the panel list (items 1-37) contains no A-440 control and no power-on mode table -
  that apparatus belongs to the Model D manual this text was adapted from. **On the Wasp Deluxe those settings can
  only be set by SysEx.**
- **The same adaptation shows elsewhere**: the description of `MIDI THRU` says the data is "commonly sent to another
  MODEL D synthesizer to run a Poly Chain" - a leftover product name. It does not change what the jack does.
- **Changing the MIDI channel in a rack** is the two-step procedure the manual gives: (1) disable the MIDI Channel
  Switches by SysEx, then (2) send the new channel by SysEx. On the desktop, the four rear switches do it directly.
- **Panel controls that change behaviour rather than sound**: the `HOLD` switch (sustains the note indefinitely at
  the point of the envelope) and `SUSTAIN LEVEL/REPEAT` at its counter-clockwise end (the note repeats, with `ATTACK`
  and `DECAY` setting the repeat speed).
- **No factory knob positions exist.** As on the Model D the instrument is analogue and remembers nothing, so the
  only documented defaults are the SysEx column above.

## 7. Complete Manual Reference

One line per control. The **jacks** are in §2 and are not repeated; the manual's own walkthrough is a tutorial and is
not reproduced.

### Keyboard section

| # | Control | What it does |
| :--- | :--- | :--- |
| 1 | `BEND` | shifts keyboard pitch up (clockwise) or down |
| 2 | `TUNE` | fine pitch of the keyboard |
| 3 | `GLIDE` | rate of change from one note to the next; clockwise slows the shift |

### Oscillators section

| # | Control | What it does |
| :--- | :--- | :--- |
| 4 | `FT` (upper) | pitch of the upper oscillator |
| 5 | `WIDTH %` | width of the upper oscillator's sound |
| 6 | `WAVEFORM` (upper) | OFF leaves an unaltered sine; then sawtooth, square, and `ENH` (an enhancer that adds punch and clarity) |
| 7 | `FT` (lower) | pitch of the lower oscillator |
| 8 | `PITCH` | offsets the lower oscillator against the upper one, creating modulation effects |
| 9 | `WAVEFORM` (lower) | as the upper oscillator |
| 10 | `MIX` (`OSC 1` / `OSC 2`) | blend of the two oscillators |
| 11 | `EXT.` | blend of the external audio input into the mix |

### Control oscillator section

| # | Control | What it does |
| :--- | :--- | :--- |
| 12 | `NOISE` | white noise mixed in, for percussion sounds |
| 13 | `FREQUENCY` | speed of the control oscillator |
| 14 | `PITCH MOD.` | varies the pitch difference between the two main oscillators |
| 15 | `WAVEFORM` switch | six positions: sine, rising sawtooth, falling sawtooth, square, `NOISE`, `RND` (random) |

### Filter section

| # | Control | What it does |
| :--- | :--- | :--- |
| 16 | `FREQ.` | cutoff frequency |
| 17 | `Q` | filter **width** for band-pass and notch, filter **slope** for low-pass and high-pass |
| 18 | `FILTER` | four modes: `LO`, `BAND`, `NOTCH`, `HI` |

### Envelope generators

| # | Control | What it does |
| :--- | :--- | :--- |
| 19 | `VCA ENV. ATTACK` | speed of the note onset |
| 20 | `VCA ENV. DECAY` | how fast the note decays while held, and how it fades after release |
| 21 | `VCA ENV. SUSTAIN LEVEL / REPEAT` | level held while a key is down; at the counter-clockwise end the note repeats, with ATTACK and DECAY setting the repeat speed |
| 22 | `HOLD` switch | sustains the note indefinitely at the point of the envelope |
| 23 | `CONTROL ENV. ATTACK` | speed of the filter onset |
| 24 | `CONTROL ENV. DECAY` | how fast the filter cutoff decays |
| 25 | `CONTROL ENV. DELAY / REPEAT` | delays the filter attack by up to 1 second |

### Output and power

| # | Control | What it does |
| :--- | :--- | :--- |
| 26 | `VOLUME` | final volume at the main audio and main out jacks |
| 27 | `PHONES` knob | headphone volume for the 3.5 mm jack above it |
| 32 | `POWER` LED | lit when the unit is on (the switch is on the rear) |
| 36 | `POWER` switch | rear panel on/off |
| 37 | `DC INPUT` | 12 V DC adaptor, 100-240 V mains on the adaptor side; supplied adaptor only |
