---
device_id: "arturia_microfreak"
manufacturer: "Arturia"
model: "MicroFreak"
manual_version: "User Manual 3.0 (revision date 9 February 2021)"
---

## 1. Architecture & Signal Flow

The MicroFreak is a **paraphonic four-voice digital/analog hybrid synthesizer with a 25-key touch-capacitive
keyboard**. The manual's own sentence: *"The MicroFreak is a paraphonic four-voice synthesizer. You can trigger
the voices independently when this knob is lit. Their sound will be similar as they all share the same analog
filter."* It is **one-part** (single MIDI channel, `multitimbral_parts: 1`) - paraphony is not multitimbrality.

**Signal path.** *"The Digital Oscillator generates a waveform, which is then sent to the Filter and an analog VCA.
The main Envelope is hardwired (a fixed connection) with the VCA. When you press the "Amp Mod" button the main
envelope controls the internal analog VCA. When off, the keyboard Gate signal controls the VCA."* The main envelope
is also hardwired to filter cutoff through the `Filter Amount` knob; turning that knob lights the
"envelope to filter" matrix point.

**Building blocks.**

| Block | Manual's description |
| :--- | :--- |
| Digital oscillator | Engine type selectable; `Wave`, `Timbre` and `Shape` encoders. The 3.0 engine list (§6.3) is BasicWaves, SuperWave, Wavetable, Harmo, KarplusStr, V.Analog, Waveshaper, Two Op.FM, Formant, Chords, Speech, Modal, Noise, Bass, Sawx, Harm and Vocoder. |
| Analog filter | Low Pass, Band Pass and High Pass modes (§7.1), with `Cutoff` and `Emphasis/Resonance`; both are matrix destinations. |
| Cycling Envelope | `Rise`, `Fall`, `Hold`, `Amount`; a matrix source, and its stages are CC destinations (24 / 28 / 102 / 103). |
| Envelope Generator | `Attack`, `Decay/Release`, `Sustain`, `Filter Amt`; hardwired to the VCA and to the filter. |
| LFO | Waveform, `Rate`, retrigger modes (`OFF` / `ON` / `Legato`), free or clock-synced. |
| Modulation matrix | Three assign columns (`Assign1`-`Assign3`) crossed with sources and destinations; matrix points can themselves be modulated ("Modulating Modulation"). |
| Paraphonic voice control | Four voices sharing one filter; each voice has an internal VCA envelope, so per-voice amplitude is possible. |

**Sequencing.** Two paraphonic sequencers (`A` and `B`), each with **four modulation tracks**, plus an
**arpeggiator**; `Shift + Arp | Seq` toggles between them. Both can transmit MIDI (`Arp/Seq MIDI out`).
*"Paraphonic means that they can record and play back up to four voices, sharing the same filter, simultaneously."*

**Presets.** 128 factory presets; user saves live in the range **129-384**. The manual separates two kinds of
Utility settings and says so explicitly: *"In Utility, you'll find settings that you can use to change the standard
configuration of the current preset. These settings are saved with the preset."* The `Preset` category of the
Utility table is therefore **preset content** (volume, scale, bend range, LFO retrig, envelope legato, press mode,
velocity amp mod, glide mode, unison spread/count, sequence length, default gate length, per-track smoothing),
while `MIDI`, `Sync`, `CV/Gate`, `Browsing`, `Master tuning` and `Misc` are machine-level.

**Vocoder Edition.** A separate edition of the same instrument: it adds a **gooseneck microphone inserted into the
headphones jack** (§19.3) and 16 extra Vocoder presets at memory locations **304-320** (§19.9). The manual documents
both editions; which one a unit is belongs to the unit, not to this architecture.

## 2. Physical I/O & Electrical Specs

Section 2.6 prints a connector overview table. **Verbatim:**

| Purpose | Connector type |
| :--- | :--- |
| Audio output | 6.35 mm (1/4'') TS or symmetrised TRS output |
| Headphones | 3.5 mm (1/8") TRS jack (signal is mono) |
| MIDI input & output | 1/8" TRS jack (see note below) |
| USB | Standard USB type B |
| Power | DC input: internal 2.1 mm, external 5.5 mm |

*"Note: Please use the included adapter (1/8" TRS jack to 5-pin DIN, grey) to connect your external MIDI devices to
the MicroFreak"* - repeated in §17. There is **no 5-pin DIN socket on the unit**: both MIDI jacks are 3.5 mm TRS
and need the supplied adapters.

**Rear panel, in panel order** (§3.2): audio output, headphones, `Pitch` / `Gate` / `Pressure` outputs, `Clock` in
and out, `MIDI` in and out, `USB`/DC in, power switch, power connector.

| Jack | What the manual says |
| :--- | :--- |
| Audio output | *"The Line output is a 6.35 mm TRS jack. It's output is monaural. ... Line out is symmetrical/balanced type output. This is a symmetrised TRS jack, connecting a TRS jack will improve the signal-to-noise ratio."* |
| Headphones | *"standard 3.5 mm TS or TRS jack"*; the output is **monaural**, so stereo headphones carry the same signal on both sides. On the Vocoder Edition this jack also takes the microphone. |
| Pitch / Gate / Pressure | Three CV outputs, one jack each: `CV` (pitch), `Gate` (trigger) and `Pressure` (pressure **or** velocity, chosen by `Press mode`). *"There is only one pitch CV output at the rear"* - a sequence step's lowest note, or the last key played. |
| Clock in / out | *"The use of a TRS jack provides both clock and start signals. A TS jack provides only clock signals."* |
| MIDI in / out | 1/8" TRS each, via the supplied grey `1/8" TRS jack to 5-pin DIN` adapter. |
| USB | USB **type B**: *"provides the power and data connections to a computer. It can also be used with a standard USB mobile phone charger (5V, 500mA)"*; also the MIDI Control Center link (settings, firmware, preset management). |
| Power connector | Barrel, *"internal 2.1 mm, external 5.5 mm"*; *"Please only use the Power Supply provided by Arturia"* - the manual prints **no voltage, current or polarity**. |
| Power switch | Recessed; `OFF` / `USB power` / `DC power`. *"When both are connected, DC is used. If you plug in DC power the MicroFreak will reset."* |

**Not printed anywhere in this manual, and therefore not asserted here:** the plug size of the `CV`, `Gate`,
`Pressure`, `Clock in` and `Clock out` jacks (the connector table lists only audio, phones, MIDI, USB and power);
the **TRS MIDI polarity** (Type A or Type B) of the supplied adapter; the DC supply's voltage, current and
polarity; weight, dimensions and power consumption (the manual has no specification page). It does recommend
*"shielded and less than 3 meters long cables for Audio, and ferrite equipped CV/Gate cables"*.

Owner-confirmed on 2026-11-29, because the manual omits them: the five CV/clock jacks are **3.5 mm**, the
supplied adapter is **Type B**, and the supply is **12 V DC / 1 A, centre positive** into the printed
5.5 x 2.1 mm barrel. The unit owned here is the standard edition, not the Vocoder Edition.

## 3. Sync, Clock & MIDI Routing Rules

**Where tempo can come from** (`Sync > Source`): `Int`, `USB`, `MIDI`, `Clock`, `Auto`. `Clock` is the analog
`Clock in` jack; `Auto` follows whatever is present. `Sync > Clock` sets the analog pulse standard: `One step`,
`2PPQ`, `24PPQ`, `48PPQ` - *"The Clock input and output can synchronize with older clock types such as 24 pulses per
quarter note (24 ppq), 48 ppq, 2 ppq, or even a single pulse per step."*

**The unit transmits clock too.** §13: *"In "Play" mode the MicroFreak will send MIDI clocks and analog clock
signals that you can use to sync an external sequencer. When you toggle between Play and Stop the MicroFreak will
send MIDI start and stop signals that will start/stop external sequencers."* So it can be a clock **master**, on
MIDI OUT and on `Clock out`, with transport start/stop. A rig must therefore not have it and another unit both
sending clock into the same receiver.

**One MIDI port, 16 channels.** *"MicroFreak sends and receives on one 16-channel MIDI port."*

| Setting | Options (manual) | Effect |
| :--- | :--- | :--- |
| `Input chan` | `All`, `1 … 16`, `None` | The channel it answers. `None` receives nothing. |
| `Output chan` | `1 … 16` | Transmit channel. §17.5 adds: *"By default, it will transmit on all channels"* - which the Utility list cannot express, so **no default is recorded** for this setting (see §7, inconsistencies). |
| `Output dest` | `None`, `USB`, `MIDI`, `BOTH` | Where MIDI data leaves. `BOTH` puts the same stream on USB and on the TRS MIDI OUT. |
| `Thru` | `Off`, `On` | *"When "On", MIDI In data is echoed to the MIDI Out."* This is a **soft thru on the OUT jack** - there is no THRU socket. |
| `Merge` | `USB+KBD`, `MIDI+KBD`, `BOTH+KBD` | How keyboard data is merged into the stream. |
| `Local` | `Off`, `On` | *"Turn local editing of parameters (knobs) on or off; default is "on""*. `Off` disconnects keyboard and panel from the engine while still transmitting. |
| `Arp/Seq MIDI out` | `Off`, `On` | Whether the arpeggiator/sequencer transmits notes. |
| `Knob send CCs` | `Off`, `On` | Whether the encoders transmit CC. With `Off`, no knob data leaves the unit. |

**No hardware MIDI THRU.** The only forwarding path is the `Thru` menu echo, so a rig that chains three devices
through the MicroFreak depends on a saved menu state - and `Thru = On` while the unit also sends its own clock and
CC turns MIDI OUT into a merger.

**CV/Gate rules.** `Pitch format` = `1V/Oct` (0-10 V, Eurorack), `Hz/V` or `1.2V/Oct` (Buchla); `Gate format` =
`S-Trig`, `V-Trig 5V` or `V-Trig 12V`; `Pressure range` = 1 V … 10 V; `0V reference` and `1V reference` pick the
note that outputs 0 V / 1 V. One pitch CV only, so **chords reach MIDI but not CV**: *"When you play back a sequence
pattern a step's lowest note will be transmitted. When playing the keyboard the last note you play will be
transmitted."*

**Polyphony limit.** Four paraphonic voices share one filter; anything beyond four notes exists only in MIDI
(*"if you play a ten note chords all of that data will be transmitted over MIDI"*).

## 4. MIDI CC & NRPN Reference Table

Appendix D (`## 21.1. What are CC# values?`) prints the list below. **Verbatim, all 21 rows:**

| Parameter | CC number |
| :--- | ---: |
| Spice | 2 |
| Glide | 5 |
| Oscillator Type | 9 |
| Oscillator Wave | 10 |
| Oscillator Timbre | 12 |
| Oscillator Shape | 13 |
| Filter Cutoff | 23 |
| Cycling Env Amount | 24 |
| Filter Amount | 26 |
| Cycling Env Hold | 28 |
| Envelope Sustain | 29 |
| Keyboard Hold (toggle) | 64 |
| Filter Resonance | 83 |
| ARP/SEQ rate (free) | 91 |
| ARP/SEQ rate (sync) | 92 |
| LFO rate (free) | 93 |
| LFO rate (sync) | 94 |
| Cycling env rise | 102 |
| Cycling env fall | 103 |
| Envelope Attack | 105 |
| Envelope Decay | 106 |

**NRPN: none documented.** The manual describes no NRPN or RPN messages anywhere; there is no NRPN table to
preserve.

**Both directions.** The encoders transmit these numbers when `Knob send CCs` is `On`, and the unit responds to
them as if a knob had been turned: *"sending CC# 23 with a value of 0 closes the Filter completely, sending CC# 23
with a value of 127 opens it fully"*. Values are 0-127.

**Count inconsistency (recorded, not reconciled):** §17.8 says *"All in all, there are 20 different CC# codes
available to control parameters on the MicroFreak"*, while Appendix D lists **21**. Nothing in the manual says
which row the sentence forgot, so this file claims the 21 printed rows and no others.

## 5. MIDI Implementation Matrix

**This manual prints no MIDI implementation chart** (unlike, say, the JV-1080). The matrix below is therefore
assembled from statements elsewhere in the manual, each with its section; anything the manual never states is
marked **not documented** rather than guessed.

| Message | Receive | Transmit | Source of the claim |
| :--- | :--- | :--- | :--- |
| Note On / Off | yes | yes | Keyboard and sequencer play; §17.5.1, §13 |
| Velocity | yes | yes | Touch keyboard; `Press mode = Velocity`; §3.1.3.6, §13 |
| Aftertouch (channel) | yes | yes | Touch keyboard; `Press mode = Aftertouch`; *"everything will be transmitted via MIDI including aftertouch and velocity"* (§13) |
| Pitch bend | yes | yes (Bend strip) | §3.1.3.7, §17 |
| Control Change | yes | yes, when `Knob send CCs = On` | §17.8; Appendix D |
| Program Change | **not documented** | **not documented** | The manual never mentions program or preset change over MIDI |
| MIDI Clock | yes (`Sync > Source` = `USB` / `MIDI` / `Auto`) | yes, in `Play` | §17.2, §13 |
| Start / Stop / Continue | not documented | Start/Stop: yes | *"When you toggle between Play and Stop the MicroFreak will send MIDI start and stop signals"* (§13) |
| SysEx | not documented over the MIDI jacks | not documented over the MIDI jacks | The MCC manages presets and firmware over **USB** (§14.2); no MIDI SysEx message list is printed |
| Local On/Off | yes (menu setting) | n/a | §17.4 |
| Soft thru (`Thru`) | n/a | echoes MIDI IN to MIDI OUT | §14.1 |
| All Notes Off / Reset | not documented | not documented | - |
| Song Position / Song Select | not documented | not documented | - |

**The gap that matters for a rig:** program-change reception is not documented, so a rig must not rely on it.
Whether the hardware answers PC in practice is an owner check (send PC 1-8 and watch whether the preset changes);
this file records `program_change_rx: false` until that is measured - the same treatment the Octatrack received.

## 6. Global Settings & Key Button Combos

The Utility/MIDI Control Center table (§14.1) is the machine's menu surface. `x` = present in the Utility menu;
`0` = present in the MCC but not on the panel (as printed). The `Preset` category is saved with the preset
(content); everything else is machine-level.

| Category | Parameter (as printed) | Options as printed | Utility | MCC |
| :--- | :--- | :--- | :---: | :---: |
| Preset | Preset Volume | `[-12 to +12]` | x | 0 |
| Preset | Scale | `global, off, major, minor, harmominor, dorian, mixolydian, blues, penta` | x | 0 |
| Preset | Root Note | `C, C#, D, D#, E, F, F#, G, G#, A, A#, B` | x | 0 |
| Preset | Bend Range | `[0 … 24]` | x | 0 |
| Preset | LFO retrig | `[OFF, ON, Legato]` | x | 0 |
| Preset | Envelope Legato | `[OFF, ON]` | x | 0 |
| Preset | Press mode | `[Aftertouch, Velocity]` | x | 0 |
| Preset | Velo Amp Mod | `[0 … 10]` | x | 0 |
| Preset | Glide mode | `[Time, Sync, Rate]` | x | 0 |
| Preset | Unison Spread | `[0.001-12.000]` | x | 0 |
| Preset | Unison Count | `[2-4]` | x | 0 |
| Preset | Seq Length | `[4 … 64]` | x | 0 |
| Preset | Default gate length | `[5 … 85]`, *"Default length is 45"* | x | 0 |
| Preset | Seq 1-4 smooth | `[OFF, ON]` (one per modulation track) | x | 0 |
| MIDI | Input chan | `[All, 1 … 16, None]` | x | x |
| MIDI | Output chan | `[1 … 16]` | x | x |
| MIDI | Output dest | `[None, USB, MIDI, BOTH]` | x | x |
| MIDI | Local | `[Off, On]`, *"default is on"* | x | x |
| MIDI | Arp/Seq MIDI out | `[Off, On]` | x | x |
| MIDI | Thru | `[Off, On]` - *"MIDI In data is echoed to the MIDI Out"* | x | x |
| MIDI | Knob send CCs | `[Off, On]` | x | x |
| MIDI | Merge | `[USB+KBD, MIDI+KBD, BOTH+KBD]` | x | x |
| Sync | Source | `[Int, USB, MIDI, Clock, Auto]` | x | x |
| Sync | Clock | `[One step, 2PPQ, 24PPQ, 48PPQ]` | x | x |
| Sync | Global Tempo | `[Off, On]` - *"the tempo settings of a preset are ignored"* | x | x |
| CV/Gate | Pitch format | `[1V/ Oct, Hz/V, 1.2V/ Oct]` | x | x |
| CV/Gate | Gate format | `[S-Trig, V-Trig 5V, V-Trig 12V]` | x | x |
| CV/Gate | Pressure range | `[1V … 10V]` | x | x |
| CV/Gate | 0V reference | `[C-1 … G8]` | x | x |
| CV/Gate | 1V reference | `[C-1 … G8]` | x | x |
| Browsing | Knob catch | `[Jump, Hook, Scaled]` - *"Scaled ... This is the default mode"* | x | x |
| Browsing | Click to load | `[Off, On]` | x | x |
| Master tuning | Cent offset | `[-50 … 50]` | x | x |
| Master tuning | A Reference | `[427.4- 452.89Hz]` | x | x |
| Misc | Mem protect | `[Off, Factory only, On]` | x | x |
| Misc | Scale (global) | `off, major, minor, harmominor, dorian, mixolydian, blues, penta` | x | x |
| Misc | Root Note (global) | `C, C#, D, D#, E, F, F#, G, G#, A, A#, B` | x | x |
| Misc | KBD sensitivity | `[10% … 100%]` | x | x |
| Misc | Aftertouch curve | `[Lin, Log, Exp]` | x | x |
| Misc | Velocity curve | `[Lin, Log, Exp]` - *"Linear (the default)"* | x | x |
| Misc | Relative Bend | *(no options printed)* | x | x |
| Misc | Reset setting | `[Cancel, Yes]` - factory reset | x | x |
| Misc | User preset erase | `[Cancel, Yes]` | x | x |

**Documented defaults, and only these:** `Local` = `On`; `Knob catch` = `Scaled`; `Velocity curve` = `Lin`;
`Pitch format` = 1 V/Oct (*"By default, the transmitted Pitch voltage is compatible with the 1v per octave
standard"*). `Output chan` is the inconsistency described in §3 - the prose claims "all channels" while the menu
offers 1-16 - so this file records **no** default for it. Every other row's factory default is **not printed**.

**Appendix C cheat sheet (verbatim):**

| Category | Key combination | Function |
| :--- | :--- | :--- |
| Preset | Shift + Preset Encoder | Quick select of "A", "a", "0 and "." character ranges |
| Preset | Long press on Save | Quick save |
| Preset | Press Preset Encoder three times | Resets the current Preset to Init state |
| Matrix | Matrix Encoder | Keep depressed for 0.5 second to reset modulation amount |
| Matrix | Assign1 + any knob | Creates a routing between the assign1 column and the selected knob |
| Matrix | Assign2 + any knob | Creates a routing between the assign2 column and the selected knob |
| Matrix | Assign3 + any knob | Creates a routing between the assign3 column and the selected knob |
| Matrix | AssignX + matrix point | Creates a routing between the assignX column with the selected matrix point |
| Matrix | Shift + Matrix encoder long press | Reset all modulation |
| Seq / Arp | Shift + Arp / Seq | Toggle between Arpeggiator and Sequencer |
| Arpeggiator | Shift + Note on keyboard | Transpose Arpeggio (in Arp Hold mode it lasts until a new Arp is played) |
| Arpeggiator | Shift + Up / A | Transfer current Arpeggio to sequencer A |
| Arpeggiator | Shift + Order / B | Transfer current Arpeggio to sequencer B |
| Sequencer | Up / A + Hold (1 second) | Clear sequence A |
| Sequencer | Order / B + Hold (1 second) | Clear sequence B |
| Sequencer | Oct / Mod + Hold | Erase the current Modulation track; press Hold repeatedly to clear all |
| Sequencer | Shift + Key | Transpose sequence |
| Sequencer | Shift + A/B | Reload pattern A/B as it was previously saved in memory |
| Sequencer | Shift + Rate encoder (step record mode active) | Change sequence length |
| Swing | Shift + Swing | Set Swing rate |
| Cycling Envelope | Shift + Rise | Set Attack shape of Cycling Envelope |
| Cycling Envelope | Shift + Fall | Set Decay shape of Cycling Envelope |

**Front-panel controls, for orientation** (§3.1): top row `Utility`, `Save`, preset encoder, display, `Master Volume`
and the Matrix; middle row keyboard glide, digital oscillator (`Type`, `Wave`, `Timbre`, `Shape`), analog filter
(`Cutoff`, `Emphasis`), cycling envelope; bottom row octave buttons, `Shift`, `Arp | Seq`, `Rate`, `Hold`, the touch
strip (`Spice`, `Bend`) and the envelope generator.

## 7. Complete Manual Reference

**Source.** `pdfs_to_process/MicroFreak_Manual_3_0_EN.pdf` (5.7 MB) ingested with
`python tools/ingest_manual.py` (Docling, **no OCR** - the PDF has a real text layer) to
`manuals/raw/MicroFreak_Manual_3_0_EN.md` (3,268 lines). Product version **3.0**, revision date **9 February 2021**.
Accented characters arrive mojibake in the raw (UTF-8 read as latin-1: `Frédéric` -> `FrÃ©dÃ©ric`); the content is
unaffected and this normalized file retypes the facts it uses rather than copying prose wholesale.

**Chapter map** (the manual's own numbering):

| Chapter | Title |
| :--- | :--- |
| 1 | Welcome and Introduction |
| 2 | Usage Precautions / Warning / Notice / Register / **2.6 Connecting the MicroFreak to the World** |
| 3 | MicroFreak Overview - **3.2 Rear Panel Overview**, 3.3 Signal Flow |
| 4 | The MicroFreak Presets (incl. 4.5 Understanding Digitally-Controlled Analog) |
| 5 | Making Connections (the Matrix) |
| 6 | The Digital Oscillator - 6.3.1-6.3.17, the engine list |
| 7 | The Filter |
| 8 | The LFO |
| 9 | The Envelope Generator |
| 10 | The Keyboard Section |
| 11 | Using the Icon Strip |
| 12 | The Arpeggiator |
| 13 | The Sequencer (incl. the clock/transport transmission note) |
| 14 | MicroFreak Configuration - **14.1 Utility & MIDI Control Center**, 14.2.1 MCC settings |
| 15 | Using Scales |
| 16 | Paraphonic Chord Mode |
| 17 | Connecting External Gear - 17.1 CV/Gate, 17.2 Clock, 17.4 Local Control, 17.5 MIDI channels, 17.8-17.10 CC |
| 18 | Appendix A: Speech Oscillator |
| 19 | Appendix B: The MicroFreak Vocoder (19.x, Vocoder Edition) |
| 20 | Appendix C: Cheat Sheet |
| 21 | Appendix D: CC# Values (21.1) |
| 22-23 | Software License Agreement, Declaration of Conformity |

**Inconsistencies recorded here rather than smoothed over:**

1. §17.8 says **20** CC# codes; Appendix D prints **21** rows.
2. §17.5 says transmit defaults to **all channels**; the Utility table offers `Output chan [1 … 16]` only.
3. §17.1.1 lists the gate formats as `S-Trig, V-Trig 5V, V-Trig 10V` in prose while the Utility table and MCC
   section print `S-Trig, V-Trig 5V, V-Trig 12V`. The menu values (12 V) are used in this file; the prose "10V" is
   noted as a typo candidate, not as a range claim.

**What this manual does not answer, and where the answer now lives.** CV / Gate / Pressure / Clock jack size,
TRS MIDI polarity of the supplied adapter, the DC supply's voltage/current/polarity and which edition this
particular machine is: the manual is silent, so the owner supplied them on 2026-11-29 - 3.5 mm jacks, **Type B**
adapter, **12 V DC / 1 A centre positive** into a 5.5 x 2.1 mm barrel, standard (non-Vocoder) edition - and they
are recorded in `devices/arturia_microfreak.yaml` and `inventory.yaml` (`microfreak_1`), not invented here.
Still unanswered by either: weight, dimensions, power consumption and the installed firmware.
