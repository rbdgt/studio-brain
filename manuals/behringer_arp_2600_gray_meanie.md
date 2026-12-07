---
device_id: "behringer_arp_2600_gray_meanie"
manufacturer: "Behringer"
model: "ARP 2600 Gray Meanie"
manual_version: "Quick Start Guide (43 pages, 12 languages; the English controls run pp. 6-10 and the English specifications sit near the end)"
---

## 1. Architecture & Signal Flow

The Gray Meanie is Behringer's **special edition of the ARP 2600** - a semi-modular analogue synthesizer in a
**19-inch / 95 HP** case. What makes it different from the standard 2600 is one part: it has a **real mechanical
spring reverb** where the standard model uses a digital one.

```
  VCO 1 / VCO 2 / VCO 3  (each: audio or LFO mode, 4 coarse ranges, fine tune, pulse width, sync)
        │  multiple waveform outputs per VCO (saw, pulse, plus tri/sine on 2 and 3)
        ├──────────────► VCF / RESONATOR (4-pole low pass, 4012 or 4072 circuit)
        │                       │
        ├──► RING MOD ──────────┤
        │                       ├──► VCA ─────┐
        └──► NOISE ─────────────┘             ├──► MIXER (2 ch + pan) ──► SPRING REVERB ──► L / R OUT
  AR + ADSR envelopes drive VCF and VCA        (reverb sends and returns are patchable)
  LFO · ENVELOPE FOLLOWER + PREAMP · VOLTAGE PROCESSOR (mult, 2 inverters, lag) · SAMPLE & HOLD · ELECTRONIC SWITCH
```

- **Three VCOs**, each switchable between **audio and LFO ranges** - four audio ranges (10 Hz, 100 Hz, 1 kHz, 10 kHz)
  and four sub-audio ones (0.03 Hz, 0.3 Hz, 3 Hz, 30 Hz) - with fine tune, pulse width, sync to VCO 1, and their own
  waveform output jacks. The **PULSE outputs double as composite outputs**: the panel lets you mix the LFO (VCO 1), the
  noise generator (VCO 2) or the ADSR (VCO 3) into them by slider.
- **The patch bay is "semi-modular" in the original ARP sense: everything is pre-wired, and a 3.5 mm plug breaks the
  pre-wired connection.** The panel even silk-screens which internal connections exist, and each input jack sits above
  the label of the connection it interrupts.
- **VCF/RESONATOR**: one 4-pole low-pass (24 dB/oct) with coarse + fine cutoff and resonance, and a **mode switch
  between the two classic circuits** (4012 or 4072) - the filter is patchable at both its audio inputs and its control
  inputs.
- **AR and ADSR envelopes**, each with its own output jack, a time-factor switch (x0.5 / x1 / x2), a routing switch
  choosing between the S&H clock, GATE IN and TRIG IN, and a **manual trigger button**.
- **VCA** with an initial gain and **linear and exponential control inputs**, plus audio inputs that break the
  pre-wired VCF and ring-mod feeds.
- **Mixer + spring reverb**: two channels into a pan, with post-attenuator taps, a post-mixer jack that can break the
  mixer→pan link, separate reverb sends for left and right, and **parallel 1/4-inch and 3.5 mm stereo outputs**.
- **Voltage processor**: a four-jack multiple, two inverters (one with a -10 V and a keyboard CV input, one with a
  +10 V input) and a lag processor.
- **Sample & hold** with an internal clock (rate and level), an external clock input that disables the internal one, and
  an **electronic switch** A/B/C that is bidirectional and clocked by the S&H.
- **Keyboard section**: MONO or DUO voice mode (the DUO mode is the only polyphony - two notes), repeat
  (keyboard / off / auto), trigger mode (single / multi), portamento with a momentary button, and an **interval latch**
  footswitch jack for DUO mode.
- **No presets.** The sound is the panel and the patch; the only stored setting is the MIDI channel, set by four DIP
  switches.

## 2. Physical I/O & Electrical Specs

Specification page, verbatim where it matters: **3 VCOs** covering 0.03 Hz to 40 kHz in four overlapping ranges;
**LFO 0.25-25 Hz**; **one 4-pole low-pass VCF (24 dB/oct)**; **one VCA**; **AR and ADSR** envelopes; **mechanical
spring reverb**; USB class-compliant type B (Windows 7+, macOS 10.6.8+); **12 V DC / 2000 mA**, 15 W max;
**482 x 356 x 108 mm**, **95 HP**, **5.1 kg**.

### Inputs (3.5 mm TS unless noted)

| Group | Documented |
| :--- | :--- |
| FM control (VCO pitch) | 11 jacks, CV -10 V to +10 V |
| PWM | 2 jacks, CV -5 V to +5 V (1 V per 10 %) |
| VCF audio | 5 jacks, 50 kOhm unbalanced |
| VCF control | 3 jacks, CV -10 V to +10 V |
| VCA audio | 2 jacks, 50 kOhm |
| VCA control | 1 linear + 1 exponential, CV -10 V to +10 V each |
| Mixer audio | 2 jacks, 50 kOhm |
| Reverb left / right inputs | 2 jacks, 50 kOhm |
| Ext vib in | 1 jack, 50 kOhm |
| Envelope follower / preamp in | 1 each, 100 kOhm |
| Ring mod VCO 1 / VCO 2 | 1 each, 100 kOhm |
| Voltage processor -10 V, +10 V, keyboard CV, env follower, inputs 1/3/5 | max. input level +10 V |
| S&H noise-gen input | 1 jack, 50 kOhm |
| S&H external clock | 1 jack, threshold above 3 V |
| Back panel | interval latch 1/4" TRS, portamento footswitch 1/4" TRS |

### Outputs

| Group | Documented |
| :--- | :--- |
| VCO saw | 3 jacks, 1 kOhm |
| VCO pulse | 3 jacks, 800 Ohm |
| VCO triangle | 2 jacks (VCO 2/3), 1 kOhm |
| VCO sine | 2 jacks (VCO 2/3), 1 kOhm |
| VCF out | 1 jack, 1 kOhm |
| AR and ADSR outs | 2 jacks, CV 0 V to +10 V |
| VCA out | 1 jack, 1 kOhm |
| Post-attenuator outs | 2 jacks, 1 kOhm |
| Post-mixer | 1 jack, 1 kOhm (also breaks the mixer-to-pan link when patched) |
| L / R outputs | **2 x 1/4" TS and 2 x 3.5 mm**, 500 Ohm each |
| LFO saw, square, delayed sine | 3 jacks (1 kOhm, 1.8 kOhm, 1 kOhm) |
| Preamp out x10 / x100 / x1000 | 3 jacks, max. gain +20 / +40 / +60 dB |
| Envelope follower out | 1 jack, max. +14 V |
| Ring mod out | 1 jack, -10 V to +10 V |
| Noise out | 1 jack, -10 V to +10 V |
| Inverter 1, inverter 2, lag out | 3 jacks, -10 V to +10 V each |
| S&H internal clock out / S&H out | 2 jacks, max. +10 V / +14 V |
| Trig out, gate out, upper voice, keyboard CV | 4 jacks: +14 V, +10 V, max. +10 V, max. +7 V |
| Phones | 1/8" TRS stereo, max. 5 dBu, 8 Ohm |
| Mult | 4 jacks, all directly connected, usable in either direction |
| Electronic switch A / B / C | 3 jacks, bidirectional (A/C or B/C) |

- **The stereo outputs exist in both formats at once** - a 1/4-inch pair and a 3.5 mm pair carry the same mix, so a rig
  can feed an amplifier and a modular chain without a splitter.
- **The phones jack is 1/8 inch**, unlike every other output here.
- The manual does not print a polarity or barrel size for the 12 V input, and nothing was measured on the unit.

## 3. Sync, Clock & MIDI Routing Rules

- **No MIDI clock, no arpeggiator, no sequencer and no tempo.** The only timebase is the **sample & hold clock** - an
  internal generator with a rate slider and an `EXT CLK IN` jack (threshold above 3 V) that disables the internal one
  when patched. That clock also drives the electronic switch.
- **MIDI channel by four rear DIP switches**, 1-16; the manual points at a table in the document and at the
  silk-screened matrix on the back panel. No factory channel is printed.
- **`MIDI IN` and `MIDI THRU` are 5-pin DIN**, the THRU being a hardware thru. **`USB` is class-compliant USB-MIDI**
  (type B) with in and out.
- **What the manual says about the messages themselves: essentially nothing.** No implementation chart, no controller
  list, no SysEx table - so a rig may assume notes and pitch bend and nothing else, and should verify velocity and
  aftertouch on the instrument before relying on them.
- **The keyboard section is the machine's own "MIDI front end"**: `VOICE MODE` (MONO/DUO), `REPEAT`
  (keyboard / off / auto), `TRIG MODE` (single / multi) and the `KYBD CV`, `GATE OUT`, `TRIG OUT` and `UPPER VOICE`
  outputs, so the Gray Meanie can act as the controller source for the rest of a modular rig.
- **DUO mode is the only polyphony**: two voices, with `UPPER VOICE` carrying the higher note as a CV and the
  `INTERVAL LATCH` footswitch holding the interval between two notes.

## 4. MIDI CC & NRPN Reference Table

**None documented.** This Quick Start Guide contains no Control Change table, no NRPN table, no SysEx commands and no
implementation chart. What it prints about MIDI is limited to the sockets (§2), the four channel switches (§3) and the
class-compliant USB-MIDI statement. Anything a rig needs beyond notes has to be found in the instrument, not in this
book - and a rig that depends on MIDI control of a panel function should be treated as unverified until it is heard.

## 5. MIDI Implementation Matrix

| Message class | Documented behaviour |
| :--- | :--- |
| Note on / note off | not documented, but the instrument is played over MIDI, so notes are the baseline assumption |
| Velocity | **not documented** - verify on the hardware before a rig relies on it |
| Pitch bend | not documented |
| MIDI Controllers | **none documented** |
| Program change | **none documented** - and there is nothing to recall: no presets |
| MIDI clock | **not documented** |
| System exclusive | **none documented** |
| USB-MIDI | class-compliant input and output |

This is the least documented MIDI surface of the five Behringer units onboarded here, and it is recorded as such
rather than inferred from the siblings' manuals.

## 6. Global Settings & Key Button Combos

- **The only stored setting is the MIDI channel** (four rear DIP switches). Everything else is a live panel position or
  a cable.
- **Switches that change how a rig hears it:**
  - `VOICE MODE` MONO / DUO - one note, or two with the upper voice available as its own CV.
  - `REPEAT` keyboard / off / auto - repeating triggers while a key is held, the auto rate coming from the LFO.
  - `TRIG MODE` single / multi - whether a new key re-triggers while others are held.
  - `TIME FACTOR` x0.5 / x1 / x2 on both envelope generators - a coarse range change for all their times.
  - `FILTER MODE` 4012 / 4072 - the two classic ARP filter circuits.
  - `SYNC` on VCO 2 and 3, `AUDIO/LF` on every VCO, `AUDIO/DC` on the ring modulator's VCO 1 input.
  - `MANUAL` buttons on both envelope sections, for triggering without a key.
- **No presets and no memory**: a patch is the panel plus the cables, so a rig is the only place a 2600 patch can be
  written down.

## 7. Complete Manual Reference

Every jack is in §2 with its range. The controls, one line per group:

- **VCO 1 / 2 / 3**: initial frequency (four audio + four sub-audio ranges), fine tune, pulse width, sync, audio/LF
  switch, FM control and PWM inputs, and per-VCO waveform outputs - the pulse output able to carry a composite mix of
  LFO, noise or ADSR.
- **VCF / Resonator**: initial frequency, fine tune, resonance, 4012/4072 mode, output, five audio inputs and three
  control inputs, each breaking its pre-wired connection when patched.
- **AR**: attack, release, time factor, manual button, routing switch (S&H clock / gate in / trig in), output, S&H clock
  input, trig and gate inputs.
- **ADSR**: attack, decay, sustain level, release, time factor, output, gate input, manual button, routing switch.
- **VCA**: initial gain, two audio inputs that break the VCF and ring-mod feeds, linear and exponential control inputs,
  output.
- **Mixer / Reverb**: two audio inputs with attenuators, post-attenuator outputs, post-mixer jack, pan, mixer out,
  reverb out, left and right reverb inputs, and the parallel 1/4-inch and 3.5 mm stereo outputs.
- **Keyboard / Portamento**: trig out, gate out, upper voice, keyboard CV, voice mode, repeat, trig mode, portamento
  on/off, momentary button and amount.
- **LFO**: saw, square and delayed sine outputs, external vibrato input, speed, vibrato delay and depth.
- **Envelope follower / Preamp**: preamp input, gain range (x10 / x100 / x1000), gain slider, preamp output,
  envelope-follower input, sensitivity and output.
- **Ring modulator**: VCO 1 and VCO 2 inputs with level, audio/DC switch, output.
- **Noise**: colour (white / pink / low frequency) and level, with its own output.
- **Voltage processor**: four-jack mult, inverter 1 (-10 V and keyboard CV inputs), inverter 2 (+10 V input), lag
  processor with envelope-follower input and lag output.
- **Sample & hold / Electronic switch**: noise-generator input, internal clock out, S&H out, external clock in, level,
  rate, and the bidirectional A/B/C electronic switch.
