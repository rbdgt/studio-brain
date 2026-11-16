---
device_id: "elektron_octatrack_mk2"
manufacturer: "Elektron Music Machines MAV AB"
model: "Octatrack MKII"
manual_version: "OS 1.40A (2021-04-14)"
---

## 1. Architecture & Signal Flow

The Octatrack MKII is an **eight-track performance sampler / sequencer** with eight additional MIDI tracks, a crossfader-driven scene system and a full arrangement engine.

```
4 analog inputs (A/B, C/D)  ----+
Compact Flash card -------> FLEX / STATIC machines (sample playback & slicing)
                                THRU machines (live input passthrough)
                                NEIGHBOR machines (chain track FX)
                                PICKUP machines (live looping)
                                MASTER machine (track 8: master FX)
                                        |
                     per-track: 2 FX blocks (FX1 / FX2) -> amp -> level/pan -> cue or main
                                        |
                     scenes A/B + CROSSFADER (interpolates whole parameter sets)
                                        |
                                        v
                             MAIN OUT L/R  ·  CUE OUT L/R  ·  HEADPHONES
```

Structural hierarchy (chapter 4):

| Level | Contents |
| :--- | :--- |
| **Set** | Top level on the CF card; holds projects and the audio pool. One set is mounted at a time. |
| **Audio Pool** | Set-wide collection of audio files available to all projects. |
| **Project** | Working state: 8 banks, sample slot lists, MIDI settings, arrangements. |
| **Flex / Static slot lists** | Two independent sample slot lists; Flex streams from RAM, Static streams from CF. |
| **Banks** | 8 banks (A–H) of 16 patterns each = **128 patterns per project**. |
| **Patterns** | Sequencer data for the 8 audio + 8 MIDI tracks, with 4 parts and per-pattern settings. |
| **Parts** | **4 parts per bank** — complete machine/FX/parameter setups; a pattern references one part. |
| **Scenes** | **16 scenes per part**, assigned to the A and B slots and interpolated by the crossfader. |
| **Arrangements** | Song-level chains of patterns with repeats, tempo, mutes and transpose. |
| **Tracks** | 8 audio tracks + 8 MIDI tracks; audio tracks each host one **machine**. |

- **Machines** (chapter 11): Flex, Static, Thru, Neighbor, Pickup and Master — assigned per audio track. Track 8 can be a Master track.
- Every audio track has **two effect slots (FX1, FX2)**, an amp page, LFO pages and a track recorder.
- **Track recorders** (chapter 9) capture the external inputs ([REC1]/[REC2]), internal sources ([REC3]) or resample; **Pickup machines** provide live looping with master/slave behaviour.
- **MIDI tracks** (chapter 15) hold note, arpeggiator, MIDI LFO and two CC control pages, and drive external gear over the MIDI OUT.
- Audio path per track: machine → FX1 → FX2 → amp envelope/volume → pan/level → cue or main bus. The crossfader interpolates between Scene A and Scene B parameter values.

## 2. Physical I/O & Electrical Specs

### Rear connectors

| Port | Direction | Signal | Connector | Level / Notes |
| :--- | :--- | :--- | :--- | :--- |
| POWER | – | power | switch | Mains switch. |
| DC In | in | power | barrel, **center positive 5.5 × 2.5 mm** | **12 V DC, 2 A**; included **PSU-3c**. Power consumption 7 W typical. |
| USB | bidir | usb_data | usb_b (Hi-speed USB 2.0) | USB disk mode (CF card as mass storage) and OS upgrade. |
| Compact Flash card reader | bidir | usb_data (card) | CF slot | Set/project/sample storage; `<CARD STATUS>` LED shows activity. |
| MIDI THRU | out | midi | din_5 | Forwards data from MIDI IN. |
| MIDI OUT | out | midi | din_5 | MIDI data output. |
| MIDI IN | in | midi | din_5 | MIDI data input. |
| INPUT A/B, INPUT C/D | in | audio | trs_1_4 (4 × 1/4", balanced/unbalanced) | Input level **+17 dBu peak**, input impedance **21 kΩ**, digital S/N **106 dB** (20–20,000 Hz). |
| CUE OUT L/R | out | audio | trs_1_4 (2 × 1/4", impedance balanced) | Impedance-balanced outputs. |
| MAIN OUT L/R | out | audio | trs_1_4 (2 × 1/4", impedance balanced) | Main output level **+17 dBu peak**, output impedance **440 Ω** unbalanced, digital S/N **104 dB** (20–20,000 Hz). |
| HEADPHONES | out | audio | trs_1_4 (1/4" stereo) | Headphones out level **+17 dBu peak**, output impedance **55 Ω**, own HEADPHONES VOL control. |

### Front panel

`[REC1]`/`[REC2]` (external-input sampling, `<REC>` LEDs show input strength and recorder-trig source selection) · `[REC3]` (internal-source sampling) · `[TRACK]` keys (select/mute/cue; `[TRACK]`+`[REC1/2/3]` records to that track's recorder) · OLED screen 128 × 64 · `<CARD STATUS>` LED · LEVEL (`[FUNC]`+LEVEL = main output volume) · DATA ENTRY knobs (press while turning for larger increments) · `[TEMPO]` (flashes at the current tempo; `[FUNC]`+tap = tap tempo; `[TRACK]`+`[TEMPO]` syncs the sequencer to a Pickup loop) · `[SCENE A]`/`[SCENE B]` · `[PAGE]` + four `<PAGE>` LEDs · crossfader · `[STOP]` / `[PLAY]` / `[RECORD]` · `[TRACK PARAMETER]` keys · `[ARROW]` keys (`[LEFT]`/`[RIGHT]` nudge BPM when no menu is open) · `[NO]` / `[YES]` · `[BANK]` · `[CUE]` (`[FUNC]`+`[CUE]` reloads the part) · `[TRIG 1-16]` · `[PTN]` · `[FUNC]` · `[PROJ]` · `[PART]` · `[AED]` · `[MIX]` · `[ARR]` · `[MIDI]` (`[FUNC]`+`[MIDI]` = MIDI SYNC settings) · HEADPHONES VOL.

### Physical / media

| Parameter | Value |
| :--- | :--- |
| Converters | **44.1 kHz, 24-bit** D/A and A/D |
| Dimensions | W 340 × D 184 × H 63 mm (incl. knobs, jacks, rubber feet) |
| Weight | ≈ 2.3 kg (5 lbs); sturdy steel casing |
| Max ambient temperature | +40 °C (+104 °F) |
| Storage | Compact Flash card (see `3.4.1` for the documented card specifications) |

## 3. Sync, Clock & MIDI Routing Rules

### CONTROL (`PROJECT > MIDI > CONTROL`)

| Setting | Values | Behaviour |
| :--- | :--- | :--- |
| **AUDIO CC IN** | enable/disable | Whether the **audio tracks react to incoming MIDI CCs**. Disabled = no CC affects the audio tracks. |
| **AUDIO CC OUT** | `INT` / `EXT` / `INT+EXT` | How audio-track knobs transmit: `INT` = internal parameters only, no CC sent; `EXT` = knobs send CC but do **not** affect internal parameters (a local-off mode); `INT+EXT` = both. |
| **AUDIO NOTE IN** | `OFF` / `STANDARD` / `FOLLOW TM` / `MAP/TRACK` | How incoming notes affect audio tracks: `OFF` = notes cannot trig tracks/machines; `STANDARD` = the C.1 standard note map (default); `FOLLOW TM` = the note mapping of the chosen TRIG mode; `MAP/TRACK` = each audio track uses its own NOTE MAPPING mode. |
| **AUDIO NOTE OUT** | `INT` / `EXT` / `INT+EXT` | What `[TRIG]` keys transmit: internal only, MIDI notes only (local-off behaviour), or both. |

### SYNC (`PROJECT > MIDI > SYNC`)

| Setting | Behaviour |
| :--- | :--- |
| **TRANSPORT SEND** | Sends system realtime messages: play, stop, continue and **song position pointer**. |
| **TRANSPORT RECEIVE** | Responds to those system realtime messages. |
| **CLOCK SEND** | Transmits MIDI clock. |
| **CLOCK RECEIVE** | Receives MIDI clock from external devices. |
| **PROG CH SEND** | Sends program change when the active pattern changes; channel controlled by the setting below. |
| **CHANNEL** | Channel used for outgoing program change. |

**Documented sync caveat:** with **both CLOCK RECEIVE and TRANSPORT RECEIVE enabled**, the unit waits for MIDI clock for **16 seconds** after receiving start/continue before declaring external sync lost — which allows preroll from sequencers that do not start clock immediately. With **only TRANSPORT RECEIVE**, playback starts as soon as start/continue arrives.

### CHANNELS (`PROJECT > MIDI > CHANNELS`)

| Setting | Behaviour |
| :--- | :--- |
| **AUTO CHANNEL** | Channel giving access to the **currently active track**. CCs sent here can be recorded to the active track in LIVE RECORDING. With `CC DIRECT CONNECT` enabled in MIDI mode, CCs on the auto channel go **straight to the MIDI output port**; with it disabled, MIDI tracks react according to the C.8 table. |
| **TRIG CHANNEL** (per audio track) | Channels the audio tracks respond to and send on. `OFF` = the track neither responds to nor sends MIDI. |

Pitch can be recorded chromatically by sending notes to the auto channel (see the note mappings, §4).

**MIDI routing rule (15.2):** if an audio track and a MIDI track share a MIDI channel, **the MIDI track blocks the audio track from sending data, and the audio track blocks the MIDI track from receiving data**. To avoid conflicts, audio-track channels should differ from MIDI-track channels. In MIDI mode, notes received on the auto channel or the active track's channel are **mixed with the data the track sends** and are also arpeggiated according to the MIDI track's arpeggiator settings.

**`CC DIRECT CONNECT` (`PROJECT > CONTROL > MIDI SEQUENCER`):**
- **On** — CCs sent to the auto channel / active MIDI track's channel are forwarded straight to the MIDI output port, and CCs specified in the CTRL 1/CTRL 2 SETUP pages can be recorded by the sequencer in LIVE RECORDING.
- **Off** — MIDI tracks listen according to the **C.8 MIDI MODE CTRL CHANGE MAPPINGS**; CCs **36–45** sent on the auto channel are **remapped** to the CC numbers set in the CTRL 1/CTRL 2 SETUP pages. Exception: CCs sent directly to the active track's MIDI channel behave as if CC DIRECT CONNECT were on.

### TURBO STATUS

Turbo protocol negotiation with other Elektron gear (Machinedrum, Monomachine…) raises MIDI bandwidth **up to 10×**, improving clock accuracy and CC timing. MIDI IN/OUT must be cross-connected to the other device's OUT/IN for negotiation to work. `CURRENT SPEED` shows the multiplier (×1.0 when no Turbo device is present); `NEGOTIATE` selects the multiplier and `[YES]` starts negotiation.

### Loop & double-clock hazards

- **`CLOCK SEND` + `CLOCK RECEIVE` both on between two units** creates two masters; the 16-second sync-lost window masks the symptom (playback lags instead of erroring).
- **`TRANSPORT SEND` and `TRANSPORT RECEIVE` both on** creates start/stop ping-pong across a two-unit chain.
- **`PROG CH SEND` feeding a device whose program changes are echoed back** re-triggers pattern changes one pattern behind, a classic silent loop.
- **Auto channel + a MIDI track on the same channel** means the MIDI track blocks the audio track's outgoing data (15.2) — this looks like "dead" CC output, not a fault.
- **`CC DIRECT CONNECT` On with a controller echoing its own output** produces runaway CC ramps; the auto channel is the usual culprit.
- **Turbo mode at ×10 on one side only** falls back to ×1.0, but mixed Turbo/non-Turbo chains can show timing jitter until negotiation completes.

## 4. MIDI CC & NRPN Reference Table

Appendix C prints **hex and decimal CC numbers plus TRN/REC columns** — the only CC table in the whole document set that is fully specified. TRN = transmitted, REC = received; `X` means supported, a blank cell means not supported. **No NRPN parameters exist anywhere in the manual** (the MIDI-mode tables are plain CC only).

### C.7 CTRL CHANGE MAPPINGS (audio tracks, 64 rows — complete)

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 07 ($07) | - | Track level | REC only | C.7 |
| 08 ($08) | - | Track balance | REC only | C.7 |
| 16 ($10) | - | Playback param #1 | TRN + REC | C.7 |
| 17 ($11) | - | Playback param #2 | TRN + REC | C.7 |
| 18 ($12) | - | Playback param #3 | TRN + REC | C.7 |
| 19 ($13) | - | Playback param #4 | TRN + REC | C.7 |
| 20 ($14) | - | Playback param #5 | TRN + REC | C.7 |
| 21 ($15) | - | Playback param #6 | TRN + REC | C.7 |
| 22 ($16) | - | Amp param #1 (Attack) | TRN + REC | C.7 |
| 23 ($17) | - | Amp param #2 (Hold) | TRN + REC | C.7 |
| 24 ($18) | - | Amp param #3 (Release) | TRN + REC | C.7 |
| 25 ($19) | - | Amp param #4 (Volume) | TRN + REC | C.7 |
| 26 ($1A) | - | Amp param #5 (Balance) | TRN + REC | C.7 |
| 27 ($1B) | - | Amp param #6 (N/A) | TRN + REC | C.7 |
| 28 ($1C) | - | LFO param #1 (Speed 1) | TRN + REC | C.7 |
| 29 ($1D) | - | LFO param #2 (Speed 2) | TRN + REC | C.7 |
| 30 ($1E) | - | LFO param #3 (Speed 3) | TRN + REC | C.7 |
| 31 ($1F) | - | LFO param #4 (Depth 1) | TRN + REC | C.7 |
| 32 ($20) | - | LFO param #5 (Depth 2) | TRN + REC | C.7 |
| 33 ($21) | - | LFO param #6 (Depth 3) | TRN + REC | C.7 |
| 34 ($22) | - | FX1 param #1 | TRN + REC | C.7 |
| 35 ($23) | - | FX1 param #2 | TRN + REC | C.7 |
| 36 ($24) | - | FX1 param #3 | TRN + REC | C.7 |
| 37 ($25) | - | FX1 param #4 | TRN + REC | C.7 |
| 38 ($26) | - | FX1 param #5 | TRN + REC | C.7 |
| 39 ($27) | - | FX1 param #6 | TRN + REC | C.7 |
| 40 ($28) | - | FX2 param #1 | TRN + REC | C.7 |
| 41 ($29) | - | FX2 param #2 | TRN + REC | C.7 |
| 42 ($2A) | - | FX2 param #3 | TRN + REC | C.7 |
| 43 ($2B) | - | FX2 param #4 | TRN + REC | C.7 |
| 44 ($2C) | - | FX2 param #5 | TRN + REC | C.7 |
| 45 ($2D) | - | FX2 param #6 | TRN + REC | C.7 |
| 46 ($2E) | - | Track level | TRN + REC | C.7 |
| 47 ($2F) | - | Cue level | TRN + REC | C.7 |
| 48 ($30) | - | Crossfader | TRN + REC | C.7 |
| 49 ($31) | - | Track Mute | `0` = unmuted, `1–127` = muted; TRN + REC | C.7 |
| 50 ($32) | - | Track Solo | `0` = no solo, `1–127` = soloed; TRN + REC | C.7 |
| 51 ($33) | - | Track Cue | `0` = not cued, `1–127` = cued; TRN + REC | C.7 |
| 52 ($34) | - | Track Arm | `0` = track disarm, `1–127` = arm; TRN + REC | C.7 |
| 53 ($35) | - | Recorder Arm | `0` = rec disarm, `1–127` = arm; TRN + REC | C.7 |
| 54 ($36) | - | All Arm | `0` = all disarm, `1–127` = arm; TRN + REC | C.7 |
| 55 ($37) | - | Scene A Select | TRN + REC | C.7 |
| 56 ($38) | - | Scene B Select | TRN + REC | C.7 |
| 57 ($39) | - | Pickup SRC AB level | REC only | C.7 |
| 58 ($3A) | - | Pickup SRC CD level | REC only | C.7 |
| 59 ($3B) | - | Note on | `0` = C-1 … `127` = G9; REC only | C.7 |
| 60 ($3C) | - | Note off | `0` = C-1 … `127` = G9; REC only | C.7 |
| 61 ($3D) | - | Send request | `0` = all audio CC; REC only | C.7 |
| 112 ($70) | - | MIDI Trk 1 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 113 ($71) | - | MIDI Trk 2 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 114 ($72) | - | MIDI Trk 3 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 115 ($73) | - | MIDI Trk 4 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 116 ($74) | - | MIDI Trk 5 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 117 ($75) | - | MIDI Trk 6 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 118 ($76) | - | MIDI Trk 7 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 119 ($77) | - | MIDI Trk 8 Mute | `0` = unmute, `1–127` = mute; TRN + REC | C.7 |
| 120 ($78) | - | MIDI Trk 1 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 121 ($79) | - | MIDI Trk 2 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 122 ($7A) | - | MIDI Trk 3 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 123 ($7B) | - | MIDI Trk 4 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 124 ($7C) | - | MIDI Trk 5 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 125 ($7D) | - | MIDI Trk 6 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 126 ($7E) | - | MIDI Trk 7 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |
| 127 ($7F) | - | MIDI Trk 8 Solo | `0` = unsolo, `1–127` = solo; TRN + REC | C.7 |

### C.8 MIDI MODE CTRL CHANGE MAPPINGS (auto channel, MIDI mode — complete)

Applies "while in MIDI mode and CC DIRECT CONNECT is deactivated: the auto channel responds to the following CC messages."

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 16 ($10) | - | Playback param #1 (Note) | REC only | C.8 |
| 17 ($11) | - | Playback param #2 (Velocity) | REC only | C.8 |
| 18 ($12) | - | Playback param #3 (Length) | REC only | C.8 |
| 19 ($13) | - | Playback param #4 (Note 2) | REC only | C.8 |
| 20 ($14) | - | Playback param #5 (Note 3) | REC only | C.8 |
| 21 ($15) | - | Playback param #6 (Note 4) | REC only | C.8 |
| 22 ($16) | - | Amp param #1 (Transpose) | REC only | C.8 |
| 23 ($17) | - | Amp param #2 (Legato) | REC only | C.8 |
| 24 ($18) | - | Amp param #3 (Mode) | REC only | C.8 |
| 25 ($19) | - | Amp param #4 (Speed) | REC only | C.8 |
| 26 ($1A) | - | Amp param #5 (Octave Range) | REC only | C.8 |
| 27 ($1B) | - | Amp param #6 (Arp Note Length) | REC only | C.8 |
| 28 ($1C) | - | MIDI LFO param #1 (Speed 1) | REC only | C.8 |
| 29 ($1D) | - | MIDI LFO param #2 (Speed 2) | REC only | C.8 |
| 30 ($1E) | - | MIDI LFO param #3 (Speed 3) | REC only | C.8 |
| 31 ($1F) | - | MIDI LFO param #4 (Depth 1) | REC only | C.8 |
| 32 ($20) | - | MIDI LFO param #5 (Depth 2) | REC only | C.8 |
| 33 ($21) | - | MIDI LFO param #6 (Depth 3) | REC only | C.8 |
| 34 ($22) | - | Pitch bend | REC only | C.8 |
| 35 ($23) | - | Aftertouch | REC only | C.8 |
| 36 ($24) | - | CC #1 param | REC only | C.8 |
| 37 ($25) | - | CC #2 param | REC only | C.8 |
| 38 ($26) | - | CC #3 param | REC only | C.8 |
| 39 ($27) | - | CC #4 param | TRN only | C.8 |
| 40 ($28) | - | CC #5 param | TRN only | C.8 |
| 41 ($29) | - | CC #6 param | TRN only | C.8 |
| 42 ($2A) | - | CC #7 param | TRN only | C.8 |
| 43 ($2B) | - | CC #8 param | TRN only | C.8 |
| 44 ($2C) | - | CC #9 param | TRN only | C.8 |
| 45 ($2D) | - | CC #10 param | TRN only | C.8 |
| 49 ($31) | - | MIDI Track Mute | `0` = unmuted, `1–127` = muted; TRN only | C.8 |
| 50 ($32) | - | MIDI Track Solo | `0` = no solo, `1–127` = soloed; TRN only | C.8 |
| 54 ($36) | - | All Arm | `0` = all disarm, `1–127` = arm; TRN only | C.8 |
| 55 ($37) | - | Scene A Select | TRN only | C.8 |
| 56 ($38) | - | Scene B Select | TRN only | C.8 |
| 112 ($70) | - | MIDI Trk 1 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 113 ($71) | - | MIDI Trk 2 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 114 ($72) | - | MIDI Trk 3 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 115 ($73) | - | MIDI Trk 4 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 116 ($74) | - | MIDI Trk 5 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 117 ($75) | - | MIDI Trk 6 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 118 ($76) | - | MIDI Trk 7 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 119 ($77) | - | MIDI Trk 8 Mute | `0` = unmute, `1–127` = mute; TRN only | C.8 |
| 120 ($78) | - | MIDI Trk 1 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 121 ($79) | - | MIDI Trk 2 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 122 ($7A) | - | MIDI Trk 3 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 123 ($7B) | - | MIDI Trk 4 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 124 ($7C) | - | MIDI Trk 5 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 125 ($7D) | - | MIDI Trk 6 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 126 ($7E) | - | MIDI Trk 7 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |
| 127 ($7F) | - | MIDI Trk 8 Solo | `0` = unsolo, `1–127` = solo; TRN only | C.8 |

### C.1–C.6 NOTE MAPPINGS (not CC — the complete note tables)

**C.1 STANDARD NOTE MAPPING** (default; used with TRACKS trig mode + AUDIO NOTE IN = FOLLOW FW, and the STANDARD MIDI MAP):

| Note | Function | Note | Function |
| :--- | :--- | :--- | :--- |
| C1 (24) | Audio Track 1 Play | C4 (60) | Combo rec |
| C#1 (25) | Audio Track 2 Play | C#4 (61) | INAB rec |
| D1 (26) | Audio Track 3 Play | D4 (62) | INCD rec |
| D#1 (27) | Audio Track 4 Play | D#4 (63) | SRC3 rec |
| E1 (28) | Audio Track 5 Play | E4 (64) | Pickup Play/Stop |
| F1 (29) | Audio Track 6 Play | F4 (65) | Multiply |
| F#1 (30) | Audio Track 7 Play | F#4 (66) | Mute active track |
| G1 (31) | Audio Track 8 Play | G4 (67) | Cue active track |
| G#1 (32) | — | G#4 (68) | Active track up |
| A1 (33) | Sequencer Stop | A4 (69) | Active track down |
| A#1 (34) | Sequencer Start | A#4 (70) | Toggle Seq sync |
| B1 (35) | Sequencer Restart | B4 (71) | Toggle Seq sync + start |
| C2 (36) | Audio Track 1 Sample Trigger | C5 (72) | Track Sample Pitch −12 |
| C#2 (37) | Audio Track 2 Sample Trigger | C#5 (73) | Track Sample Pitch −11 |
| D2 (38) | Audio Track 3 Sample Trigger | D5 (74) | Track Sample Pitch −10 |
| D#2 (39) | Audio Track 4 Sample Trigger | D#5 (75) | Track Sample Pitch −9 |
| E2 (40) | Audio Track 5 Sample Trigger | E5 (76) | Track Sample Pitch −8 |
| F2 (41) | Audio Track 6 Sample Trigger | F5 (77) | Track Sample Pitch −7 |
| F#2 (42) | Audio Track 7 Sample Trigger | F#5 (78) | Track Sample Pitch −6 |
| G2 (43) | Audio Track 8 Sample Trigger | G5 (79) | Track Sample Pitch −5 |
| G#2 (44) | — | G#5 (80) | Track Sample Pitch −4 |
| A2 (45) | — | A5 (81) | Track Sample Pitch −3 |
| A#2 (46) | — | A#5 (82) | Track Sample Pitch −2 |
| B2 (47) | — | B5 (83) | Track Sample Pitch −1 |
| C3 (48) | MIDI Track 1 Play | C6 (84) | Track Sample Pitch 0 |
| C#3 (49) | MIDI Track 2 Play | C#6 (85) | Track Sample Pitch +1 |
| D3 (50) | MIDI Track 3 Play | D6 (86) | Track Sample Pitch +2 |
| D#3 (51) | MIDI Track 4 Play | D#6 (87) | Track Sample Pitch +3 |
| E3 (52) | MIDI Track 5 Play | E6 (88) | Track Sample Pitch +4 |
| F3 (53) | MIDI Track 6 Play | F6 (89) | Track Sample Pitch +5 |
| F#3 (54) | MIDI Track 7 Play | F#6 (90) | Track Sample Pitch +6 |
| G3 (55) | MIDI Track 8 Play | G6 (91) | Track Sample Pitch +7 |
| G#3 (56) | — | G#6 (92) | Track Sample Pitch +8 |
| A3 (57) | — | A6 (93) | Track Sample Pitch +9 |
| A#3 (58) | — | A#6 (94) | Track Sample Pitch +10 |
| B3 (59) | — | B6 (95) | Track Sample Pitch +11 |
| — | — | C7 (96) | Track Sample Pitch +12 |

Notes: chromatic trig keys sent to the auto channel or the active track's MIDI channel can, in LIVE RECORDING or while holding a note trig, enter note trigs with locked PTCH parameters. CC messages sent to those channels can be recorded in LIVE RECORDING or when entering parameter/scene locks. **Active track up/down only works on the auto channel.**

**C.2 CHROMATIC NOTE MAPPING:** C5 (72) – C7 (96) = Track Sample Pitch −12 … +12. This 2-octave range applies to **audio tracks only**; MIDI tracks play and record the full 128-note range.

**C.3 SLOTS NOTE MAPPING:** C-1 (0) – G9 (127) = Slot 1 – Slot 128 (first slot on C-1, next on C#-1, upward according to how many slots hold samples).

**C.4 SLICES NOTE MAPPING:** C0 (12) – D#5 (75) = Slice 1 – Slice 64 (first slice on C0, then C#0…). The sample must contain slices.

**C.5 QUICK MUTE NOTE MAPPING:** C0 (12) – G0 (19) = mute/unmute audio tracks 1–8; G#0 (20) – D#1 (27) = mute/unmute MIDI tracks 1–8.

**C.6 DELAY CONTROL NOTE MAPPING** (for tracks using the Echo Freeze Delay effect):

| Note | Function |
| :--- | :--- |
| C0 (12) – G0 (19) | Selects delay TIME values of 1, 2, 4, 8, 16, 32, 64 and 128 |
| G#0 (20) – D#1 (27) | Selects the track to control (1–8) |
| C2 (36) – G2 (43) | Selects delay TIME values of 1, 3, 6, 12, 24, 48, 96 and 128 |
| G#2 (44) – D#3 (51) | Selects the track to control (1–8) |

The track-select note must be **held** (note on) while the second note selects the TIME value.

## 5. MIDI Implementation Matrix

The Octatrack MKII ships **no printed MIDI implementation chart**; the matrix below is derived from the explicit TRN/REC columns of Appendix C plus stated menu behaviour. `O` = supported, `X` = not supported, "not documented" = the manual is silent.

| Function | Transmit | Receive | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | Auto channel + per-track TRIG channels + 8 MIDI-track channels | Same channels | `PROJECT > MIDI > CHANNELS`; audio/MIDI tracks sharing a channel block each other (§3) |
| Note On / Off | O — `AUDIO NOTE OUT` = `EXT`/`INT+EXT`; MIDI tracks; C.7 CC 59/60 "Note on/off" | O — `AUDIO NOTE IN` (`STANDARD`/`FOLLOW TM`/`MAP/TRACK`); audio note maps C.1–C.6 | Notes 24–31 = audio tracks, 36–43 = sample trig, 48–55 = MIDI tracks |
| Velocity | O (MIDI tracks; playback param #2 / C.8 CC 17) | Not documented for audio tracks | Velocity is a MIDI-track playback parameter |
| Pitch bend | Not documented | O — C.8 CC 34 "Pitch bend" (MIDI mode) | |
| Aftertouch | Not documented | O — C.8 CC 35 "Aftertouch" (MIDI mode) | |
| Control Change | O — per C.7 TRN column; `AUDIO CC OUT` = `EXT`/`INT+EXT` | O — per C.7/C.8 REC columns; `AUDIO CC IN` must be enabled | 64 + 51 documented rows (§4) |
| NRPN | X | X | Not mentioned anywhere in the manual |
| Program Change | O — `PROG CH SEND`, on pattern change | Not documented | Channel set by `SYNC > CHANNEL` |
| Bank Select | Not documented | Not documented | |
| MIDI Clock | O — `CLOCK SEND` | O — `CLOCK RECEIVE` | 16-second sync-lost window when both clock and transport receive are on |
| Transport (start/stop/continue) | O — `TRANSPORT SEND` | O — `TRANSPORT RECEIVE` | |
| Song Position Pointer | O — included in `TRANSPORT SEND` | O — included in `TRANSPORT RECEIVE` | |
| System Exclusive | Not documented | Not documented | OS upgrade runs from the STARTUP menu, not documented as SysEx |
| Turbo (Elektron protocol) | O | O | Negotiated in `MIDI > TURBO STATUS`, up to ×10 |
| Local On/Off | X (no Local message) | X | `AUDIO CC OUT = EXT` / `AUDIO NOTE OUT = EXT` act as per-track local-off |
| All Notes Off / Active Sense / Reset | Not documented | Not documented | |

## 6. Global Settings & Key Button Combos

### PROJECT menu (`[PROJ]`, `[FUNC]`+`[PROJ]` = save)

| Sub-menu | Contents |
| :--- | :--- |
| **PROJECT** | Rename, save, save as, reload, clear, change project |
| **SYSTEM** | USB DISK MODE · OS UPGRADE · DATE/TIME · **PERSONALIZE** · CARD TOOLS · STATUS |
| **CONTROL** | AUDIO · INPUT · SEQUENCER · **MIDI SEQUENCER** (incl. `CC DIRECT CONNECT`) · MEMORY · METRONOME |
| **MIDI** | CONTROL · SYNC · CHANNELS · TURBO STATUS (§3) |
| **MIXER** | Input/output routing, track mutes/solo, MAIN and CUE levels |
| **TEMPO** | Tempo, TAP TEMPO, PATTERN TEMPO NUDGE, SAMPLE TEMPO NUDGE |

`[FUNC]`+`[MIDI]` jumps to the MIDI SYNC settings; `[FUNC]`+`[CUE]` reloads the part; `[FUNC]`+`[MIX]` toggles the metronome.

### STARTUP menu (chapter 18)

| Item | Behaviour |
| :--- | :--- |
| **TEST MODE** | Hardware test routines |
| **EMPTY RESET** | Resets the project to an empty state |
| **MIDI UPGRADE** | OS upgrade over MIDI (fallback when USB/CF upgrade fails) |
| **SEND UPGRADE** | Sends the OS image out over MIDI to another unit |
| **EXIT** | Leaves the STARTUP menu |

### Key press combinations (chapter 19, complete)

| Combination | Action |
| :--- | :--- |
| `[REC1/2/3]`+`[BANK]` | Opens the active track's recorder buffer in the audio editor |
| `[BANK]`+`[TRIG]` | Selects the active bank |
| `[CUE]`+`[YES]` | Previews the selected sample through the **cue** outputs |
| `[CUE]`+`[AUDIO RECORD AB/CD]` | Cues the chosen audio input |
| `[CUE]`+`[TRACK]` | Cues the chosen track |
| `[CUE]`+LEVEL | Sets the cue level of a track |
| `[NO]`+`[TRACK]` | LIVE RECORDING: erase trigs on the track |
| `[NO]`+knob push | LIVE RECORDING: erase parameter locks on the track |
| `[FUNC]`+`[REC1/2]` | RECORDING SETUP 1/2 menus |
| `[FUNC]`+`[REC3]` | RECORDING EDIT menu |
| `[FUNC]`+`[BANK]` | TRACK TRIG EDIT menu (context-dependent in QUICK ASSIGN / SRC SETUP / ARRANGER / PARTS) |
| `[FUNC]`+`[CUE]` | Reloads the active part to its saved settings |
| `[FUNC]`+`[PROJ]` | Saves the project |
| `[FUNC]`+`[PART]` | Edits the current part |
| `[FUNC]`+`[AED]` | CREATE SLICE GRID menu |
| `[FUNC]`+`[MIX]` | Metronome on/off |
| `[FUNC]`+`[MIDI]` | MIDI sync settings |
| `[FUNC]`+`[TRACK]` | Mutes the chosen track |
| `[FUNC]`+`[PTN]` | ARRANGER menu |
| `[FUNC]`+`[TRACK PARAMETER]` | SETUP menu of that TRACK PARAMETER page |
| `[FUNC]`+`[SCENE A/B]` | Mutes scene A or scene B |
| `[FUNC]`+`[PAGE]` | SCALE SETUP menu |
| `[FUNC]`+`[TRIG]` | GRID RECORDING: places lock trigs and one-shot trigs |
| `[FUNC]`+`[TRIG 9…16]` | Manually trigs trigless trigs instead of sample trigs (TRACKS or CHROMATIC trig mode) |
| `[FUNC]`+`[TEMPO]` | Tap tempo |
| `[FUNC]`+`[RECORD]` / `[PLAY]` / `[STOP]` | Copy / clear / paste (context-dependent) |
| `[FUNC]`+`[UP]`/`[DOWN]` | Faster scrolling; with no menu open, changes the active **TRIG mode** |
| `[FUNC]`+`[LEFT]`/`[RIGHT]` | GRID RECORDING: nudge trigs one step back/forth |
| `[FUNC]`+`[YES]` | Previews the selected sample through the **main** outputs |
| `[FUNC]`+`[NO]` (held) | LIVE RECORDING: removes all parameter locks from the active track |
| `[FUNC]`+LEVEL | Adjusts MAIN in the MIXER menu |
| `[PTN]`+`[TRIG]` | Selects the active pattern |
| `[PAGE]`+`[RECORD]`/`[PLAY]`/`[STOP]` | Copy / clear / paste the active pattern page |
| `[SCENE A/B]`+`[TRIG]` | Assigns a scene to the selected scene slot |
| `[TRACK]`+`[PLAY]` / `[STOP]` | Trigs / stops the sample of the track's machine |
| `[TRACK]`+`[BANK]` | Opens the track's sample in the audio editor |
| `[TRACK]`+`[REC1/2]` / `[REC3]` | Sampling from the audio inputs / internal sampling |
| `[TRACK]`+`[YES]` / `[NO]` | Re-arms / disarms one-shot recorder trigs of that track |
| `[TRACK]`+`[LEFT]`/`[RIGHT]` | Nudges the BPM of the track's sample |
| `[TRACK PARAMETER]`+`[RECORD]`/`[STOP]`/`[PLAY]` | Copy / paste / initialize a TRACK PARAMETER page |
| `[TRACK PARAMETER]`+`[YES]` / `[NO]` | Randomize that parameter / reset to the last saved part |
| `[SCENE]`+`[RECORD]`/`[PLAY]`/`[STOP]` | Copy / clear / paste the assigned scene |
| `[TRIG]`+`[NO]` | Converts between lock trig / trigless trig / sample trig |
| `[TRIG]`+`[UP]`/`[DOWN]` | GRID RECORDING: SAMPLE LOCK menu |
| `[TRIG]`+`[LEFT]`/`[RIGHT]` | GRID RECORDING: MICRO TIMING menu |
| `[TRIG]`+`[RECORD]` / `[STOP]` | Copies / pastes the selected trig |
| `[TRIG]`+`[PLAY]` | Clears all parameter locks from the selected trig |
| `[TRIG]`+`[YES]` / `[CUE]` | Previews an audio-track trig on MAIN / CUE (also previews MIDI-track trigs) |
| `[MIDI]`+`[UP]`/`[DOWN]` | AUDIO NOTE IN = MAP/TRACK: selects the MIDI MAP configuration for the active track |

## 7. Complete Manual Reference

### 1. Introduction / conventions

The manual defines its own typography: key names in brackets (`[PLAY]`), menu paths with arrows, parameter names in CAPITALS, and secondary (`[FUNC]`) functions printed in grey on the panel. It documents the Octatrack MKII running OS 1.40A.

### 2. The background of the Octatrack MKII

The instrument is presented through its intended roles: **looper device**, **radical sound processor**, **backing track machine**, **live setup hub**, **remix tool** and **effects unit extraordinaire** — framing that explains why the machine pairs a sampler architecture with a full MIDI sequencer.

### 3. Panel layout and connectors

Front panel controls and rear connectors are reproduced in §2. Accessories: rack mount kit, carrying bag and protective lid. The **Compact Flash card reader** section covers card handling, and `3.4.1` the card specifications. `3.5 CONNECTING THE UNIT` covers power and audio/MIDI/USB hookup; `3.6` the care instructions.

### 4. Overview of the structure

Sets → Audio Pool → Projects → Flex/Static slot lists → Banks → Patterns → Parts → Scenes → Arrangements → Tracks → Machines, plus `4.12 HOW INFORMATION IS HANDLED` (what is stored where and what a pattern/part/scene actually owns). See §1 for the hierarchy table.

### 5. The user interface

Menus and windows, parameter editing (quick editing, value jump, quick scrolling), copy/clear/paste conventions, the NAMING menu and pop-up menu naming — the interaction grammar used by every later chapter.

### 6. Quick start

Demo mode and the demo patterns; adjusting parameters; experimenting with **scenes**; recording with GRID RECORDING; recording with LIVE RECORDING; using **parameter locks**. Then mounting a Set, loading a Project, loading samples, assigning a **machine** to a track and a sample to a machine.

### 7. Sets

Creating and mounting a set, and the **Audio Pool**: adding content plus `7.2.2 AUDIO FILE COMPATIBILITY` (the accepted audio formats).

### 8. Projects

Projects and RAM memory; loading/creating projects; loading samples into the sample slots (Quick Assign menu, SRC SETUP menu, file browser); the PROJECT menu; SYSTEM (USB disk mode, OS upgrade, date/time, **personalize**, card tools, status); CONTROL (audio, input, sequencer, MIDI sequencer, memory, metronome); MIDI (§3); the MIXER menu; the TEMPO menu with tap tempo and pattern/sample tempo nudge.

### 9. Track recorders and Pickup machines

Recording edit and setup menus (recording edit; setup 1 — source, loop, trigger, length; setup 2), sampling methods (**manual sampling**, **recorder trig sampling**, playback of captured recorder samples), and **Pickup machine** sampling: master/slave Pickup machines, controlling them, and sequencer-to-Pickup sync.

### 10. Banks, parts and scenes

Banks; **parts** (quick select, part edit, part reload — 4 parts per bank; `[FUNC]`+`[CUE]` reloads); **scenes** (assigning/adjusting, scene volume locking, scene mute, scene copy, scene clear) and how the crossfader interpolates Scene A → Scene B.

### 11. Tracks

The difference between **Flex** (RAM) and **Static** (CF streaming) machines; assigning machines to tracks; the track parameter pages (playback, amp, LFO, FX1, FX2); track mutes, cues and the track recorder keys.

### 12. The sequencer

Patterns, pattern control and chaining; recording modes (GRID / LIVE); trig types (**sample trigs, note trigs, lock trigs, trigless trigs, one-shot trigs, swing trigs, slide trigs, recorder trigs**); parameter locks and sample locks; **trig modes** (Tracks, Chromatic, Slots, Slices, Quick Mute, Delay Control) with their MIDI note mappings (§4); copy/paste/clear at pattern, track, page, parameter-page and trig level; the TRACK TRIG EDIT menu; PATTERN SETTINGS; micro timing; **conditional locks**; FILL mode; SCALE SETUP (normal and per track).

### 13. The Audio Editor

Trim, Slice (create-slice-grid and slice management), Edit (fade/loop points and file editing), Attributes and File operations — the destructive sample-editing side of the machine.

### 14. The Arranger

The arrangement editor: edit (pattern chains, repeats, transpose, tempo, mutes), rename, change, chain, clear, save, reload.

### 15. The MIDI sequencer

Accessing MIDI mode; **how MIDI is routed** (the audio/MIDI channel blocking rule, §3); MIDI mode recording and parameter locking; the MIDI track parameter pages: **NOTE MAIN / NOTE SETUP**, **ARPEGGIATOR MAIN / SETUP**, **MIDI LFO MAIN / SETUP**, **CTRL 1 MAIN / SETUP** and **CTRL 2 MAIN / SETUP**. The CTRL pages carry CC1–CC10 with **MIDI CC LEARN**: `[FUNC]`+knob C–F arms learn, and the next CC arriving on the auto channel or the active track's channel is assigned to that parameter — the documented way to map an external synth's cutoff into the Octatrack's CC pages.

### 16. Setup examples

**Performance hub** (DIR method and THRU-machine method), **external effects** integration, **processing live instruments**, **DJ mixer and sampler** use (DIR vs THRU mixing), and **MIDI control centre** operation including CC DIRECT CONNECT with the auto channel.

### 17. Tutorials

Step-by-step walkthroughs: track recorder sampling (manual, recorder trigs, playback, Pickup machine, and Pickup control by MIDI foot controller — sending **CC 59 with value 60** is interpreted as combo recording), loop remixing with slices and with the crossfader, preparing loops and samples, the unit as a DJ deck, and as an effects processor.

### 18. STARTUP menu · 19. Key combinations · 20. Technical information · 21. Credits

STARTUP menu items and the complete key-combination list are in §6; the electrical, hardware and physical specifications are in §2 (44.1 kHz/24-bit converters, +17 dBu peak outputs, 440 Ω unbalanced main output impedance, 21 kΩ inputs, 7 W typical, PSU-3c 12 V DC/2 A). Credits and contact information follow in chapter 21.

### Appendices

**Appendix A: Machine reference** — `A.1 THRU` (THRU MAIN / THRU SETUP) · `A.2 FLEX` (FLEX MAIN / FLEX SETUP) · `A.3 STATIC` (STATIC MAIN / STATIC SETUP) · `A.4 NEIGHBOR` (NEIGHBOR MAIN / NEIGHBOR SETUP) · `A.5 PICKUP` (PICKUP MAIN / PICKUP SETUP) — the per-machine parameter reference.

**Appendix B: Effects reference** — `B.1 NONE` · `B.2 12/24DB MULTI MODE FILTER` · `B.3 2-BAND PARAMETRIC EQ` · `B.4 DJ STYLE KILL EQ` · `B.5 2-10 STAGE PHASER` · `B.6 FLANGER` · `B.7 2-10 TAP CHORUS` · `B.8 SPATIALIZER` · `B.9 COMB FILTER` · `B.10 DYNAMIX COMPRESSOR` · `B.11 LO-FI COLLECTION` · `B.12 ECHO FREEZE DELAY` · `B.13 GATEBOX PLATE REVERB` — each with its MAIN and SETUP parameter pages. The Echo Freeze Delay is the effect addressed by the C.6 delay-control note mapping.

**Appendix C: MIDI control reference** — reproduced complete in §4 (C.1–C.8).

**Index** — alphabetical index of the printed manual.








