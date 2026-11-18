# Build sheet - Sample desk

`example_desk` | mode: hybrid | clock master: nord_modular_rack_1 | 118 BPM

**Status:** 0 errors | 0 warnings | 11 notes

## Before you touch a cable

- [ ] Power everything off, monitors down.
- [ ] Phantom off on every input you will patch (unless a mic needs it).
- [ ] Build the clock chain master-first; audio order is free.
- [ ] Label both ends of every cable.

## What you need

| Qty | Cable |
| ---: | :--- |
| 4 | TRS 1/4 (balanced) 3 m |
| 2 | TS 1/4 5 m |
| 1 | 3.5 mm TRS stereo 1 m |
| 1 | 3.5 mm TRS stereo 2 m |
| 1 | DIN-5 to 3.5 mm TRS Type A adapter |

| Signal | Route | Notes |
| :--- | :--- | :--- |
| midi | `cycles_1.midi_out_thru -> samples_1.midi_in` | info: at least one end is polarity-agnostic or unset - no polarity requirement enforced |
| midi | `nord_modular_rack_1.midi_out -> cycles_1.midi_in` | info: TRS-to-DIN adapter declared on the connection; info: at least one end is polarity-agnostic or unset - no polarity requirement enforced |
| midi | `samples_1.midi_out_thru -> l6max_1.midi_in` |  |
| audio | `cycles_1.main_out_l -> l6max_1.input_5_l` | info: balanced/unbalanced 1/4" pair - correct cabling, level may differ |
| audio | `cycles_1.main_out_r -> l6max_1.input_5_r` | info: balanced/unbalanced 1/4" pair - correct cabling, level may differ |
| audio | `nord_modular_rack_1.out_1 -> l6max_1.input_1` |  |
| audio | `nord_modular_rack_1.out_2 -> l6max_1.input_2` |  |
| audio | `samples_1.main_out_l -> l6max_1.input_7_l` | info: balanced/unbalanced 1/4" pair - correct cabling, level may differ |
| audio | `samples_1.main_out_r -> l6max_1.input_7_r` | info: balanced/unbalanced 1/4" pair - correct cabling, level may differ |

## Build order

### Place and power

1. [ ] Place Nord Modular (rack) - Clavia DMI Nord Modular (rack version)
   - look for: mains lead (230 V AC)
2. [ ] Place Model:Cycles - Elektron Music Machines MAV AB Model:Cycles
   - look for: PSU: Elektron PSU-4/b (5 V DC, 1.2 A), center positive
3. [ ] Place Model:Samples - Elektron Music Machines MAV AB Model:Samples
   - look for: PSU: Elektron PSU-4 (5 V DC), center positive
4. [ ] Place ZOOM L6max - ZOOM CORPORATION L6max
   - look for: any of: 5 V DC, batteries (4 x AA (alkaline / lithium / NiMH)), USB bus power

### Clock and MIDI (master first)

5. [ ] Connect nord_modular_rack_1.midi_out -> cycles_1.midi_in with DIN-5 to 3.5 mm TRS Type A adapter
   - look for: TRS-to-DIN adapter declared on the connection; at least one end is polarity-agnostic or unset - no polarity requirement enforced
6. [ ] Connect cycles_1.midi_out_thru -> samples_1.midi_in with 3.5 mm TRS stereo 1 m
   - look for: at least one end is polarity-agnostic or unset - no polarity requirement enforced
7. [ ] Connect samples_1.midi_out_thru -> l6max_1.midi_in with 3.5 mm TRS stereo 2 m

### Audio

8. [ ] Connect nord_modular_rack_1.out_1 -> l6max_1.input_1 with TS 1/4 5 m
9. [ ] Connect nord_modular_rack_1.out_2 -> l6max_1.input_2 with TS 1/4 5 m
10. [ ] Connect cycles_1.main_out_l -> l6max_1.input_5_l with TRS 1/4 (balanced) 3 m
   - look for: balanced/unbalanced 1/4" pair - correct cabling, level may differ
11. [ ] Connect cycles_1.main_out_r -> l6max_1.input_5_r with TRS 1/4 (balanced) 3 m
   - look for: balanced/unbalanced 1/4" pair - correct cabling, level may differ
12. [ ] Connect samples_1.main_out_l -> l6max_1.input_7_l with TRS 1/4 (balanced) 3 m
   - look for: balanced/unbalanced 1/4" pair - correct cabling, level may differ
13. [ ] Connect samples_1.main_out_r -> l6max_1.input_7_r with TRS 1/4 (balanced) 3 m
   - look for: balanced/unbalanced 1/4" pair - correct cabling, level may differ

### Menus

14. [ ] Work through the 4 setting cards
   - look for: tick every row, including the ones you leave alone

### Verify

15. [ ] Change the tempo on nord_modular_rack_1 and confirm the slaves follow
   - look for: no follow: check OUT/THRU = THRU along the chain
16. [ ] Play nord_modular_rack_1.out_1 and expect l6max_1.input_1
   - look for: meter moves, nothing else does
17. [ ] Play nord_modular_rack_1.out_2 and expect l6max_1.input_2
   - look for: meter moves, nothing else does
18. [ ] Play cycles_1.main_out_l and expect l6max_1.input_5_l
   - look for: meter moves, nothing else does
19. [ ] Play cycles_1.main_out_r and expect l6max_1.input_5_r
   - look for: meter moves, nothing else does
20. [ ] Play samples_1.main_out_l and expect l6max_1.input_7_l
   - look for: meter moves, nothing else does
21. [ ] Play samples_1.main_out_r and expect l6max_1.input_7_r
   - look for: meter moves, nothing else does
22. [ ] Channels 1, 2, 3, 4 answer two units
   - look for: layering on purpose - not a mistake

## Setting cards

### nord_modular_rack_1 - Clavia DMI Nord Modular (rack version)

| Menu / lane | Value | Source |
| :--- | :--- | :--- |
| SYSTEM > SYNTH > MIDI CLOCK | `INT` | rig |
| SYSTEM > SYNTH > GLOBAL SYNC | `4` | rig |
| SYSTEM > SYNTH > MIDI VEL SCALE (vel_scale_min) | `1` | rig |
| SYSTEM > SYNTH > MIDI VEL SCALE (vel_scale_max) | `112` | rig |
| Slot A - channel | `1` | rig |
| Slot B - channel | `2` | rig |
| Slot C - channel | `3` | rig |
| Slot D - channel | `4` | rig |

No documented default (set by ear): SYSTEM > SYNTH > LOCAL, SYSTEM > SYNTH > PROGRAM CHANGE, SYSTEM > SYNTH > KEYBOARD MODE, SYSTEM > SYNTH > PEDAL POLARITY, PATCH/LOAD > PATCH SETTINGS > PEDAL MODE, SYSTEM > SYNTH > MASTER TUNE, SYSTEM > SYNTH > MEMORY PROTECT, SYSTEM > SYNTH > KNOB MODE

### cycles_1 - Elektron Music Machines MAV AB Model:Cycles

| Menu / lane | Value | Source |
| :--- | :--- | :--- |
| SETTINGS > MIDI > SYNC > CLK IN | `on` | rig |
| SETTINGS > MIDI > SYNC > CLK OUT | `off` | rig |
| SETTINGS > MIDI > PORTS > INP FROM | `MID` | rig |
| SETTINGS > MIDI > PORTS > OUT TO | `MID` | rig |
| SETTINGS > MIDI > PORTS > OUT/THRU | `THRU` | rig |
| Track 1 - in_channel | `1` | factory |
| Track 2 - in_channel | `2` | factory |
| Track 3 - in_channel | `3` | factory |
| Track 4 - in_channel | `4` | factory |
| Track 5 - in_channel | `5` | factory |
| Track 6 - in_channel | `6` | factory |

No documented default (set by ear): SETTINGS > MIDI > SYNC > PCH IN, SETTINGS > MIDI > SYNC > PCH OUT, SETTINGS > MIDI > PORTS > OUT POL, SETTINGS > MIDI > FILTER > RCV NOTE, SETTINGS > MIDI > FILTER > RCV CC, SETTINGS > MIDI > FILTER > ENCS, SETTINGS > MIDI > IN CHAN > AUTO IN, SETTINGS > MIDI > IN CHAN > PCH IN, SETTINGS > MIDI > OUT CHAN > PCH OUT

### samples_1 - Elektron Music Machines MAV AB Model:Samples

| Menu / lane | Value | Source |
| :--- | :--- | :--- |
| SETTINGS > MIDI > SYNC > CLK IN | `on` | rig |
| SETTINGS > MIDI > SYNC > CLK OUT | `off` | rig |
| SETTINGS > MIDI > PORTS > INP FROM | `MID` | rig |
| SETTINGS > MIDI > PORTS > OUT TO | `MID` | rig |
| SETTINGS > MIDI > PORTS > OUT POL | `STD` | rig |
| SETTINGS > MIDI > PORTS > OUT/THRU | `THRU` | rig |
| Track 1 - in_channel | `7` | rig |
| Track 2 - in_channel | `8` | rig |
| Track 3 - in_channel | `9` | rig |
| Track 4 - in_channel | `10` | rig |
| Track 5 - in_channel | `11` | rig |
| Track 6 - in_channel | `12` | rig |

No documented default (set by ear): SETTINGS > MIDI > SYNC > PCH IN, SETTINGS > MIDI > SYNC > PCH OUT, SETTINGS > MIDI > FILTER > RCV NOTE ON, SETTINGS > MIDI > FILTER > RCV CC ON, SETTINGS > MIDI > FILTER > ENCS, SETTINGS > MIDI > IN CHAN > AUTO IN, SETTINGS > MIDI > IN CHAN > PCH IN, SETTINGS > MIDI > OUT CHAN > PCH OUT

### l6max_1 - ZOOM CORPORATION L6max

| Menu / lane | Value | Source |
| :--- | :--- | :--- |
| MENU > MIXER > Mixer Control via MIDI | `off` | rig |
| MENU > MIDI > MIDI Out Mode | `Out` | rig |
| MENU > MIDI > MIDI Channel | `16` | rig |
| MENU > MIDI > MIDI Clock Source | `MIDI IN` | rig |
| Channel 1 (mono) - phantom | `off` | rig |
| Channel 2 (mono) - phantom | `off` | rig |
| Channel 1 (mono) - pad_minus_20 | `on` | rig |
| Channel 2 (mono) - pad_minus_20 | `on` | rig |
| Channel 5 (stereo, 5L/5R) - pad_minus_20 | `on` | rig |
| Channel 6 (stereo, 6L/6R) - pad_minus_20 | `on` | rig |
| Channel 7 (stereo, 7L=MONO) - pad_minus_20 | `on` | rig |
| Channel 8 (stereo, 8L=MONO) - pad_minus_20 | `on` | rig |
| Channel 5 (stereo, 5L/5R) - mono | `off` | rig |
| Channel 6 (stereo, 6L/6R) - mono | `off` | rig |
| Channel 7 (stereo, 7L=MONO) - usb_1_2_source | `off` | rig |
| Channel 8 (stereo, 8L=MONO) - usb_3_4_source | `off` | rig |

No documented default (set by ear): MENU > MIDI > MIDI Clock Sync

## Channel plan

| Ch | Who | Note |
| :--- | :--- | :--- |
| 1 | nord_modular_rack_1.slot_a, cycles_1.t1 | layering |
| 2 | nord_modular_rack_1.slot_b, cycles_1.t2 | layering |
| 3 | nord_modular_rack_1.slot_c, cycles_1.t3 | layering |
| 4 | nord_modular_rack_1.slot_d, cycles_1.t4 | layering |
| 5 | cycles_1.t5 |  |
| 6 | cycles_1.t6 |  |
| 7 | samples_1.t1 |  |
| 8 | samples_1.t2 |  |
| 9 | samples_1.t3 |  |
| 10 | samples_1.t4 |  |
| 11 | samples_1.t5 |  |
| 12 | samples_1.t6 |  |
| 16 | l6max_1 (midi_channel) |  |

## If something is wrong

| Symptom | Check |
| :--- | :--- |
| Level may differ | [BALANCE_MISMATCH] balanced into unbalanced - correct cabling, level may differ (audio_1, audio_2, audio_3, audio_4) |
| Adapter in use | [ADAPTER_DECLARED] keep the declared adapter on this link (midi_1) |
| A MIDI link is silent | [MIDI_POLARITY_AGNOSTIC] the model cannot promise this polarity - try INV on the transmitter (midi_1, midi_2) |
| Two units answer the same channel | [CHANNEL_SHARED] layering by design - disable one to separate them (channel 1, channel 2, channel 3, channel 4) |

## Where this sheet comes from

Derived from `setups/example_desk.yaml` plus the device classes, then checked by `validation.py`: 0 errors, 0 warnings, 11 notes.
`rig` = set by this setup, `factory` = documented class default, items under no documented default are floating and must be set by ear.
