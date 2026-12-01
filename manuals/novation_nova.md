---
device_id: novation_nova
manufacturer: Novation
model: Nova
manual_version: "Owner's Manual v4.1 (for Operating System Version 4.1)"
---

# Novation Nova - normalized manual

**Source.** `Y:\Gear_Synth_Novation_Nova\novaownersmanualversion4_1.pdf` (1.3 MB, 183 pp). The PDF has a real text
layer, so it was ingested without OCR; the two cover pages are images and extract nothing. Raw transcript:
`manuals/raw/novaownersmanualversion4_1.md`.

**What the guide does not print.** There is **no specification page**: no polyphony figure, no dimensions, no
weight, no power consumption and no supply rating - only the *model number* of the adapter (`KA60A`). Those
absences are recorded here as absences; nothing is filled in from another source.

## 1. Architecture & Signal Flow

- **Voice.** One voice is one note. A voice contains **three oscillators, two ring modulators and a noise
  generator**, all usable simultaneously, feeding a mixer -> filter -> amplifier -> effects ("Analogue Sound
  Modelling"). Oscillators can also take the two **audio inputs** as their waveform, which is how external audio is
  processed by the synth engine rather than only by the effects.
- **Oscillators.** Waveforms: square, saw, double saw, audio input 1, audio input 2 (the packed-NRPN 0 list prints
  exactly these). Per oscillator: octave -2..+2, semitone -12..+12, fine tune, pulse width, soften, sync and a mix
  level; ring modulators `1*2`, `2*3`, `1*3`; noise generator with its own mix level.
- **Filter.** Types: low-pass, high-pass, band-pass, `FilterRes` variants of all three and notch; **slope 12, 18 or
  24 dB/octave**; cutoff, resonance, overdrive and keyboard tracking.
- **Modulation.** **3 envelopes** (ADSR) and **2 LFOs** per program, plus velocity, aftertouch, mod wheel and a
  **modulation matrix** with a separate page per section (oscillator, filter, amplifier, effects).
- **Program vs Performance.** A **Program** is one sound: three oscillators, two ring modulators, noise, filter,
  amplifier and its own **effects section** and **arpeggiator**, both memorised with the Program. A
  **Performance** is up to **6 Parts**, each with its own Program *and* its own effects section and arpeggiator -
  the guide stresses this is what lets a Part sound identical in Performance mode to Program mode ("the equivalent
  of 6 separate synthesisers"). Because of that the Nova can run **42 effects and 6 arpeggiators at once**.
  There is only **one Arp Speed control per Performance**: changing it on any Part changes all six.
- **Memory.** 128 Performances (bank A) and **256 Programs in two banks (A and B)**. Arp patterns: a **Mono** bank
  of 128 presets, a **Poly** bank of 128 presets and a **User** bank of 128 programmable patterns (000-063
  monophonic, 064-127 polyphonic), 1-64 steps each.
- **Effects** (one section per Part/Program): distortion + EQ (`dist/EQ/config` menu), chorus / flanger / phaser /
  quad chorus, delay, reverb, pan and **vocoder**. The section has series and parallel configurations, and its
  `Copy` button (Performance mode only) pulls a Program's effect settings into the Part buffer.
- **Audio inputs** can be processed two ways: routed to the effects only, or passed through the filter and
  effects (the guide walks through both), and they are the vocoder's modulator source.


## 2. Physical I/O & Electrical Specs

Six audio outputs in **three stereo pairs**, all fed from the mixer:

| Pair | Chassis label | Connector | What the guide says |
| :--- | :--- | :--- | :--- |
| Outputs 1 & 2 | Master 1 (Left) / Master 2 (Right) | **1/4 inch jack sockets** | Stereo **line level**, controlled by the Master Volume knob |
| Outputs 3 & 4 | Aux. Out 3 (Left) / Aux. Out 4 (Right) | **1/4 inch jack sockets** | Stereo line level, in addition to 1 & 2 |
| Outputs 5 & 6 | Headphones | **3.5 mm jack socket** | Stereo headphones; a **breakout cable (not supplied)** turns it into a line-level output pair |

- **Audio inputs 1 & 2**: **1/4 inch jack sockets**, for processing external signals through the synth engine
  and/or the effects. **Input 2 doubles as an expression-pedal / footswitch input** - which of the two it is, is a
  global menu choice (`Pedal mode`).
- **Input sensitivity switch** (rear panel, one switch for both inputs): four positions - one dot = **microphone**
  (greatest sensitivity), two dots = **guitar**, three dots = **consumer -10 dB**, four dots = **professional
  +4 dB**.
- **MIDI IN, MIDI OUT, MIDI THRU**: three sockets; THRU re-transmits what arrives at MIDI IN. The guide names them
  "connectors" and never prints "5-pin DIN" - the class records `din_5`, the MIDI-standard socket.
- **Power**: a **Power Supply Socket** for the supplied **Novation power supply, model `KA60A`**, plus a mains
  socket on that supply and a front-panel on/off switch. The guide prints **no voltage, no current, no polarity and
  no barrel size** - the rating is owner-confirmed, or the class leaves it unstated.

## 3. Sync, Clock & MIDI Routing Rules

- **Global MIDI channel** (Global page 1, range 1-16) is the channel used in **Program mode**, and for SysEx. The
  guide states the factory state plainly: *"check that you are transmitting on MIDI Channel 1 as the Nova is set-up
  to receive on MIDI Channel 1 at the factory"* - so the documented default is **1**.
- **Per-Part channel** (Part Edit `MIDI` menu page 1): range **1-16, Omni, Global**. `Global` makes the Part
  answer the global channel; `Omni` makes it answer every channel. A Part's channel is used for **reception and
  transmission** alike. It can also be set over MIDI by holding `Page Down` and playing a note on the wanted
  channel (not possible for `Omni` or `Global`).
- **Multitimbral use** = Performance mode with each Part on its own channel. The guide's own advice: keep the
  **global channel off the Parts' channels**, because a program change on the global channel changes the whole
  Performance (see the trap notes in section 7).
- **Program change.** On the **global** channel it selects Programs/Performances; on a **Part** channel it changes
  that Part's assigned Program (loading the Program's effects unless the Part's `Effects used` is set to `Part`,
  and always loading its arpeggiator settings). Reception and transmission are separately switchable (`Incoming
  program change` page 13, `Prog change TX` page 14), and each Part has its own `Prog change filt`.
- **Controllers.** Transmission is switchable globally (`Controllers TX`); reception has a global switch
  (`Incoming control change`) **and** a per-Part filter (`Controller filt`). The global filter does **not** filter
  Bank Select (CC 0 / CC 32); the program-change filter does. **CC 2 (breath) is re-mappable** to mod wheel,
  aftertouch, any CC 3-119, pitch bend or selected NRPNs (`Breath control`, Global page 4).
- **Clock.** `MIDI clock` (Global page 4) is **`Int` or `Ext`** - the only two options. The Nova **receives** MIDI
  clock and Start/Stop/Continue and **does not transmit** clock (the implementation chart marks System Real Time
  "transmitted: x", "recognised: o"). The arpeggiator reads Start/Continue: the pattern starts on those messages
  but stays silent until keys are played, then plays the correct step instead of restarting. LFOs, delay times and
  the arpeggiator follow the selected clock source.
- **Arpeggiator output** (Arp menu page 7, `Arpeggio notes to`): `Program Only`, `Program & MIDI` or `MIDI Only` -
  the arp can play the Nova, transmit notes, or both. In Program mode the arp transmits on the global channel; in
  Performance mode on the Part's channel (the global channel if the Part is set to Global/Omni).
- **Banks** (received): bank select is CC 0 (MSB) + CC 32 (LSB). The guide's bank table and its arpeggiator tick
  table are reproduced verbatim below.

|   Bank No | Nova Bank                                      |
|-----------|------------------------------------------------|
|         0 | Program Change Lookup Table Performance Bank A |
|         1 |                                                |
|         2 | RESERVED                                       |
|         3 | RESERVED                                       |
|         4 | RESERVED                                       |
|         5 | Program Bank A                                 |
|         6 | Program Bank B                                 |
|         7 | RESERVED                                       |
|         8 | RESERVED                                       |
|         9 | RESERVED                                       |
|        10 | RESERVED                                       |
|        11 | RESERVED                                       |
|        12 | RESERVED                                       |
|        13 | Arpeggiator Pattern Bank Mono                  |
|        14 | Arpeggiator Pattern Bank Poly                  |
|        15 | Arpeggiator Pattern Bank User                  |

MIDI Clocks ( Ticks )

| Sync Setting               |      |
|----------------------------|------|
| Off                        | NA   |
| 32 Triplet                 | 2    |
| 32nd                       | 3    |
| 16th Triplet               | 4    |
| 16th                       | 6    |
| 8th Triplet                | 8    |
| 16th Dotted                | 9    |
| 8th                        | 12   |
| 4th Triplet                | 16   |
| 8th Dotted                 | 18   |
| 4th                        | 24   |
| 2nd Triplet                | 32   |
| 4th Dotted                 | 36   |
| 2nd                        | 48   |
| 1 Bar Triplet              | 64   |
| 2nd Dotted                 | 72   |
| 1 Bar                      | 96   |
| 2 Bar Triplet              | 128  |
| 1 Bar Dotted               | 144  |
| 2 Bars                     | 192  |
| 4 Bar Triplet              | 256  |
| 3 Bars                     | 288  |
| 5 Bar Triplet              | 320  |
| 4 Bars                     | 384  |
| 3 Bar Dotted ( 4.5 Bars )  | 432  |
| 7 Bar Triplet              | 448  |
| 5 Bars                     | 480  |
| 8 Bar Triplet              | 512  |
| 6 Bars                     | 576  |
| 7 bars                     | 672  |
| 5 Bar Dotted ( 7.5 Bars)   | 720  |
| 8 Bars                     | 768  |
| 6 Bar Dotted ( 9 Bars )    | 864  |
| 7 Bar Dotted ( 10.5 bars ) | 1008 |
| 8 Bar Dotted ( 12 Bars )   | 1152 |

**The program map is bank 0.** With `Incoming program change` set to `Enabled`, a Program Change received while
bank 0 is selected refers to the **Performance Map** (a user-programmable 128-entry table). The Nova is in that
state **at power-on** until a valid Bank Select arrives - which is why a bare program change can select something
unexpected.


## 4. MIDI CC & NRPN Reference Table

The guide prints its controller list as **one run-on paragraph** ("0 - Bank Select MSB 1 - Modulation Wheel
2 - Breath Controller ..."), not as a table. It is reproduced below as a table with **no entry added, renamed or
dropped**: 128 entries, CC 0-127.

| CC | Function (guide wording, verbatim) |
| :--- | :--- |
| 0 | Bank Select MSB |
| 1 | Modulation Wheel |
| 2 | Breath Controller |
| 3 | Arp Pattern Select |
| 4 | Ring Modulator 2 * 3 Mix Level |
| 5 | Portamento Time |
| 6 | Data Entry |
| 7 | Part / Program Volume |
| 8 | Effects Confg Morph Amount |
| 9 | Arp Speed (Internal Clock Rate) [*] |
| 10 | Pan |
| 11 | Osc 1 Fine Tune |
| 12 | Osc 3 Fine Tune |
| 13 | Osc 1 Soften |
| 14 | Osc 2 Soften |
| 15 | Osc 3 Soften |
| 16 | LFO 1 Speed |
| 17 | LFO 1 Delay |
| 18 | LFO 2 Speed |
| 19 | LFO 2 Delay |
| 20 | Osc 1 Pitch Env 2 |
| 21 | Osc 1 Pitch LFO 1 |
| 22 | Osc 1 Pulse Width |
| 23 | Osc 2 Fine Tune |
| 24 | Noise Soften |
| 25 | Osc 2 Pitch Env 2 |
| 26 | Osc 2 Pitch LFO 1 |
| 27 | Osc 2 Pulse Width |
| 28 | Osc 1 Mix Level |
| 29 | Osc 2 Mix Level |
| 30 | Noise Mix Level |
| 31 | Ring Modulator 1 * 3 Mix Level |
| 32 | Bank Select LSB |
| 33 | Osc 3 Mix Level |
| 34 | Filter Tracking |
| 35 | Filter Freq LFO 2 |
| 36 | Osc 1 Mix Env 2 |
| 37 | Osc 2 Mix Env 2 |
| 38 | Osc 3 Mix Env 2 |
| 39 | Noise Mix Env 2 |
| 40 | Osc 3 Pitch Env 2 |
| 41 | Osc 3 Pitch LFO 1 |
| 42 | Osc 3 Pulse Width |
| 43 | Osc 1 Width Env 2 |
| 44 | Osc 2 Width Env 2 |
| 45 | Osc 3 Width Env 2 |
| 46 | Osc 1 Width LFO 1 |
| 47 | Osc 2 Width LFO 1 |
| 48 | Osc 3 Width LFO 1 |
| 49 | Osc 1 Sync |
| 50 | Osc 2 Sync |
| 51 | Osc 3 Sync |
| 52 | Osc 1 Sync Env 2 |
| 53 | Osc 2 Sync Env 2 |
| 54 | Osc 3 Sync Env 2 |
| 55 | Osc 1 Sync LFO 1 |
| 56 | Osc 2 Sync LFO 1 |
| 57 | Osc 3 Sync LFO 1 |
| 58 | Distortion Mod Wheel Depth |
| 59 | Filter Freq Env 3 |
| 60 | Filter Freq LFO 1 |
| 61 | Osc 1 Soften Env 2 |
| 62 | Osc 2 Soften Env 2 |
| 63 | Osc 3 Soften Env 2 |
| 64 | Sustain / Arp Latch |
| 65 | Arp Latch |
| 66 | Osc 1 Pitch Env 3 |
| 67 | Osc 2 Pitch Env 3 |
| 68 | Osc 3 Pitch Env 3 |
| 69 | Osc 1 Width LFO 2 |
| 70 | Osc 2 Width LFO 2 |
| 71 | Osc 3 Width LFO 2 |
| 72 | Filter Res Env 2 |
| 73 | Filter Res LFO 1 |
| 74 | Env 3 Delay |
| 75 | Env 3 Attack |
| 76 | Env 3 Decay |
| 77 | Env 3 Sustain |
| 78 | Env 3 Release |
| 79 | Env 3 Velocity |
| 80 | LFO 1 Speed Env 3 |
| 81 | LFO 2 Speed Env 3 |
| 82 | LFO 1 Offset |
| 83 | LFO 2 Offset |
| 84 | Reverb Mod Wheel Depth |
| 85 | Filter Res Env 3 |
| 86 | Filter Res LFO 2 |
| 87 | Chorus Speed |
| 88 | Chorus Mod Depth |
| 89 | Chorus Feedback |
| 90 | Distortion Level |
| 91 | Reverb Send Level |
| 92 | Delay Send Level |
| 93 | Chorus Send Level |
| 94 | Chorus Mod Wheel Depth |
| 95 | Reverb Decay |
| 96 | Reverb HF Damp |
| 97 | Master Volume Level [*] |
| 98 | NRPN Select LSB |
| 99 | NRPN Select MSB |
| 100 | Reverb Type / Early Ref Level [**] |
| 101 | Delay Time |
| 102 | Delay Feedback |
| 103 | Delay HF Damp |
| 104 | Filter Overdrive |
| 105 | Filter Cutoff Freq |
| 106 | Filter Resonance |
| 107 | Filter Freq Env 2 |
| 108 | Env 1 Attack |
| 109 | Env 1 Decay |
| 110 | Env 1 Sustain |
| 111 | Env 1 Release |
| 112 | Env 1 Velocity |
| 113 | Env 2 Delay |
| 114 | Env 2 Attack |
| 115 | Env 2 Decay |
| 116 | Env 2 Sustain |
| 117 | Env 2 Release |
| 118 | Env 2 Velocity |
| 119 | Delay Mod Wheel Depth |
| 120 | All Sound Off |
| 121 | Reset Controllers |
| 122 | Local Control [*] |
| 123 | All Notes Off |
| 124 | All Notes Off |
| 125 | All Notes Off |
| 126 | All Notes Off |
| 127 | All Notes Off |

**Footnotes the guide prints.** `[*]` - *"Always sent & received on the Global MIDI channel"* (it is attached to
`Arp Speed`, `Master Volume Level`, `Local Control` and, in the NRPN table, to the global-parameter rows).
`[**]` is attached to CC 100 (`Reverb Type / Early Ref Level`) and **no legend for it is printed** - recorded as
missing rather than guessed.

**Contradictions recorded, not smoothed.** (a) The implementation chart's remark row says **"CC 0 ignored"** and
**"CC 99 ignored"**, while the controller list assigns CC 0 = *Bank Select MSB* and CC 99 = *NRPN Select MSB* and
the rest of the guide depends on both. Both statements are printed; which one a given OS honours is unstated.
(b) 128 rows for 128 CC numbers means CC 123-127 are all printed as *All Notes Off*.

**NRPN.** The NRPN table follows verbatim. Docling's table extraction **merged some rows** (two entries share a
line, e.g. `26 | 1A | 26 27 | 0 0 | Osc 2 Mod knob LFO 1 hardness / Osc 2 Mod knob LFO 2 hardness`): the numbers
and descriptions are the guide's, the row boundaries are not. A cleaned copy was not invented.

| NRPN     | Hexadecimal   | LSB   | MSB   | Description                                                 |
|----------|---------------|-------|-------|-------------------------------------------------------------|
| 0 0      |               | 0     | 0     | Mul ti purpose packed NRPN                                  |
| 1        | 1             |       | 0     | Mul ti purpose packed NRPN                                  |
| 2 2      | 1             | 2     | 0     | Osc 1 Mod knob LFO 2 pitch                                  |
| 3        | 3             | 3     | 0     | Osc 1 Mod knob Wh pitch                                     |
| 4        | 4             | 4     | 0     | Osc 1 Mod knob Env 3 width                                  |
| 5 5      |               | 5     | 0     | Osc 1 Mod knob Wh width                                     |
| 6 6      |               | 6     | 0     | Osc 1 Mod knob Env 3 sync                                   |
| 7 7      |               | 7     | 0     | Osc 1 Mod knob LFO 2 sync                                   |
| 8 8      |               | 8     | 0     | Osc 1 Mod knob Wh sync                                      |
| 9 9      |               | 9     | 0     | Osc 1 Mod knob Env 3 hardness                               |
| 10 A     |               | 10    | 0     | Osc 1 Mod knob LFO 1 hardness                               |
| 11       | B             | 11    | 0     | Osc 1 Mod knob LFO 2 hardness                               |
| 12       | 12            |       | 0     | Osc 1 Mod knob Wh hardness                                  |
| 13       | C D           | 13    | 0     | Osc 1 Mod knob Env 3 mix                                    |
| E        |               | 14    | 0     | Osc 1 Mod knob LFO 1 m ix                                   |
| 14 15 F  |               | 15    | 0     | Osc 1 Mod knob LFO 2 m ix                                   |
| 16       | 10            | 16    | 0     | Osc 1 Mod knob Wh mix                                       |
| 17       | 11            | 17    | 0     | Osc 1 Man knob pi tch                                       |
| 18       | 12            | 18    | 0     | Osc 2 Mod knob LFO 2 pitch                                  |
| 19       | 13            | 19    | 0     | Osc 2 Mod knob Wh pitch                                     |
| 20       | 14            | 20    | 0     | Osc 2 Mod knob Env 3 width                                  |
| 21       | 15            | 21    | 0     | Osc 2 Mod knob Wh width                                     |
| 22       | 16            | 22    | 0     | Osc 2 Mod knob Env 3 sync                                   |
| 23       | 17            | 23    | 0     | Osc 2 Mod knob LFO 2 sync                                   |
| 24       | 18            | 24    | 0     | Osc 2 Mod knob Wh sync                                      |
| 25       | 19            | 25    | 0     | Osc 2 Mod knob Env 3 hardness                               |
| 26       | 1A            | 26 27 | 0 0   | Osc 2 Mod knob LFO 1 hardness Osc 2 Mod knob LFO 2 hardness |
| 27 28    | 1B 1C         | 28    | 0     | Osc 2 Mod knob Wh hardness                                  |
|          | 1D            |       |       | Osc 2 Mod knob Env 3 mix                                    |
| 29       |               | 29    | 0     | Osc 2 Mod knob LFO 1 m ix                                   |
| 30       | 1E            | 30    | 0     |                                                             |
| 31 32    | 1F 20         | 31 32 | 0 0   | Osc 2 Mod knob LFO 2 m ix Osc 2 Mod knob Wh mix             |
| 33       | 21            | 33    | 0     | Osc 2 Man knob pi tch                                       |
| 34       | 22            | 34    | 0     | Osc 3 Mod knob LFO 2 pitch                                  |
| 35       | 23            | 35    | 0     | Osc 3 Mod knob Wh pitch                                     |
| 36       | 24            | 36    | 0     | Osc 3 Mod knob Env 3 width                                  |
| 37 25    |               | 37    | 0     | Osc 3 Mod knob Wh width                                     |
|          |               | 38    | 0     |                                                             |
| 38       | 26            |       |       | Osc 3 Mod knob Env3 sync                                    |
| 39       | 27            | 39    | 0     | Osc 3 Mod knob LFO 2 sync                                   |
| 40 41    | 28 29         | 40 41 | 0 0   | Osc 3 Mod knob Wh sync Osc 3 Mod knob Env 3 hardness        |
| 42       | 2A            | 42    | 0     | Osc 3 Mod knob LFO 1 hardness                               |
|          | 2B            |       | 0     | Osc 3 Mod knob LFO 2 hardness                               |
| 43 44 2C |               | 43 44 | 0     | Osc 3 Mod knob Wh hardness                                  |
| 45       | 2D            | 45    | 0     | Osc 3 Mod knob Env 3 mix                                    |
| 46       | 2E            | 46    | 0     | Osc 3 Mod knob LFO 1 m ix                                   |
| 47       | 47            |       | 0     | Osc 3 Mod knob LFO 2 m ix                                   |
| 48       | 2F 30         | 48    | 0     | Osc 3 Mod knob Wh mix                                       |
| 49       | 31            | 49    | 0     | Osc 3 Man knob pi tch                                       |
| 50       | 32            | 50    | 0     | 1*3 Mod knob Env2 mix                                       |
| 51       | 33            | 51    | 0     | 1*3 Mod knob Env3 mix                                       |
| 52       | 34            | 52    | 0     |                                                             |
| 53       | 35            | 53    | 0     | 1*3 Mod knob LFO1 mix mix                                   |
|          |               |       |       | 1*3 Mod knob LFO2                                           |
| 54       | 36            | 54    | 0     | 1*3 Mod knobWh mix 2*3 Mod knob Env2 mix                    |
| 55 56    | 37            | 55    | 0     |                                                             |
|          | 38 39         | 56    | 0     | 2*3 Mod knob Env3 mix                                       |
| 57 58    |               | 57    | 0     | 2*3 Mod knob LFO1 mix 2*3 Mod knob LFO2 mix                 |
| 59       | 3A 3B         | 58    | 0 0   | 2*3 Mod knobWh mix                                          |
|          |               | 59    |       |                                                             |
| 60 61    | 3C 3D         | 60    | 0     | Noise Mod knob Env 2 hardness Noise Mod knob Env 3 hardness |
|          |               | 61    | 0     | Noise Mod knob LFO 1 hardness                               |
| 62 63    | 3E 3F         | 62 63 | 0 0   | Noise Mod knob LFO 2 hardness                               |

| NRPN    | Hexadecimal   | LSB     | MSB   | Description                                          |
|---------|---------------|---------|-------|------------------------------------------------------|
| 64      |               |         | 0     | Noise Mod knob Wh hardness                           |
| 65      | 40 41         | 64 65   | 0     | Noise Mod knob Env 3 mix                             |
| 66      | 42            | 66      | 0     | Noise Mod knob LFO1 mix                              |
| 67      | 43            | 67      | 0     | Noise Mod knob LFO2 mix                              |
| 68      | 44            | 68      | 0     | Noise Mod knob Wh m ix                               |
| 69      | 45            | 69      | 0     | Osc1 Wh LFO 1 intensity                              |
| 70      | 46            | 70      | 0     | Osc2 Wh LFO 1 intensity                              |
| 71      | 47            | 71      | 0     | Osc3 Wh LFO 1 intensity                              |
| 72      | 48            | 72      | 0     | Osc1 Aftertouch LFO1 intensity                       |
| 73      | 49            | 73      | 0     | Osc2 Aftertouch LFO1 intensity                       |
| 74      | 4A            | 74      | 0     | Osc3 Aftertouch LFO1 intensity                       |
| 75      | 4B            | 75      | 0     | Osc1 Sync formant width                              |
| 76      | 4C            | 76      | 0     | Osc2 Sync formant width                              |
| 77      | 4D            | 77      | 0     | Osc3 Sync formant width                              |
| 78      | 4E            | 78      | 0     | Osc1 Key sync                                        |
| 79      | 4F            | 79      | 0     | Osc2 Key sync                                        |
| 80      | 50            | 80      | 0     | Osc3 Key sync                                        |
| 81      | 51            | 81      | 0     | Osc1 Sync skew                                       |
| 82      | 52            | 82      | 0     | Osc2 Sync skew                                       |
| 83      | 53            | 83      | 0     | Osc3 Sync skew                                       |
| 84      | 54            | 84      | 0     | Mul ti purpose packed NRPN                           |
| 85      | 55            | 85      | 0     | LFO 1 Speed Aftertouch depth                         |
| 86      | 56            | 86      | 0     | LFO 2 Speed Aftertouch depth                         |
| 87      | 57            | 87      | 0     | Filter Mod knob Wh frequency                         |
| 88      | 58            | 88      | 0     | Filter Mod knob Wh resonance                         |
| 89      | 59            | 89      | 0     | Filter frequency Wh LFO 2 intensity                  |
| 90      | 5A            | 90      | 0     | Filter resonance Wh LFO 2 intensity                  |
| 91      | 5B            | 91      | 0     | Filter frequency Aftertouch LFO2 intensity intensity |
| 92      | 5C            | 92      | 0     | Filter resonance Aftertouch LFO2 frequency           |
| 93      | 5D            | 93      | 0     | Filter Aftertouch                                    |
| 94      | 5E            | 94      | 0     | Filter Aftertouch resonance                          |
| 95 96   | 5F 60         | 95 96   | 0 0   | Comb filter frequency Comb filter boost              |
| 97      | 61            | 97      | 0     | Effects dry level                                    |
| 98      | 62            | 98      | 0     | Panning speed                                        |
| 99      | 63            | 99      | 0     |                                                      |
| 100     | 64            | 100     | 0     | Panning depth Mul ti purpose packed NRPN             |
| 101     | 65            | 101     | 0     | Delay width                                          |
| 102     | 66            | 102     | 0     | Vocoder balance                                      |
| 103     | 67            | 103     | 0     | LFO 1 speed Wh                                       |
| 104     | 68            | 104     | 0     | depth LFO 2 speed Wh depth                           |
| 105     | 69            | 105     | 0     | Env 1 Wh                                             |
| 106     | 6A            | 106     | 0     | Env 1 Aftertouch                                     |
| 107     | 6B            | 107     | 0     | EQ treble                                            |
| 108     | 6C            |         |       |                                                      |
| 109     | 6D            | 108 109 | 0     | EQ bass Mul ti purpose packed NRPN                   |
| 110     | 6E            | 110     | 0 0   | Mul ti purpose packed NRPN                           |
| 111     | 6F            | 111     | 0     | Part semitone detune                                 |
| 112     | 70            | 112     | 0     | Part cents detune                                    |
| 113     | 71            |         |       |                                                      |
| 114     | 72            | 113 114 | 0 0   | Mul ti purpose packed NRPN Part range highest note   |
| 115     | 73            | 115     | 0     | Part range lowest note                               |
| 116     | 74            | 116     | 0     | Global master tune [*]                               |
| 117     | 75            | 117     | 0     | Breath / Pedal CC02 remap option [*]                 |
| 118     | 76            | 118     | 0     | Arp realtime transpose channel [*]                   |
| 119     | 77            |         | 0     | Arp realtime transpose ref note [*]                  |
| 120     | 78            | 119 120 | 0     | Favourites map edit location [*]                     |
| 121     |               |         | 0     | Favourites map program number [*]                    |
| 122     | 79 7A         | 121 122 | 0     | User pattern number edi t select [*]                 |
|         |               | 123     | 0     | User pattern edit step [*]                           |
| 123 124 | 7B 7C         | 124     | 0     | User pattern edit note value [*]                     |
| 125     | 7D            | 125     | 0     | User pattern edit velocity value [*]                 |
| 126     | 7E            |         | 0     | User pattern edit no. of steps [*]                   |
|         |               | 126     |       | Filter Qnormalise                                    |
| 127     | 7F            | 127     | 0     |                                                      |

**Packed NRPNs.** Three NRPNs are *value maps* rather than parameters - `Packed NRPN 0` (oscillator waveform,
octave and semitone-tune lookups), `Packed NRPN 1` (filter type/slope, breath sensing, arp on/off, and further
switch lookups) and `Packed NRPN 113`. They are two-column data/description tables in the guide (hundreds of rows)
and are kept **verbatim in the raw transcript**; they are lookups for values, not parameters a rig sets, so they
are not re-typed here.

## 5. MIDI Implementation Matrix

The chart page is reproduced verbatim below (its row labels are mangled by table extraction - the *o*/*x* columns
are what matters, and the readable reading follows).

| Function                                                                      | Function                                              | Transmitted                          | Recognised                         | Remarks                                                                                    |
|-------------------------------------------------------------------------------|-------------------------------------------------------|--------------------------------------|------------------------------------|--------------------------------------------------------------------------------------------|
| Basic Channel Changed                                                         | Default                                               | 1-16                                 | 1-16                               | Memorised                                                                                  |
| Mode                                                                          | Default Messages Altered x 888888888888               |                                      | 2 x                                |                                                                                            |
| Note True Number Voice                                                        | nn                                                    | 888888888888                         | nn nn                              |                                                                                            |
| Velocity Note On Note                                                         | Off                                                   | o x                                  | o x                                | Velocity is transmitted by the Arpeggiator.                                                |
| After Keys Touch Ch's                                                         |                                                       | x x                                  | o o                                | Key Aftertouch recognised but treated as Channel Aftertouch.                               |
| Pitch Bender                                                                  | x                                                     |                                      | o 0-12 Semi                        |                                                                                            |
| Control Change                                                                | 3-98, 100-119 ( See Controller                        | Map)                                 | 1-98, 100-119 (See Controller Map) | CC 0 ignored CC 99 ignored CC 2 re-mapable See Controller and NRPN Tables for full details |
| Program Change True*                                                          | o 0-127 888888888888                                  | o                                    | 0-127                              |                                                                                            |
| System Exclusive                                                              | o                                                     |                                      | o                                  | Voice & User Pattern Parameters, Write & Dump requests                                     |
| System Clock Real Time                                                        | x                                                     |                                      | o                                  | Start, Stop, Continue& Clock                                                               |
| Aux Local Off Messages All notes Off Active Sense Reset Control All Sound Off | o x x x x                                             |                                      | o o x o o                          |                                                                                            |
| Mode1: Omni On, Poly Mode2 Omni Off, Poly Version 4.0                         | Mode1: Omni On, Poly Mode2 Omni Off, Poly Version 4.0 | Mode3: Omni Mode4: Omni Date: 3/5/01 | On, Mono Off, Poly o =Yes x = No   | On, Mono Off, Poly o =Yes x = No                                                           |

**Reading it.** Basic channel 1-16, memorised. Notes on/off recognised and transmitted (velocity is transmitted by
the arpeggiator). Key and channel aftertouch recognised, neither transmitted; key aftertouch is **treated as
channel aftertouch**. Pitch bend recognised over 0-12 semitones, not transmitted. Control change 1-98 and 100-119
recognised, 3-98 and 100-119 transmitted. Program change 0-127 both ways. **System exclusive** both ways (voice and
user-pattern parameters, write and dump requests). **System real time (clock, start, stop, continue) recognised and
not transmitted.** Aux messages: local off, all-notes-off, reset-all-controllers, active sense and all-sound-off
recognised; local off transmitted.


## 6. Global Settings & Key Button Combos

`Global` opens **18 pages**; `Page Up`/`Page Down` move between them, the Fast Data knobs change values, and
`Write` stores them (**Memory Protect must be `Off`**). Whatever sound is selected when Global data is written
becomes the **power-up sound**. The guide prints no factory value for any of these pages (it shows *example*
values), with the single exception of the global MIDI channel (section 3).

| Page | Parameter(s) | Range as printed |
| :--- | :--- | :--- |
| 1 | `Master tune` / `Global MIDI chan` | -64..+63 cents / 1-16 (**factory 1**) |
| 2 | `Sysex transmission` | Single program, All programs, Single prog request, All progs request, Single performance, All performances, Single perf request, All perfs request, Single arp pattern, All arp patterns, Single patt request, all patts request, Global parameters, Globals request, Total data, Total data request, Program bank A, Program bank B, Program bank A request, Program bank B request, Performance bank A, Performance bank A request |
| 3 | `Sysex reception` | Disabled, Normal (Rx as sent), All progs to bank A, All progs to bank B, All perfs to bank A |
| 4 | `MIDI clock` / `Breath control` | **Int, Ext** / Off, MW, A/T, CC3-119, Bend, Bend+, Bend-, NRPN75-NRPN77, NRPN95, NRPN96 |
| 5 | `Breath mode` / `Breath sensing` | Absolute, Mod+, Mod- / -5..-1, Norm, +1..+5 |
| 6 | `Arp trans chan` / `Arp trans ref` | 1-16 / C-2..G8 |
| 7 | `Local Control` / `Memory protect` | On, Off ("normally set to On") / On, Off |
| 8 | `Restore from ROM:` | One prog, One perf, One patt, All progs, All perfs, All patts, Prog Ch table, Globals, All data, Prog bank A, Prog bank B, Perf bank A (destructive - `Write` executes it) |
| 9 | `Pedal mode` / `Headphones out` | Off, Breath-T, Breath-R, Sustain, Sustain-I / 1&2, 3&4, 5&6, Mix |
| 10 | `Finder demos` | On, Off |
| 11 | `Vel sensing` / `Knob mode` | Hard, Soft / Normal, Pickup |
| 12 | `Incoming control change` | Enabled, Disabled |
| 13 | `Incoming program change` | Enabled, Disabled - **and prose adds `Program map` as a third state** (see below) |
| 14 | `Prog change TX` / `Controllers TX` | On, Off / On, Off |
| 15 | `Prog change` / `Selects` (program map) | 000-127 / Curr, Prog A, Prog B, Perf A, Arp M, Arp P, Arp U (128-entry table, memorised as Global) |
| 16 | `Arp pattern editing via MIDI` | Off, On, Note only, Vel only, Gate only |
| 17 | `User pattern` / `No of steps` | 000-127 / 01-64 |
| 18 | `Step / Note / Vel. / Gate` | step 01-64; note 01-12 (mono patterns) or -36..+36 (poly); velocity 1-127; gate Norm, Tie, Rest, Glide |

`Headphones out` decides whether outputs 5 & 6 are a headphone monitor of 1&2, of 3&4, a **separate output pair**,
or a `Mix` of everything - so "outputs 5 & 6" is a menu-dependent destination, not a fixed one.

**Part Edit menus** (Performance mode; each Part has its own):
- `Tune`: `Part semitone` -24..+24, `Part detune` -64..+63 cents.
- `Velocity`: `Part velocity curve` Normal, Inverse, Cross fade - High, Cross Fade - Low, To Value 60, From Value
  61, To Value 70, From Value 71, To Value 80, From Value 81, To Value 90, From Value 91, To Value 100, From Value
  101, To Value 110, From Value 111.
- `In/Out` page 1: `Part outputs` **1&2, 3&4, 5&6, 7&8** and `Effects used` Program, Part.
- `MIDI` page 1: `Sustain` (CC 64 behaviour) Enable, Arp Latch, Arp Mute, Part Mute, Enable (I), Arp Latch (I), Arp
  Mute (I), Part Mute (I), Program + 1, Program - 1, Pattern +, Pattern - 1, Voc freeze, Off; and `MIDI channel`
  1-16, Omni, Global.
- `MIDI` page 2: `Prog change filt` On/Off, `Controller filt` On/Off. Page 3: `Expression pedal` On/Off.
- `Polyphony`: Off, Poly, Mono, Prog (Performance) / Poly, Mono (Program).
- `Range`: `Highest note` C0-C8, `Lowest note` C0-C8.

**Contradictions recorded.** (a) `Part outputs` offers **`7&8`** although the chassis has only outputs 1-6 - the
range is inherited from the Supernova series and is printed as-is. (b) Page 13 says the range is *"Enabled &
Disabled"* in one sentence while describing a `Program map` mode in the next; the class keeps all three.
(c) The Polyphony page says the range is *"Off, Poly, Mono & Prog"* and then *"in the Program mode the range is
Poly & Mono"* in the same paragraph.

**Key combos.**
- **Demo mode**: press `Global` (it lights) and then `Finder/Demo`.
- **Write anything** (Program, Performance, Global, pattern): press `Write` on the page showing the parameter -
  `Memory Protect` must be `Off`.
- **Set a Part's channel from the keyboard**: hold `Page Down` and play a note on the wanted channel (not for
  `Omni`/`Global`).
- **Audition a Program without a keyboard**: the six Part buttons play C1, F1, C2, F2, C3, F3 while held.
- **Compare** (in Program edit): press `Compare` to hear the stored version; hold it to read the original knob
  values on the display.
- **Copy** in the effects section (Performance mode only) copies Delay, Reverb, Chorus, Dist/EQ/Config, Pan or
  Vocoder settings from a Program into the current Part.


## 7. Complete Manual Reference

**Traps the guide itself lists** (its troubleshooting chapter - the first place to look when a rig misbehaves):
- **"LFOs, Delays and/or Arpeggiator is stuck/stopped/does not work"**: *"This is almost certainly because ... are
  set to sync to MIDI Clock"* - if `MIDI clock` is `Ext` and no clock is arriving, they stop. *"There is no other
  reason."*
- **"No Sound"**: the guide lists `Local Control` off, a Part's `Polyphony` set to `Off`, Arp Mute active,
  `Arpeggio notes to` set to `MIDI Only`, a Part level of 0, and *"the MIDI clock parameter ... set to external and
  there is no MIDI clock being received"*.
- **Expression pedal** plugged into Input 2 transmits **CC 2 (breath)**; in Performance mode it only reaches a Part
  whose `Expression pedal` is `On` (and which is enabled), and `Pedal mode` must not be `Off` - nor a `Breath-T` /
  `Breath-R` setting when a footswitch is expected.
- **Bank changes over MIDI** are two messages, and the guide's prose gives them as **CC 32 alone** (value 5 =
  Program bank A, 6 = program bank B) while its own bank table lists CC 0 as the MSB half - a printed
  inconsistency. A bare program change on bank 0 hits the Performance Map.
- **Program change / controllers "do not work"**: check the **global** filter (`Incoming program change`,
  `Incoming control change`) *and* the per-Part `Prog change filt` / `Controller filt`.
- **Knobs do nothing**: `Local Control` is `Off` - and the guide warns that with Local off and no MIDI feedback
  loop patched, the panel appears dead while still transmitting.
- **Rear-panel input sensitivity** applies to both inputs at once, one position per source type (mic / guitar /
  -10 dB / +4 dB).
- **Cross-reference drift**: the pedal pages are called "page 3" and "page 4" of the Part MIDI menu in different
  paragraphs (`Expression pedal` vs `Pedal/breath`), and several "refer page N" pointers do not match this PDF's
  pagination. The parameter names above are the stable part.

**Also in the guide**: the effects menus page by page (Delay, Reverb, Chorus, Dist/EQ/Config, Pan, Vocoder), the
Mono and Poly arpeggiator preset-pattern catalogues, a computer-connection chapter (PC, Macintosh, Atari, Amiga,
workstations), the packed-NRPN value maps, an index, and safety/FCC/CE text. None of it changes a port, a channel or
a setting documented above.

- **Not printed anywhere**: output balance, nominal dBu figures, polyphony, dimensions, weight, consumption.
