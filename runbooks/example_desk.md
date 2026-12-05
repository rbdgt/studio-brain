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

**Cautions**

- The instrument cannot patch itself. Patching, module placement and cable drawing exist only in the Nord Modular Editor on a computer - so a dead PC, a missing editor or a broken PC IN/PC OUT link means no patch editing at all, only playing what is already stored.
- PC IN and PC OUT must BOTH be connected. A single cable routed through a merger is the manual's own example of why the Editor and synth stop communicating.
- There is no fixed CC map: any assignable parameter can take a controller in the range 0-120, with up to 119 controllers per patch. No CC number may be assumed for any function on this device.
- Because editing an assigned parameter transmits controller data (from the Editor or the ROTARY DIAL), turning a mapped knob can flood a shared MIDI line - a real hazard when the Modular shares a merge with clock and note data.
- CC 32 is reserved for Bank Change and CC 64 for the Sustain Pedal; neither is selectable in the Editor's controller list. The receive range is 0-121 plus 123, so CC 121 and 123 are recognised but not user-assignable.
- No NRPN parameters exist anywhere in the manual - parameter control is CC only, and SysEx is neither transmitted nor received.
- Programs are 1-99 (PC 0-98) in banks 1-9 (bank change 0-8 via CC 32); the front panel numbers locations 1-99 while MIDI counts from 0, so a patch at location 1 is PC 0.
- Settings made in the Editor's Synth Settings dialog are NOT saved with patch data. They only persist after Save Synth Settings on the synth (the Micro Modular stores them automatically). A reboot silently reverts them otherwise.
- LOCAL off makes the keyboard and pedals transmit only, producing no local sound. Combined with a sequencer that echoes or soft-thrus, LOCAL on doubles every note - the manual warns about exactly this.
- Two slots (or two Modulars) on the same MIDI channel respond to the same notes and the same CCs. That is correct for layering and a fault otherwise - the per-slot channel is the only separation mechanism.
- External MIDI clock keeps running while the master sequencer is stopped, so the MIDI Global Clock output keeps pulsing. Use the Active output (Start/Stop/Continue) when a patch must actually stop.
- Only TWO audio signals may cross from the Poly Voice Area to the Common Voice Area, and only in one direction. A patch that needs more must be restructured, not rewired.
- Module usage limits are hard: Audio In at most twice (once per area), Poly Area In once and only in the Common Voice Area, Keyboard voice / Keyboard Patch / MIDI Global once each.
- The 254-module figure is theoretical - Sound engine Load is what actually runs out, and the toolbar Load figure (Poly Voice Area) is not the one that usually fails first: PVA + CVA ('Sigma Load') is.
- Adding or removing a module briefly mutes the outputs while the patch is recalculated; that is normal behaviour, not a fault.
- Modulation is limited to +/-64 units around a parameter's set value, except filter frequency inputs which accept +/-128. Modulation amounts from several inputs are summed, so two moderate sources can saturate a destination.
- In mono use, connecting only OUT 1 also routes OUT 2 to that jack. Don't 'fix' a missing right channel by adding a cable - the routing is intentional.
- Morph ranges always start at the parameter's current value and stay fixed to it afterwards; there are four morph groups with 25 parameters in total, and morph can be driven by MIDI note values or keyboard velocity - unique to morph assignments.
- Bank uploads write one file per patch plus a .pchList into a folder. Several bank files in the SAME folder cause duplicate patch names to be renamed and later downloads to misbehave; folders with more than 99 patches have the overflow silently ignored.
- Portamento with a Time value is only available for 1-voice (monophonic) patches; polyphonic portamento needs the dedicated Portamento modules. Bend range is 0-24 semitones and is added to the Keyboard modules' Note outputs and to KBT.
- MEMORY PROTECT blocks all stores to internal memory, and STORE writes into the currently selected bank/location - overwriting a patch is a two-button action with no undo.
- The manual documents only 'jack' for the audio and pedal connectors and gives no dBu/dBV figure for OUT 1-4, INPUT L/R or HEADPHONES. The 1/4" TS (and stereo headphone) types recorded here come from the owner inspecting the unit, not from the manual.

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

**Cautions**

- OUT/THRU is a menu setting, not a passive hardware thru. Switching it to OUT while the unit sits in a MIDI chain silently turns a thru path into a second transmitter - the classic hidden feedback loop.
- OUT POL must match the TRS-to-DIN cable in use (STD = Type A, INV = Type B); MIDI IN accepts either polarity, so a cable mismatch can look like a working one-way link while the return path fails.
- INP FROM and OUT TO both offer M+U (DIN + USB). With USB and DIN landing on the same host/interface every message arrives twice (double notes, doubled CC ramps, doubled clock). OUT TO = M+U also slows USB transfer down to maximum MIDI DIN speed.
- CLK IN and CLK OUT are independent. Enabling both directions with another device creates a two-master clock situation; only one side should transmit clock.
- PCH IN and PCH OUT both enabled between two Elektron units produces a program-change ping-pong on every pattern change.
- The FILTER menu gates everything: RCV NOTE enables external playing, RCV CC enables CC/NRPN control, and ENCS selects INT (knobs act locally and send nothing) or I+E (knobs also transmit). With ENCS = INT no knob data leaves the unit at all, so remote control of parameters requires I+E explicitly.
- No NRPN parameter table is published anywhere in the manual. NRPN appears only in the RCV CC description ("CC/NRPN data"); no NRPN numbers may be assumed.
- Note maps are not chromatic across the board: notes 0-5 (C0-F0) trigger the presets of tracks 1-6 regardless of the active track, while notes 12-60 (C1-C5) play the active track's preset chromatically. The AUTO channel always addresses the currently active track.
- Program change 0-95 selects patterns 1-96 (A01-F16); the receive channel is the PCH IN setting, which must also be enabled in the SYNC menu.
- LFO Depth is the only parameter with a published LSB: CC 109 is the MSB and CC 110 the LSB. Every other row is MSB only and the manual overrides no value ranges, so 0-127 applies.
- OS upgrade from the STARTUP menu (hold FUNC at power-on, TRIG 4) cannot use USB MIDI transfer - the MIDI IN DIN/TRS port must be used. USB MIDI file transfer works only via the normal UPGRADE menu.
- There is no power switch: press-and-hold MAIN VOLUME powers the unit on, and press-and-hold until the countdown finishes powers it off. Releasing mid-countdown aborts the power-off.
- The 3.5 x 1.35 mm centre-positive 5 V barrel is specific to the Model series and is not interchangeable with Elektron's 12 V PSU-3c (Octatrack / Analog series). Manual spec is 1 A; the recommended PSU-4/b is 1.2 A.
- FACTORY RESET in the STARTUP menu overwrites and re-initialises the active RAM project AND +Drive project slot 1. Save the working project to a slot higher than 1 before using it; PATTERN + TRACK + TRIG 3 reformats the entire +Drive.
- USB MODE = MID disables the audio interface. With USB MODE = A+M and INT OUT = AUT, internal audio is muted on MAIN OUT/HEADPHONES whenever audio is streaming over USB, so a USB-connected unit can appear silent on its analog outputs unless INT OUT is set to ON.
- A mono TS plug in MAIN OUT turns the impedance-balanced output into an unbalanced one (33 ohm output impedance). The jacks are not transformer balanced.
- LFO SETUP parameters (RST, FDE, SPH) cannot be parameter locked, and the ENV LFO waveform is one-shot per trig and ignores the RST setting.
- Per-machine COLOR/SHAPE/SWEEP/CONTOUR behaviour for Kick, Snare, Metal, Perc and Tone is printed only as graphics in the manual. Only the Chord machine's macro mapping survives as text, so the other machines' macro targets are not recorded here.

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

**Cautions**

- OUT/THRU is a saved menu state, not a passive hardware thru. After a session where the jack served as a thru, leaving it in OUT while still wired into a chain creates a second transmitter - the silent feedback source.
- OUT POL must match the TRS-to-DIN cable in use (STD = Type A, INV = Type B). MIDI IN accepts either polarity, so a cable mismatch can look like a working one-way link while the return path fails.
- INP FROM and OUT TO both offer M+U (DIN + USB). With USB and DIN landing on the same host every message arrives twice (double notes, doubled CC ramps, doubled clock), and M+U forces USB down to DIN speed, which makes large SDS/SysEx transfers crawl.
- CLK IN and CLK OUT are independent. Enabling both directions with another device creates a two-master clock situation; only one side should transmit clock.
- PCH IN and PCH OUT both enabled between two units ping-pongs program changes on every pattern change.
- The FILTER menu gates everything: RCV NOTE ON enables external playing, RCV CC ON enables CC/NRPN control, and ENCS selects INT (knobs affect only the unit and send nothing) or I+E (knobs also transmit). With ENCS = INT no knob data leaves the unit at all, so remote control of parameters requires I+E explicitly.
- No NRPN parameter table is published anywhere in the manual. NRPN appears only in the RCV CC ON description ("CC/NRPN data"); no NRPN numbers may be assumed.
- Note maps are not chromatic across the board: notes 0-5 (C0-F0) trigger tracks 1-6 regardless of the active track, while notes 12-60 (C1-C5) play the active track's sample chromatically. The AUTO channel always addresses the currently active track.
- Program change 0-95 selects patterns 1-96 (A01-F16); the receive channel is the PCH IN setting, which must also be enabled in the SYNC menu.
- Any MIDI channel can be assigned to a track and several tracks may share one - on parameter conflicts the LOWEST-numbered track has priority. Sharing channels is therefore legal but makes which track responds order-dependent.
- LFO Depth is the only parameter with a published LSB: CC 109 is the MSB and CC 110 the LSB. Every other row is MSB only and the manual overrides no value ranges, so 0-127 applies.
- Always power off with MAIN VOLUME held through the countdown. Removing power at the mains strip reverts the unit to its last saved state and silently discards unsaved edits.
- The 3.5 x 1.35 mm centre-positive 5 V barrel is specific to the Model series and is not interchangeable with Elektron's 12 V PSU-3c (Octatrack / Analog series). Manual spec is 5 V DC @ 1 A with a PSU-4 adapter.
- FACTORY RESET in the STARTUP menu re-initialises the active RAM project AND +Drive project slot 1 - save the project to a slot above 1 first. PATTERN + TRACK + TRIG 3 reformats the +Drive and destroys ALL samples, presets and patterns.
- Sample identity is a content hash, so renaming or moving a file is harmless - but DELETING a sample removes it from every project and pattern that used it. There is no per-project reference count to warn you.
- RAM limits are hard: a project can hold 64 MB (~11 minutes) across at most 576 sample slots (6 banks x 16 patterns x 6 tracks). A sample shared by several tracks does not consume extra RAM.
- Sequencer playback stops while files are transferred to the unit. Set INP FROM and OUT TO to USB for maximum transfer speed; MIDI SDS / Extended SDS transfers need the SDS handshake enabled on fast (USB MIDI) interfaces, the Extended SDS header enabled to carry the sample name, and should not run while clock is streaming - a sample dump shares the MIDI stream with clock and CC.
- USB MODE = MID disables the audio interface. With USB MODE = A+M and INT OUT = AUT, internal audio is muted on MAIN OUT/HEADPHONES whenever audio is streaming over USB, so a USB-connected unit can appear silent on its analog outputs unless INT OUT is set to ON.
- The WAVE (sample assign) parameter cannot be parameter locked, so a sample substitution cannot be plocked per step the way machine selection can on Model:Cycles.
- OS upgrade from the STARTUP menu (hold FUNC at power-on, TRIG 4) cannot use USB MIDI transfer - the MIDI IN DIN/TRS port must be used.
- A mono TS plug in MAIN OUT turns the impedance-balanced output into an unbalanced one (33 ohm output impedance). The jacks are not transformer balanced.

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

**Cautions**

- There is NO factory CC map. Every control number is assigned per parameter in MIDI CC# Mapping (editor only), so no CC number may be assumed for any L6max function. A CC number found in another studio's notes is meaningless here.
- Only the accepted CC ranges are fixed: CC 1-31, 33-95 and 102-119 are transmitted and received; CC 0, 32, 96-101 and 120-127 are ignored entirely. A mapped parameter assigned to an out-of-range number simply never responds.
- The implementation chart lists program change 0-2 for SCENE A-D, but four scenes exist and the manual calls PC a way to recall scenes. The fourth scene's PC number is unverified - do not guess it. Flagged as an open question in PROJECT_STATE.
- The L6max NEVER transmits MIDI clock or transport (chart: Clock and Command are transmit-x, receive-o). It is a clock follower for sound pads only, so it cannot serve as a rig's clock master.
- MIDI Clock Source = Auto gives the DIN MIDI IN priority over USB MIDI. With both cables connected, a USB host and a DIN master can hold different tempos while CC traffic still arrives on both paths.
- MIDI Out Mode = Thru turns the mixer into a pass-through node in a chain - if anything downstream feeds back, Thru closes the loop. Note that Out also transmits MIDI generated by a connected computer, not only L6max-generated data.
- Mixer Control via MIDI gates the DIN jacks ONLY. With it Off, devices on MIDI IN cannot change mixer parameters, but mixer control over USB (MIDIIN2/MIDIOUT2) still works because the manual limits that setting to the MIDI IN/OUT jacks.
- The unit exposes three USB MIDI ports and MIDIIN3/MIDIOUT3 exist solely for ZOOM L6 Editor. A DAW launched first can grab them and block the editor - launch the editor first or exclude those ports in the DAW.
- Changing MIDI Clock Sync (or the clock source) while sound pads are playing can break pad sync. Stop pad playback before changing sync settings.
- There are no NRPN parameters anywhere in the manual, and no SysEx implementation (SysEx is x/x in the chart). Patch changes must go through program change or CC.
- +48 V phantom is available on INPUT 1-4 only, with a channel total of 20 mA. Enabling it into a ribbon mic, an unbalanced TS source or a dynamic mic wired oddly is the classic way to damage gear.
- The PAD -20 dB switch is what makes the line inputs usable: max input is +4 dBu at PAD 0 dB and +24 dBu at PAD -20 dB. Hi-Z raises the TRS impedance from >= 18 kOhm to >= 1 MOhm for instruments.
- Input gain is not adjustable on this unit by design - the dual A/D circuit switches converters instead. Looking for a gain knob wastes time; use PAD, Hi-Z and the channel level.
- Channels 7/8 can source USB 1/2 or USB 3/4 from a host, and selecting USB 3/4 DISABLES the INPUT 8 jacks. A silent channel 8 usually means a USB source is still lit.
- Channels 5 and 6 each have a MONO button; channels 7 and 8 have none - with only the L jack patched they become mono automatically, with both jacks they are stereo, and with only R patched they carry the right side only. Mono sources for 7/8 go into the L (MONO) jack. All eight line jacks are TS, not balanced TRS.
- Every path runs at 48 kHz - there is no 44.1 kHz mode anywhere (recorder, interface or internal processing). A 44.1 kHz project must be sample-rate converted, and mismatched rates in the same aggregate setup are a real fault source.
- Recording media is microSD/microSDHC/microSDXC, Class 10 or faster, formatted IN the L6max and checked with the built-in card test before a session. The card is not a port in this schema (no connector enum), so it is recorded here.
- Battery runtime depends on the battery-type setting matching the installed cells; if it is wrong the runtime meter lies. Alkaline ~1.5 h, NiMH 1900 mAh ~2.5 h, lithium ~5 h for 14-track recording with phantom off.
- With AI Noise Reduction selected, EFX RTN is not adjustable and TAP starts the environmental-noise analysis instead of setting delay tempo.
- BOUNCE combines 8 recorded tracks into a bounce track and EMPTIES tracks 1-8; the pre-bounce state can be restored from the Confirm/UNDO screen, but only until the next destructive operation.
- The per-channel switches (phantom, PAD -20 dB, Hi-Z, MONO, USB input source) live in part_settings on the mixer-channel lanes ch1-ch8, because they differ per channel and cannot be expressed as device-wide options. The mixer has one global MIDI Channel and no per-channel MIDI address, so channel_model stays unset.

**Not claimed**

- The mixer's channels are audio lanes, not MIDI parts: they carry no MIDI channel of their own (one global MIDI Channel addresses the whole unit), so `channel_model` is deliberately left unset while these lanes carry the per-channel switches.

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
