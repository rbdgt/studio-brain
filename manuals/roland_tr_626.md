---
device_id: roland_tr_626
manufacturer: Roland
model: TR-626
manual_version: "Owner's Manual (OCR of the owner's scan; no edition or print date stated)"
---

# Roland TR-626 - normalized manual

**Source.** `Y:\Gear_Synth_Roland_TR-626\rolandtr-626ownersmanual.pdf` (5.28 MB, 133 pp). The PDF is **image-only** -
probed on pages 1-2, no text layer - so it was ingested with **GPU OCR** (EasyOCR via `tools/ingest_manual.py
--ocr`, four chunks: 1-30, 31-65, 66-100, and 101-133 at `--scale 2.0`, which was the only setting the tail pages
would finish at). Raw transcript: `manuals/raw/rolandtr-626ownersmanual.md` (3,925 lines).

**The PDF contains the manual TWICE.** Pages ~1-100 carry the body, and the tail (~101-133) repeats it *plus* the
**specification page**, the **exclusive-message data format** and the **MIDI implementation chart** - which is why
those facts appear in this file only from the second copy. Both copies are in the raw transcript.


**Read this first: the OCR is noisy.** This is a 1987 photocopied manual, and EasyOCR mis-reads letters throughout
(`Installation` -> "Instelletion", `Track` -> "Trock", `Level` -> "Lovel"). Section and control names below are the
guide's, with obvious OCR damage repaired; **numbers and specifications are quoted only where the scan reads
cleanly**, and an unreadable figure is marked unreadable rather than guessed. Where a fact could not be settled, it
is named as a gap at the end of this file.

## 1. Architecture & Signal Flow

- **What it is.** A *Rhythm Composer*: a drum machine of digitally recorded drum voices, played from 16 **Main
  Keys** (pads) with block switching (one voice per main key) and individual switching.
- **Drum voices.** The guide says the TR-626 "stores **30 different drum voices** including Latin percussions",
  organised in **voice groups** - and *"the drum voices belonging [to] the same voice group cannot be sounded
  simultaneously"*, which is the machine's real polyphony limit rather than a voice count. Groups named in the
  voice table: snare (SD1/SD2), low timbale, cymbals (crash / ride / china / cup), toms (hi/mid/low + hi tom 2),
  open and closed hi-hat, rim shot / snare 3, bass drum 1/2, hand clap, claves, mute hi conga, shaker, cowbell,
  tambourine and agogo (low/high).
- **Pitch and level per voice.** Each drum voice's pitch and level are independently settable and are memorised.
- **Patterns.** **96 rhythm patterns: 48 preset and 48 user-programmed.** The specification page breaks that down:
  48 preset patterns, 16 each in groups **A, B and C**, and 48 user patterns, 16 each in groups **D, E and F** - and
  with the M-128D card that becomes **48 patterns in each of 3 banks**. Patterns are selected from the 16 Main Keys;
  a pattern has **16 steps** and can be chained, copied, block-written and given a scale and a *last step*.
- **Tracks.** **6 tracks** (song arrangements) of up to **999 bars total** (6 tracks in each of 3 banks with the card),
  built from the patterns, with delete, insert, copy, block writing, last measure, continue-start and block play.
- **Two writing methods.** **Step Writing** (enter one step at a time, tempo irrelevant) and **Tap Writing** (play
  the rhythm in time against a metronome). Accents, flams (with a settable flam interval), shuffle and block
  writing are available in both.
- **Memory layout.** Internal memory is one bank; the optional **M-128D memory card** adds two more (the guide's
  troubleshooting calls them "Memory Banks 2 and 3"), so the card "increases the memory capacity 3 times".
- **Tape interface.** A pilot tone is output on a sync jack and recorded to an MTR track, so the TR-626 can be
  resolved to tape; the guide warns that tape sync cannot work above **tempo 180**.
- **MIDI.** MIDI IN and MIDI OUT (the guide lists "IN / OUT" - **there is no THRU socket**). Received data: key
  (note) information, Track Number (Song Select), Bar Number (Song Position Pointer), synchronisation (clock,
  start/stop) and pattern/track/level/pitch data by System Exclusive.

## 2. Physical I/O & Electrical Specs

The guide's rear-panel page is a **drawing**, but its **specification page** lists every socket by name. Jack *types*
are **owner-confirmed (2026-11-29)**: the mix outputs are an **L/R pair of 1/4-inch jacks**, the headphones are
**1/4-inch stereo TRS**, and the multi-outs, trigger, tape-sync and footswitch jacks are **all 1/4-inch**.

| Socket (specification page wording) | What the guide says it does | Connector |
| :--- | :--- | :--- |
| **Stereo Out Jack (L)** and **Mono/Stereo Out Jack (R)** | The summed stereo output pair | 1/4" (owner) |
| **Headphone Jack** | Stereo headphones | 1/4" stereo TRS (owner) |
| **Multi Out Jack** (eight of them) | Each drum voice can be output individually, e.g. through an effect box; a voice sent out of a multi-out is not also sent out of the mix output | 1/4" (owner) |
| **Tape In/Out Jack** | Tape storage: save/verify/load of pattern and track data | 1/4" (owner) |
| **Tape Sync In Jack** and **Tape Sync Out Jack** | The **pilot tone** tape-sync pair - out while running, in when resolving to tape | 1/4" (owner) |
| **Trigger Jack** | Fires when a **rim shot** in the pattern plays: a pulse of **+5 V approx., 18 ms** | 1/4" (owner) |
| **Start/Stop** (pedal switch) | Start/stop from an optional footswitch (**DP-2**, **BOSS FS-5L**) | 1/4" (owner) |
| **MIDI IN Connector**, **MIDI OUT Connector** | "equipped with (IN / OUT)" - **no MIDI THRU socket exists** | 5-pin DIN (MIDI standard) |
| **Memory Card Slot** | Takes the optional **M-128D** card (banks 2 and 3) | - (no cable) |
| **AC Adaptor Jack (9V)** | *"Use PSA series AC Adaptor only"* | barrel (size not printed) |

**Multi-out assignment.** The specification page prints a display list of the eight jacks and their voices; the
body's table (p.75) carries the same eight. **The two sources order the tom/hi-hat jacks differently**, so the *set*
is recorded below rather than a left-to-right position:

| MULTI OUT jack | Drum voices sent to it |
| :--- | :--- |
| BASS DRUM | BASS DRUM 1, 2 |
| SNARE | SNARE DRUM 1 / 2 / 3, RIM SHOT |
| LOW TOM | LOW TOM 1, 2 |
| MID TOM | MID TOM 1, 2 |
| HI TOM | HI TOM 1, 2 |
| HI-HAT | CLOSED HI-HAT, OPEN HI-HAT |
| CRASH | CRASH CYMBAL, CHINA CYMBAL |
| RIDE | RIDE CYMBAL, CUP |

**Specification page, verbatim where legible:**

| Item | Value |
| :--- | :--- |
| Preset rhythm patterns | **48** (16 each in groups A, B, C) |
| User rhythm patterns | **48** (16 each in groups D, E, F); **48 patterns in each of 3 banks** with the M-128D |
| Tempo | printed as *"40 beats per minute"* - the range's leading digit(s) are missing in the scan |
| Tracks | **6** (max **999 bars** total); 6 tracks in each of 3 banks with the card |
| Steps (in bar) | **16** |
| Accent | **-3 to +3** (7 levels), per drum voice |
| Pitch | **-7 to +7** (15 pitches), per drum voice |
| Level | **0 to +5** (6 levels), per drum voice |
| Drum voices | **8 voice groups, total of 30 voices** |
| Dimensions | **400 (W) x 194 (D) x 55 (H) mm** |
| Weight | printed as "15-3/4 ... 14 oz (including the battery)" - not legible as one value |
| Consumption | the label is printed and the **value is missing** in the scan |
| Accessories | **6 x UM-3 (AA) dry cells**, owner's manual, preset rhythm score/sheets, operation chart, "MIDI" booklet |
| Options | **BOSS PSA series** adaptor, **DP-2 / BOSS FS-5L** pedal switch, **M-128D** memory card |

**Power.** The adaptor socket is printed as **"AC Adaptor Jack (9V)"** - so 9 V *is* documented; the guide names the
adaptors only by model (BOSS PSA-120 / 220 / 240, "depending on the voltage system in your country") and prints no
current or polarity. Owner-confirmed (2026-11-29): **9 V DC / 50 mA, centre negative**; barrel size is not stated
anywhere. The six **UM-3 (AA)** cells sit in a bottom compartment for **memory backup** - the guide gives sixteen
hours of service life, ten minutes to change them before memory is lost, and says they must stay fitted even on AC.

**Not printed anywhere:** power consumption (label only), a legible weight, and any dBu/level figure for the outputs.



## 3. Sync, Clock & MIDI Routing Rules

- **Sockets: IN and OUT only.** There is no THRU, so the TR-626 can never sit in the middle of a MIDI chain and
  forward another machine's data - a rig that needs that has to route around it.
- **Reception channel** ("basic channel"): **1-16**, changed with the Up/Down keys while the MIDI function page is
  displayed, and **retained in memory** (the guide notes the setting survives power-off and applies in every bank).
- **OMNI mode**: on/off. With OMNI ON the TR-626 "will be received no matter what channel" arrives on; the guide's
  advice is to use it when only one receiving device is connected.
- **Key (note) numbers**: every drum voice has one, range **25-99**, and they are **common to reception and
  transmission**. Factory setting per the guide: 25 onwards. If one key number is given to more than one voice,
  only one sounds, and the rule is stated: the voice shown on the lower line above the Main Keys wins, and within a
  line the smaller Main Key number wins.
- **Transmission channels** are set **per sound source** ("allows for more than one MIDI sound source to be
  controlled separately"), range 1-16, and the factory setting is **channel 10** for all of them.
- **Velocity = level.** The volume of each drum voice on received note events is set by the note's velocity; the
  per-voice level stored in the bank is **ignored** for incoming notes, and a voice whose level is zero stays silent
  even when the note arrives.
- **SYNC mode** (one setting, three states): **SYNC OFF**, **MIDI SYNC**, **TAPE SYNC**.
  - As **master** (SYNC OFF): its Start/Stop drives the slaves and the tempo is the TR-626's (the guide's
    synchronised-play walkthrough). Slave devices that understand **Song Select** and **Song Position Pointer** follow
    its track and bar number.
  - As **slave** (MIDI SYNC): an external device controls tempo, start and stop. The guide's warning: *"Turn the SYNC
    mode off in order to transmit playing data from [a] sequencer or other rhythm machines"* - with MIDI SYNC
    selected, note data from a sequencer is not treated as pattern playing data.
  - **TAPE SYNC**: the pilot tone on the TAPE IN/OUT jack controls the tempo, and the guide caps it - synchronised
    playing "cannot be done correctly at any setting above" **tempo 180**.
  - Leaving a sync mode: in TAPE SYNC, pressing Start/Stop again returns it to SYNC OFF; in MIDI SYNC it takes
    Start/Stop and then the Down key (the guide's own recovery step).
- **System Exclusive** carries whole-bank data: pattern, track, level and pitch settings, transferred in block to
  another TR-626 or any unit that can store them. The guide's example takes about **5 seconds**; both machines must
  be in the internal memory bank (copy card data into bank 1 first), and the reception channel is used as the
  basic channel.
- **Song Select / Song Position Pointer** are received so a sequencer can address a track and a bar.
- **No clock transmit while stopped**, no MIDI merge, and no channel-per-voice reception beyond the one basic channel
  (+ OMNI): the per-voice 1-16 transmission channels are for **sending** to several modules, not for receiving.

## 4. MIDI CC & NRPN Reference Table

**The guide prints no controller (CC) table and no NRPN table.** Its MIDI chapter documents five kinds of message,
and the implementation chart marks **Control Change `X`** (page "MIDI Implementation Chart"). The five kinds are:

1. key (note) information per voice,
2. Track Number (**Song Select**),
3. Bar Number (**Song Position Pointer**),
4. synchronisation signals (clock, start/stop),
5. pattern, track, level and pitch data by **System Exclusive**.

So a TR-626 cannot be commanded with CCs: pitch and level are set on the instrument (or sent inside a SysEx block),
and the only per-voice MIDI numbers are the **key numbers, 25-99**, which are common to reception and transmission.

The numbers the guide does print, collected in one place:

| Item | Printed value |
| :--- | :--- |
| Reception channel (basic channel) | 1-16, memorised |
| Transmission channel, per sound source | 1-16, factory **10** |
| Key (note) number, per drum voice | **25-99**, factory 25 onwards, RX and TX shared |
| Tempo limit for TAPE SYNC | **180** ("cannot be done correctly" above it) |
| Trigger pulse at TRIGGER OUT | **+5 V approx., 18 ms** |
| SysEx bank transfer time (guide's example) | about **5 seconds** |

## 5. MIDI Implementation Matrix

The guide **does print an implementation chart** - it is in the second copy of the manual, and it appears twice in
the scan. It is reproduced **verbatim** below; its grid survives only partly through OCR (column marks drift and
several cells are blank in the original), and the readable reading follows.

|                  |                                           | Transmitted                                                                                                         | Recognized                                                                                                          | Remarks                                                                                                             |
|------------------|-------------------------------------------|---------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|---------------------------------------------------------------------------------------------------------------------|
| Basic Channel    | Dclault Changcd                           | 1-16 1-16                                                                                                           | 1 -16 1 -16                                                                                                         | Memorized (non-volatile)                                                                                            |
| Mode             | Dclaull Messagcs Allcrcd                  | Mode 3                                                                                                              | Mode 1 OMNI ON/OFF                                                                                                  | Memorized (non-volatile)                                                                                            |
| Note Number      | Truc Voicc                                | 25_99 *1                                                                                                            | 25 - 99 *1                                                                                                          | assignable to each voice                                                                                            |
| Velocity         | Nolc OV Nole   OFF                        | 9n v=18-27 X 9n v=0                                                                                                 | 9b v=1_127                                                                                                          | CH *2 b=Basic CH                                                                                                    |
| After Touch      | Key's Ch'5                                |                                                                                                                     |                                                                                                                     |                                                                                                                     |
| Pitch Bender     | Pitch Bender                              |                                                                                                                     |                                                                                                                     |                                                                                                                     |
| Control Change   |                                           | X                                                                                                                   |                                                                                                                     |                                                                                                                     |
| Prog Change      | Truc                                      |                                                                                                                     |                                                                                                                     |                                                                                                                     |
| System Exclusive | System Exclusive                          |                                                                                                                     |                                                                                                                     |                                                                                                                     |
| System Common    | Song Pos Song scl Tunc                    |                                                                                                                     | SYNC=MIDI SYNC=MIDI                                                                                                 |                                                                                                                     |
| System Real Time | Clock Commands                            |                                                                                                                     | SYNC=MIDI SYNC =MIDI                                                                                                |                                                                                                                     |
| Aux Message      | Local ON/OFF Noles OFF Aclivc Scnse Reset |                                                                                                                     |                                                                                                                     |                                                                                                                     |
| Notes            | Notes                                     | Can be changed by panel operation Transmit channel number of each voice can be changed to to 16 by panel  operation | Can be changed by panel operation Transmit channel number of each voice can be changed to to 16 by panel  operation | Can be changed by panel operation Transmit channel number of each voice can be changed to to 16 by panel  operation |

**Reading it.**

- **Basic channel** 1-16 transmitted and recognised, default and changed, *"memorized (non-volatile)"*.
- **Mode**: transmitted `Mode 3`, recognised `Mode 1` with `OMNI ON/OFF`.
- **Note number** 25-99 in both directions, *"assignable to each voice"*.
- **Velocity**: recognised `9n v=1-127`; transmitted, the note-on velocity field is mangled by OCR
  (`9n v=18-27 X 9n v=0`), so the exact transmitted range is **not legible** - the guide's prose says accent values
  `-3..+3` written in the pattern determine note velocity.
- **After touch** and **pitch bender**: no marks - not implemented in either direction.
- **Control change**: `X` transmitted, recognised column blank - **no CC implementation**, which is why section 4 has
  no table to reproduce.
- **Program change**: the row is present but carries no marks in the scan - so reception is **not documented**
  (the class records `program_change_rx: false` with that reason, rather than claiming it works or that it cannot).
- **System common** (Song Position Pointer, Song Select, Tune): recognised *when `SYNC = MIDI`*.
- **System real time** (clock, start/stop/continue commands): recognised *when `SYNC = MIDI`*.
- **Aux messages**: Local ON/OFF, All Notes Off, Active Sense and Reset are listed; the scan does not preserve their
  marks.
- **Remark printed on the chart**: *"Transmit channel number of each voice can be changed 1 to 16 by panel
  operation"* - and the chart notes the basic channel is memorised non-volatile.



## 6. Global Settings & Key Button Combos

The TR-626 has no menu of "global parameters" in the modern sense: the settings that behave globally are the
**MIDI function** pages, and everything else belongs to a pattern or a track.

| Setting | Where | Range / states |
| :--- | :--- | :--- |
| Reception channel (basic channel) | MIDI function page, Up/Down keys | 1-16, memorised |
| OMNI mode | MIDI function page, Up/Down keys | On / Off |
| Key number per drum voice | MIDI function page + the voice's Main Key | 25-99, RX and TX shared |
| Transmission channel per sound source | MIDI function page + Main Key | 1-16, factory 10 |
| SYNC mode | MIDI function page, Up/Down keys | SYNC OFF / MIDI SYNC / TAPE SYNC |
| Scale and last step | pattern writing | per pattern |
| Shuffle | pattern writing | per pattern; unavailable on triplet-based scales |
| Flam and its interval | step/tap writing | only on SD1/2/3, LT1/2, MT1/2 and HT1/2; interval 0 means no flam |

**Key combos, as the guide prints them.**
- **Factory initialisation:** power the unit on **while holding the Mode key and Pattern Group key A** - this wipes
  the stored rhythms and tracks and returns the shipped values (the guide's own warning before doing it).
- **Read or change a MIDI function:** with the TR-626 **stopped in Track mode**, press **Main Key 15** and then
  **Enter** repeatedly - each press shows the next MIDI function on the display. To change one, hold the key down and
  use **Up/Down**. A new setting is retained in memory even after power-off.
- **Set a voice's key number:** select the MIDI function page, press the **Main Key** of the voice, then Up/Down
  (25-99).
- **Set a voice's transmission channel:** the same page, press the Main Key of the sound source, then Up/Down.
- **Start/stop from a footswitch:** an optional **DP-2** or **BOSS FS-5L** in the rear-panel START/STOP jack.
- **Leaving a sync mode** (the guide's recovery steps): in **TAPE SYNC**, press Start/Stop again; in **MIDI SYNC**,
  press Start/Stop and then the **Down** key.

**Memory protect is on the card, not the machine.** The internal bank is always writable; the **memory card's own
Protect switch** guards banks 2 and 3, and the guide's troubleshooting names it as the cause of "cannot change the
memory banks" and of data that will not land on the card.

## 7. Complete Manual Reference

**Troubleshooting, as the guide lists it** (the scan interleaves the two columns, so this is regrouped by cause;
nothing is added):

- **A drum voice does not sound:** its level is set to 0, the overall volume is at minimum, or the voice is not
  assigned to the Main key you pressed.
- **A voice sounds wrong / level or pitch will not change:** the voice is not properly selected.
- **Cannot enter writing mode, or a pattern will not write:** the memory card's Protect switch is ON while in banks
  2/3; the unit is in Manual Play mode; the unit is in the accent-writing mode of Step writing; or you wrote two
  voices of the **same voice group** into one step (they cannot sound together).
- **No shuffle:** the pattern's scale is set to a triplet or a multiple of one.
- **No flam:** a voice other than SD1/2/3, LT1/2, MT1/2 or HT1/2 is selected, or the flam interval is 0.
- **Tape verification/loading fails:** wrong connections, the tape recorder's output level is wrong, or the recording
  level used when saving was wrong.
- **Tape sync does not work:** connections, TAPE SYNC not selected, or the Start key was not pressed.
- **Memory card does not respond / data will not copy:** the card is not seated, or its Protect switch is on.
- **No MIDI reception:** connections; with **OMNI OFF** the unit's receive channel must equal the transmitter's
  channel (with **OMNI ON** it receives messages sent on other channels too).
- **No MIDI sync:** **MIDI SYNC** is not selected, or the basic channels of the two units differ.
- **Song Select / Song Position Pointer or exclusive messages do not arrive:** the basic channels of transmitter and
  receiver are not the same, or (for exclusive data) a transmission was started before the receiver was ready.
- **The unit leaves writing mode by itself:** the track is empty, or the unit was switched off while in Track Write
  mode.

**Also in the guide:** installation and cleaning notes, the LCD care note, battery backup and replacement procedure,
the pattern-writing and track-writing walk-throughs (copy, chain, block write, delete, insert, last measure,
continue start, block play), the M-128D memory-card operations (bank change, format, copy between banks, protect),
the tape save/verify/load procedure, and the MIDI walk-throughs (sound source, synchronised play as master and as
slave, playing external modules, exclusive block transfer).

**Gaps this file cannot close, named rather than guessed.**
- **Tempo range**: the specification page's "beats per minute" figure has lost its leading digit(s) in the scan.
- **Weight**: printed as "15-3/4 ... 14 oz (including the battery)" - not one legible value.
- **Consumption**: the label is printed with **no value** in the scan.
- **Output level**: no dBu/dBV figure anywhere; the sockets are only called "Out".
- **Simultaneous voice count**: never printed - only the "same voice group cannot sound together" rule.
- **Multi-out jack ORDER**: the body's table and the specification page's list disagree about which tom/hi-hat jack
  sits where, so section 2 records the eight jacks as a set, not as a left-to-right row.
- **Transmitted velocity range**: the implementation chart's note-on velocity cell is mangled (`9n v=18-27`).
- **Program change**: the chart row carries no marks, so reception is recorded as undocumented.
- The "Connections" page is a **drawing**: the jack *types* come from the owner (2026-11-29), not from the text.
- The OCR of this scan is noisy throughout; anything numeric above was taken only where the digits read cleanly.

