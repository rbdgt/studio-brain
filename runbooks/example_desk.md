# Sample desk — setup guide

Format sample - four units, one clock master, audio into a mixer.

**Status:** 0 errors · 0 warnings · 27 notes · ≈ EUR 898.60

## 1. What you need

| Machine | Role | Price |
| :--- | :--- | :--- |
| Nord Modular (rack) | clock master / lead synth | EUR 300 paid |
| Model:Cycles | drums & percussion | EUR 195 paid |
| Model:Samples | samples & one-shots | EUR 150 paid |
| ZOOM L6max | mixer / monitor feed | EUR 220 paid |

| Cable | Need | Own | Pull | Buy | Cost |
| :--- | :---: | :---: | :---: | :---: | :--- |
| TRS 1/4 · 60 cm | 4 | — | — | 4 | EUR 9.80 (1 × 6-pack) |
| 3.5 mm TRS cable · 60 cm | 2 | — | — | 2 | — |
| TS 1/4 · 60 cm | 2 | — | — | 2 | EUR 11.80 |
| MIDI Type A adapter · 150 cm | 1 | — | — | 1 | EUR 12 |

**Rig total ≈ EUR 898.60** — EUR 865 paid · cables EUR 33.60 · 1 of 8 lines unpriced

_Estimates: cables: thomann 2026-11-23._

## 2. Connect it in this order

- [ ] Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN — MIDI Type A adapter
- [ ] Model:Cycles MIDI OUT / THRU → Model:Samples MIDI IN — 3.5 mm TRS cable
- [ ] Model:Samples MIDI OUT / THRU → ZOOM L6max MIDI IN — 3.5 mm TRS cable
- [ ] Nord Modular (rack) OUT 1 → ZOOM L6max INPUT 1 (XLR/TRS combo) — TS 1/4
- [ ] Nord Modular (rack) OUT 2 → ZOOM L6max INPUT 2 (XLR/TRS combo) — TS 1/4
- [ ] Model:Cycles MAIN OUT L → ZOOM L6max INPUT 5L — TRS 1/4
- [ ] Model:Cycles MAIN OUT R → ZOOM L6max INPUT 5R — TRS 1/4
- [ ] Model:Samples MAIN OUT L → ZOOM L6max INPUT 7L (MONO) — TRS 1/4
- [ ] Model:Samples MAIN OUT R → ZOOM L6max INPUT 7R — TRS 1/4

## 3. Set these machines

### Nord Modular (rack) — clock master / lead synth

#### SYSTEM › SYNTH

| Setting | Value |
| :--- | :--- |
| MIDI CLOCK | `INT` |
| GLOBAL SYNC | `4` |
| MIDI VEL SCALE (Vel Scale Min) | `1` |
| MIDI VEL SCALE (Vel Scale Max) | `112` |

#### Slots

| Slot | Channel |
| :--- | :--- |
| Slot A | `1` |
| Slot B | `2` |
| Slot C | `3` |
| Slot D | `4` |

_8 further setting(s) are not set; this manual documents no factory value for them._

### Model:Cycles — drums & percussion

#### SETTINGS › MIDI › SYNC

| Setting | Value |
| :--- | :--- |
| CLK IN | `on` |
| CLK OUT | `off` |

#### SETTINGS › MIDI › PORTS

| Setting | Value |
| :--- | :--- |
| INP FROM | `MID` |
| OUT TO | `MID` |
| OUT/THRU | `THRU` |

**Not recorded — this rig depends on it:** OUT POL, Delay / Reverb: in_channel.

_9 further setting(s) are not set; this manual documents no factory value for them._

### Model:Samples — samples & one-shots

#### SETTINGS › MIDI › SYNC

| Setting | Value |
| :--- | :--- |
| CLK IN | `on` |
| CLK OUT | `off` |

#### SETTINGS › MIDI › PORTS

| Setting | Value |
| :--- | :--- |
| INP FROM | `MID` |
| OUT TO | `MID` |
| OUT POL | `STD` |
| OUT/THRU | `THRU` |

#### Tracks

| Track | In Channel |
| :--- | :--- |
| Track 1 | `7` |
| Track 2 | `8` |
| Track 3 | `9` |
| Track 4 | `10` |
| Track 5 | `11` |
| Track 6 | `12` |

**Not recorded — this rig depends on it:** Delay / Reverb: in_channel.

_8 further setting(s) are not set; this manual documents no factory value for them._

### ZOOM L6max — mixer / monitor feed

#### MENU › MIXER

| Setting | Value |
| :--- | :--- |
| Mixer Control via MIDI | `off` |

#### MENU › MIDI

| Setting | Value |
| :--- | :--- |
| MIDI Out Mode | `Out` |
| MIDI Channel | `16` |
| MIDI Clock Source | `MIDI IN` |

#### Channels

| Channel | 48V | -20 dB | MONO | USB 1/2 | USB 3/4 |
| :--- | :--- | :--- | :--- | :--- | :--- |
| Channel 1 (mono) | `off` | `on` |  |  |  |
| Channel 2 (mono) | `off` | `on` |  |  |  |
| Channel 5 (stereo, 5L/5R) |  | `on` | `off` |  |  |
| Channel 6 (stereo, 6L/6R) |  | `on` | `off` |  |  |
| Channel 7 (stereo, 7L=MONO) |  | `on` |  | `off` |  |
| Channel 8 (stereo, 8L=MONO) |  | `on` |  |  | `off` |

**Not recorded — this rig depends on it:** Channel 3 (mono): 48V, Channel 4 (mono): 48V, Channel 3 (mono): -20 dB, Channel 4 (mono): -20 dB, Channel 1 (mono): HI-Z, Channel 2 (mono): HI-Z, Channel 3 (mono): HI-Z, Channel 4 (mono): HI-Z.

_1 further setting(s) are not set; this manual documents no factory value for them._

## Appendix A — Power & adapters

| Machine | Power | Polarity | As in YAML |
| :--- | :--- | :--- | :--- |
| Nord Modular (rack) | mains lead (230 V AC) | — | `nord_modular_rack_1` |
| Model:Cycles | 5 V DC / 1 A (Elektron PSU-4/b) | center positive | `cycles_1` |
| Model:Samples | 5 V DC / 1 A (Elektron PSU-4) | center positive | `samples_1` |
| ZOOM L6max | 5 V DC / 1 A or batteries (4 x AA) or USB bus power | — | `l6max_1` |

## Appendix B — Channel plan

| Channel | Answers | Note |
| :---: | :--- | :--- |
| 1 | Nord Modular (rack) Slot A, Model:Cycles Track 1 | layering |
| 2 | Nord Modular (rack) Slot B, Model:Cycles Track 2 | layering |
| 3 | Nord Modular (rack) Slot C, Model:Cycles Track 3 | layering |
| 4 | Nord Modular (rack) Slot D, Model:Cycles Track 4 | layering |
| 5 | Model:Cycles Track 5 |  |
| 6 | Model:Cycles Track 6 |  |
| 7 | Model:Samples Track 1 |  |
| 8 | Model:Samples Track 2 |  |
| 9 | Model:Samples Track 3 |  |
| 10 | Model:Samples Track 4 |  |
| 11 | Model:Samples Track 5 |  |
| 12 | Model:Samples Track 6 |  |
| 16 | ZOOM L6max (MIDI Channel) |  |

_Only channels something listens on are listed - a send cannot collide. Send-only channels sit on the machine cards; controller sends are in appendix C._

## Appendix D — Troubleshooting

**Two-minute check**

- Change the tempo on Nord Modular (rack) - every slaved unit should follow.
- Play each source and watch its mixer channel move.

**Fix first** — nothing: the validator reports no fault for this rig.

**Legal, deliberate (nothing to do)**

| Finding | Where |
| :--- | :--- |
| Setting undeclared | [SETTING_UNDECLARED] Model:Cycles · out_pol<br>Model:Cycles · fx.in_channel<br>Model:Samples · fx.in_channel<br>ZOOM L6max · ch3.phantom<br>ZOOM L6max · ch4.phantom<br>ZOOM L6max · ch3.pad_minus_20<br>… |
| Balanced into unbalanced | [BALANCE_MISMATCH] Model:Cycles MAIN OUT L → ZOOM L6max INPUT 5L<br>Model:Cycles MAIN OUT R → ZOOM L6max INPUT 5R<br>Model:Samples MAIN OUT L → ZOOM L6max INPUT 7L (MONO)<br>Model:Samples MAIN OUT R → ZOOM L6max INPUT 7R |
| Adapter in use | [ADAPTER_DECLARED] Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN |
| MIDI polarity not promised | [MIDI_POLARITY_AGNOSTIC] Nord Modular (rack) MIDI OUT → Model:Cycles MIDI IN<br>Model:Cycles MIDI OUT / THRU → Model:Samples MIDI IN |
| Cable not in cablebox | [CABLE_NOT_IN_CABLEBOX] Model:Cycles MIDI OUT / THRU → Model:Samples MIDI IN<br>Model:Samples MIDI OUT / THRU → ZOOM L6max MIDI IN |
| Cable shortage | [CABLE_SHORTAGE] whole rig |
| Channel shared | [CHANNEL_SHARED] channel 1<br>channel 2<br>channel 3<br>channel 4 |

## Appendix E — Notes & provenance

- Tempo: 118 BPM

Derived from `setups/example_desk.yaml` plus the device classes, then checked by `validation.py`: 0 errors, 0 warnings, 27 notes.
The cards print the values this rig sets, the switches a documented factory default leaves alone, and the graded settings this rig depends on but does not state. Every option and every undocumented factory value belongs to the class: `python runbook.py --device <device_id>`.
