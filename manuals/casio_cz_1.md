---
device_id: "casio_cz_1"
manufacturer: "Casio"
model: "CZ-1"
manual_version: "CZ-1 Operation Manual (68-page English/Spanish edition; the scan prints no revision number)"
---

## 1. Architecture & Signal Flow

The CZ-1 is a fully digital synthesizer built on Casio's **PD (phase distortion) sound source**, an LSI that
produces its timbres by distorting the phase of a sine wave rather than by filtering a sawtooth. There is no
resonant filter in the signal path - the brightness of a tone comes from the PD waveform and its DCW envelope.

```
            DCO 1 (waveform, 8-step pitch envelope)
              |
            DCW 1 (8-step wave envelope, key follow 0-9)
              |
            DCA 1 (8-step amp envelope, key follow 0-9) --> LINE 1 LEVEL (01-15)
                                                             |
   LINE SELECT: 1 / 2 / 1+2' / 1+1'  <-----------------------+
   + RING modulation / NOISE modulation                      |
                                                             |
            DCO 2 (waveform, 8-step pitch envelope)          |
              |                                              v
            DCW 2 ... DCA 2 --> LINE 2 LEVEL ---> STEREO CHORUS (per tone ON/OFF, global strength) --> LINE OUT A/B
                                                             ^
            vibrato (WAVE 1-4 / DELAY / RATE / DEPTH), octave, detune, velocity (AMP / WAVE / PITCH)
```

- **Two "lines"** (LINE 1, LINE 2), each with its own DCO, DCW and DCA. `LINE SELECT` decides which line(s)
  sound and how they are combined: `1`, `2`, `1+2'` or `1+1'`.
- **Waveforms:** 33 types per DCO.
- **Envelopes:** DCO (pitch), DCW (wave) and DCA (amp) are all **8-step** envelopes with `RATE` and `LEVEL` per
  step plus `SUSTAIN` and `END` points; DCW and DCA add key follow (`RANGE = 0-9`).
- **Modulation:** vibrato is one of four wave shapes with delay/rate/depth; **ring** and **noise** modulation
  act on LINE 1' or LINE 2'.
- **Velocity** reaches the amp, the wave and the pitch, each with its own 0-15 depth.
- **Detune / octave:** octave `-1 / +0 / +1`; detune as `OCT = 0-3`, `NOTE = 0-11`, `FINE = 0-60`.
- **Voice count depends on how many lines are in use:** `16` notes with 1 DCO, `8` notes with 2 DCO, `4` in
  TONE MIX mode, `1` with SOLO on.
- **Four front-panel modes:** NORMAL (one tone), TONE MIX (two tones layered, with balance and tone-2 pitch),
  KEY SPLIT (two tones split across the keyboard at a settable point) and OPERATION MEMORY (storage of the
  panel state). NORMAL, TONE MIX and KEY SPLIT indicators can only be lit while OPERATION MEMORY is in effect.
- **Memory:** 64 internal tones, 64 preset tones (the internal ROM set), 64 cartridge tones (optional ROM or
  RAM cartridge), 5 COMPARE/RECALL areas, and 64 operation memories.


## 2. Physical I/O & Electrical Specs

Rear panel, in the order of the manual's own connection diagram:

| # | Item | Printed description |
| :--- | :--- | :--- |
| (1) | Power switch | Switches power ON and OFF. |
| (2) | AC power terminal | For connection of the accessory AC power cord. |
| (3) | Cartridge slot | For loading of ROM cartridge or RAM cartridge, both optional. |
| (4) | PROTECT switch | Protects internal tone data and operation memory data from inadvertent erasure. |
| (5) | SUSTAIN | For connection of the optional sustain pedal (SP-1). |
| (6) | FOOT VOLUME | For connection of the optional foot volume pedal (VP-2). |
| (7) | LINE OUT jack (R/L) | Stereo output when a plug is used in each jack; a single jack provides monaural output (A and B mixed). |
| (8) | PHONES jack | For optional headphones (CP-2). Output to the speakers is cut when headphones are connected. |

- **There is no MIDI row in the diagram's numbered list**, but the same page draws the three sockets labelled
  `THRU`, `OUT`, `IN`, and the specification page lists `MIDI terminal (IN, OUT, THRU)`.
- **The unit has no built-in speaker**, so headphones or an amplifier/speaker system is required to hear it.
- **Line-out terminal naming:** the specification page lists `Line out terminal (A/A + B, B)` and the stereo
  table uses the same two terminal names, while the connection diagram calls the pair `LINE OUT jack (R/L)`.
  The manual never states which terminal is left and which is right.
- **Monaural use:** with one plug in either line-out jack the output is `A + B` mixed.
- **No connector type is printed for any jack** - not the line outs, the phones jack, the two pedal jacks, nor
  the mains inlet. The diagram draws ordinary phone jacks and a detachable "Accessory power cord".
- **The two line-out jacks are not a plain left/right pair.** A *stereo output* table in the manual assigns the
  layers to the `A/A+B` and `B` jacks for every switch combination: only in NORMAL mode do both jacks carry the
  same tone; in TONE MIX the two tones and in KEY SPLIT the UPPER/LOWER layers are distributed across the two
  jacks, and switching a layer off changes what each jack carries. The table's individual cells are **not
  transcribed here** (the scan renders them poorly); read the printed table before treating the pair as a
  stereo image. A monaural plug in either jack returns the `A + B` mix, so a single-cable patch is unaffected.

### Specification page (verbatim)

| Item | Value |
| :--- | :--- |
| Model | Digital synthesizer CZ-1 |
| Keyboard | 61 keys, 5 octaves |
| Touch response | Initial touch / after touch |
| Sound source | PD (phase distortion) system |
| Tones | 16 (1 DCO), 8 (2 DCO), 4 (TONE MIX), 1 (SOLO) |
| Modes | NORMAL / TONE MIX / KEY SPLIT / OPERATION MEMORY |
| Programmer | 64 tones (internal), 64 tones (preset), 64 tones (cartridge), 5 tones (compare/recall), 64 operations (NORMAL / TONE MIX / KEY SPLIT), WRITE, EXCHANGE |
| Tone mix | TONE 1 (LEVEL = 01-15), TONE 2 (LEVEL = 01-15) |
| Key split | Split point (01-60), LOWER (LEVEL = 01-15), UPPER (LEVEL = 01-15) |
| Data entry | Value, CURSOR (NO / YES), envelope point (SUSTAIN, END), PAGE DOWN / UP |
| LCD | Dot matrix (32 characters) |
| Data SAVE/LOAD | Cartridge SAVE/LOAD, MIDI SAVE/LOAD |
| Other | Solo ON/OFF |
| Rear panel | Line out terminal (A/A + B, B), headphone terminal (stereo), sustain terminal, foot volume terminal, MIDI terminal (IN, OUT, THRU), protect switch (ON/OFF), cartridge slot, power supply terminal |
| Power supply | 100 V, 120 V, 220 V, 240 V AC (voltage selector) |
| Memory back up | Built-in lithium battery (life: approx. 5 years) |
| Power consumption | 30 W |
| Dimensions | 1025 (W) x 341 (D) x 127 (H) mm (40 3/8" x 13 7/16" x 5") |
| Weight | 13 kg (28.7 lbs.) |
| Accessories | AC power cord, plug and cord set, dust cover |

A warning on the same page notes that **changing the voltage selector may require a different line cord**.

Parameter ranges from the specification page: waveform `33 types`; pitch/wave/amp envelopes `STEP = 1-8`,
`RATE = 00-99`, `LEVEL = 00-99`, `SUSTAIN`, `END`; key follow `RANGE = 0-9`; line volume `LEVEL = 01-15`;
velocity `AMP = 00-15`, `WAVE = 00-15`, `PITCH = 00-15`; vibrato `WAVE = 1-4`, `DELAY = 0-99`, `RATE = 0-99`,
`DEPTH = 0-99`; octave `RANGE = -1, +0, +1`; detune `(+/-) OCT = 0-3, NOTE = 0-11, FINE = 0-60`;
portamento `SWEEP = 0,1`, `TIME = 00-99`; glide `NOTE = -24 to +24`, `TIME = 00-99`; bend range `00-12`;
modulation wheel depth `00-99`; modulation after-touch depth `00-99`; amp after-touch range `00-15`;
octave shift in KEY SPLIT `LOWER = 0 to +2`, `UPPER = -2 to 0`; master tune `+/-100 cents`;
key transpose `G to F#`.

## 3. Sync, Clock & MIDI Routing Rules

- **The CZ-1 has no MIDI clock at all.** The standard-communication table (§5) has no clock or transport row,
  the specification page lists no clock setting, and no tempo-related parameter exists. It can neither follow
  nor drive a rig's timebase. Its sequencer-free design is the reason: nothing on the instrument is timed.
- **`MIDI ON/OFF` is a master gate.** The key is lit and MIDI ON is in effect when the power is switched on;
  with it OFF "MIDI message communications are impossible" - notes, controllers, program change and SysEx all
  stop, so a rig that hears nothing from the CZ-1 may simply have this key unlit.
- **`MIDI THRU` is a hardware pass-through**: it "transmits without modification data received via MIDI IN".
  It is not a soft-thru and it is not merged with the CZ-1's own output, so the unit can sit in a chain
  without injecting its own data into the forwarded stream.
- **Two receive architectures, one at a time:**
  - **POLY mode** - one send channel (`KBCH`, 1-16) and one receive channel (`CH`, 1-16); the whole keyboard
    answers `CH`. This is the default after SYSTEM INITIALIZE (`KBCH=01`, `CH=01`).
  - **MULTI CHANNEL mode** - a *basic channel* plus up to **eight tone channels**. Each tone channel answers
    its own channel (01-16, need not be sequential), with its own `POLY` (0-8) and `LEVEL` (01-15). "The total
    must be 8-note polyphonic or less", and cartridge tone numbers cannot be specified in this mode.
- **What the basic channel controls.** Some messages are accepted only on the basic channel and apply to all
  channels at once: modulation wheel, portamento time, portamento ON/OFF, pitch-wheel change, sustain pedal
  ON/OFF, local off, main volume, portamento change. `PITCH BENDER` and `MODULATION WHEEL` are valid only on
  the tone channel that is the basic channel.
- **AFTER TOUCH is not communicated in MULTI CHANNEL mode** (the manual's own footnote). In POLY mode it is
  sent and received.
- **SOLO switches on automatically** when a tone channel is given `POLY = 1`, so that channel is monophonic.
- **Program change** (`TONE NUMBER DATA`) is sent and received in every mode but is gated by `PRG = ENA/DIS`.
  In MULTI CHANNEL mode it selects tones per channel.
- **System exclusive** carries tone data (one tone at a time via the request messages) and operation memory
  data, gated by `TONE DATA = ENA/DIS`. A full 64-tone + 64-operation transfer takes about 32 s over one MIDI
  cord and about 15 s when two cords are used. `RECEIVE REQUEST 3` messages "cannot be communicated in the
  MULTI CHANNEL mode".
- **LOCAL CONTROL OFF is receive-only** - the CZ-1 accepts it, it never sends it. Note that the CZ-1 has no
  documented local on/off display of its own, so this arrives as a MIDI message only.

## 4. MIDI CC & NRPN Reference Table

**The manual publishes no CC and no NRPN table.** The CZ-1 predates the controller-number assignments: §5-1 of
the manual is a *message-name* chart (KEY INTERVAL, MODULATION WHEEL DATA, PORTAMENTO TIME, ...), and no
parameter in §1-8 to §1-14 is addressable by controller number. There is therefore nothing to transcribe here,
and a rig must not assume a CC will reach a CZ-1 parameter.

The only controllers the implementation chart names:

| Message (as printed in §5-1) | CC number printed | Direction |
| :--- | :--- | :--- |
| MODULATION WHEEL DATA | none | send and receive |
| SUSTAIN PEDAL ON/OFF | none | send and receive |
| MASTER VOLUME DATA | none | receive only |
| PORTAMENTO TIME | none | receive only |
| PORTAMENTO ON/OFF | none | send and receive |
| PITCH BEND DATA | none (pitch bend, not a CC) | send and receive |
| LOCAL CONTROL OFF | none | receive only |
| MONO MODE / POLY MODE | none | receive only |
| AFTER TOUCH DATA | channel pressure, not a CC | send and receive (POLY mode only) |

NRPN: none printed. SysEx parameter messages exist (§5) but their numbers are not transcribed - see the note
in §5.

## 5. MIDI Implementation Matrix

The manual's §5-1 "(1) STANDARD COMMUNICATION DATA" chart, transcribed cell by cell (a circle means
"communication possible"; a dash means the column prints nothing). All eight columns were read from the page
image at 400 dpi because the OCR of the 69-page pass lost the tick marks.

| MESSAGE | NORMAL SEND | NORMAL RECEIVE | TONE MIX SEND | TONE MIX RECEIVE | KEY SPLIT SEND | KEY SPLIT RECEIVE | OPERATION MEMORY SEND | OPERATION MEMORY RECEIVE |
| :--- | :---: | :---: | :---: | :---: | :---: | :---: | :---: | :---: |
| KEY INTERVAL, ON/OFF, VELOCITY DATA | o | o | o | o | o | o | o | o |
| AFTER TOUCH DATA | o | o | o | o | o | o | o | o |
| MODULATION WHEEL DATA | o | o | o | o | o | o | o | o |
| PORTAMENTO TIME | - | o | - | o | - | o | - | o |
| PORTAMENTO ON/OFF | o | o | o | o | o | o | o | o |
| SUSTAIN PEDAL ON/OFF | o | o | o | o | o | o | o | o |
| TONE NUMBER DATA (PROGRAM CHANGE) | o | o | o | o | o | o | o | o |
| PITCH BEND DATA | o | o | o | o | o | o | o | o |
| LOCAL CONTROL OFF | - | o | - | o | - | o | - | o |
| MASTER VOLUME DATA | - | o | - | o | - | o | - | o |
| MONO MODE | - | o | - | o | - | o | - | o |
| POLY MODE | - | o | - | o | - | o | - | o |
| END OF SYSTEM EXCLUSIVE | o | o | o | o | o | o | o | o |

Footnote printed under the chart: **"AFTER TOUCH data is not communicated in the MULTI CHANNEL mode outlined
after."**

There is **no clock, song position, song select, active sensing or CC row** in the chart - the CZ-1 implements
none of them.

### (2) System exclusive matrix

A second chart on the following page repeats the same eight mode columns for the SysEx-only messages. Its row
labels, read from the page image, are:

`(1) SEND REQUEST`, `(2) RECEIVE REQUEST 1`, `(3) SEND REQUEST 2`, `(4) RECEIVE REQUEST 2`, `(5) SEND REQUEST 3`,
`(6) RECEIVE REQUEST 3`, `(9) GLIDE NOTE`, `(10) MODULATION WHEEL DEPTH`, ... `(24) PORTAMENTO SWEEP`,
`(25) MODULATION ON/OFF`, `CARTRIDGE ON/OFF`, `PAGE ...`, `MULTI CHANNEL MODE ON/OFF`.

**Limitation of this transcription:** the tick marks in this second chart are light pencil-style circles in the
scan and only some of them survived OCR, so the grid is *not* transcribed cell by cell - a half-read matrix
would be worse than none. What each request does is described in §7, and the modes column order is identical
to the table above (NORMAL, TONE MIX, KEY SPLIT, OPERATION MEMORY x SEND/RECEIVE).

## 6. Global Settings & Key Button Combos

- **SYSTEM INITIALIZE:** with the power **OFF**, hold `INITIALIZE` and switch the power ON -> the display reads
  `SYSTEM ALL`; press `YES` while still holding `INITIALIZE` -> `SYSTEM INITIALIZED`. This rewrites *all*
  internal memory (tones and operation data) and nothing can undo it.
- **PROTECT switch:** "Always leave the PROTECT switch in the ON setting except during WRITE, EXCHANGE, SAVE
  and LOAD operations." With it ON, WRITE is impossible and loading from a RAM cartridge cannot alter internal
  memory.
- **MIDI display pages** (press `MIDI` in NORMAL mode, then `PAGE UP`/`PAGE DOWN`):
  - `POLY` page - `KBCH` (send channel), `CH` (receive channel), `PRG = ENA/DIS`.
  - `MULTI` page - `CH` (basic channel), `PRG = ENA/DIS`; moving the cursor to `POLY` and pressing `VALUE`
    switches the unit into MULTI CHANNEL mode (the `MIDI` indicator goes out).
  - `CHECK CHANNEL` page - `POLY` (0-8) and `LEVEL` (01-15) for the tone channel under the cursor.
  - `SYSTEM EXCLUSIVE TONE DATA = ENA/DIS` page - gates all tone and operation-memory communication.
- **TABLE 1 - INITIALIZED DATA** (the state SYSTEM INITIALIZE writes):

| Initialized data | Value |
| :--- | :--- |
| 64 internal tones | Same as 64 preset tones |
| Operation data | Same as 64 factory preset operations |
| MASTER TUNE | A = 442 Hz |
| KEY TRANSPOSE | KEY = C |
| PORTAMENTO | SWEEP = 0, TIME = 30 |
| GLIDE | NOTE = 02, TIME = 30 |
| BEND RANGE | RANGE = 03 |
| MOD. WHEEL DEPTH | DEPTH = 50 |
| MOD. AFTER TOUCH DEPTH | DEPTH = 50 |
| AMP. AFTER TOUCH RANGE | RANGE = 00 |
| TONE MIX mode | TONE 1: Internal A-1, LEVEL = 15; TONE 2: Internal A-1, LEVEL = 15 |
| KEY SPLIT mode | LOWER: Internal A-1, LEVEL = 15; UPPER: Internal A-1, LEVEL = 15 |
| 5 COMPARE/RECALL areas | All internal (preset) A-1 |
| CHORUS ON/OFF | All ON |
| TONE 2 PITCH | (+/-) OCT = 0, NOTE = 00, FINE = 00 |
| SUS. PEDAL ENA/DIS | LOWER = ENA, UPPER = ENA |
| OCT. SHIFT | LOWER = +0, UPPER = +0 |
| MIDI | POLY: KBCH = 01, CH = 01; MULTI: CH1-8 (each POLY = 1, LEVEL = 15) |

- **Front-panel keys that change global behaviour:** `MIDI ON/OFF` (master MIDI gate), `MASTER TUNE`
  (+/- 100 cents around A4 = 442 Hz), `KEY TRANSPOSE` (semitone steps, G to F#), `MODULATION ON/OFF` (gates the
  wheel and after-touch modulation), `SOLO ON/OFF` (monophonic play), `PORTAMENTO ON/OFF`, `GLIDE ON/OFF`,
  `VOLUME` (master), `STEREO CHORUS` (chorus strength knob).
- **Portamento and glide cannot be in effect at the same time.** With `SOLO` on, portamento applies only to
  legato play.
- **PAGE UP/DOWN** scrolls the LCD between the parameter pages of whatever section is selected; the manual
  prints a table of those pages on the "PAGE keys" panel description.

## 7. Complete Manual Reference

### 7.1 Tones and memory

- **Four tone banks of 64:** 64 *internal* (writable), 64 *preset* (in the internal ROM; recall them by
  holding `INITIALIZE` and pressing a `MEMORY BANK` + `MEMORY NO.` key, which loads the preset into a
  COMPARE/RECALL area instead of overwriting the internal tone), and 64 *cartridge* tones from an optional ROM
  or RAM cartridge with `CARTRIDGE` lit.
- **COMPARE/RECALL** keeps the unedited tone beside the edited one: 5 areas in total (2 in NORMAL mode, 2 in
  TONE MIX, 2 in KEY SPLIT - the manual prints the count as five). The indicator lights when the working copy
  differs; pressing the key again recalls the original.
- **WRITE** stores the working tone to an internal location or a RAM cartridge, and stores the panel state to
  an operation memory. `PROTECT = ON` makes WRITE impossible.
- **EXCHANGE** swaps the bank/number of two tones (128 internal and cartridge tones), and the same key
  exchanges operation memories.
- **RAM cartridge (RA-6) or ROM cartridge** load into the cartridge slot. `SAVE` writes 64 internal tones or 64
  operation memories to the cartridge, `LOAD` reads them back; a LOAD overwrites all 64 on the cartridge side,
  and the PROTECT switch guards the internal side.

### 7.2 Sound creation, per parameter section

- **DCO (pitch) envelope:** 8 steps with `RATE`/`LEVEL`, plus `SUSTAIN` and `END` points set with the `ENV
  POINT` keys. `OCTAVE` shifts a line in octaves; `DETUNE` offsets LINE 1' against LINE 1 or LINE 2' against
  LINE 2 by `OCT`/`NOTE`/`FINE`.
- **DCW (wave) envelope:** same 8-step shape; `DCW KEY FOLLOW` pulls the waveform toward a sine at the top of
  the keyboard, and the envelope shortens with `DCA KEY FOLLOW`.
- **DCA (amp) envelope:** same 8-step shape plus `KEY FOLLOW`; `LEVEL` sets the line's overall volume (01-15).
- **VELOCITY** has three separate depths (`AMP`, `WAVE`, `PITCH`, each 00-15) per line.
- **VIBRATO:** `WAVE` (1-4), `DELAY`, `RATE`, `DEPTH`.
- **LINE SELECT** cycles `1` -> `2` -> `1+2'` -> `1+1'`; **RING** and **NOISE** modulation apply to LINE 1' or
  LINE 2'.
- **NAME** gives a tone up to 16 characters; **PARAMETER COPY** copies waveform/envelope data between LINE 1 and
  LINE 2 one parameter at a time; **INITIALIZE** (held while pressing a parameter key) resets that one value.

### 7.3 Effects and overall control (NORMAL mode)

- **PORTAMENTO:** `SWEEP = 0` gives a fixed time, `SWEEP = 1` a time proportional to the interval; `TIME`
  00-99. Portamento and glide are mutually exclusive.
- **GLIDE:** `NOTE` is the offset from standard pitch in semitones (-24 to +24), `TIME` 00-99.
- **PITCH BEND:** the wheel's range is `BEND RANGE` 00-12 semitones.
- **MODULATION WHEEL / AFTER TOUCH:** `MOD WHEEL DEPTH` and `MOD AFTER TOUCH DEPTH` (00-99) set vibrato depth;
  `AMP AFTER TOUCH RANGE` (00-15) sets how much after-touch controls volume (`RANGE = 00` = no change,
  `RANGE = 15` = maximum difference). Only `DEPTH` of the four vibrato parameters is affected by the wheel or
  after-touch.
- **CHORUS:** `CHORUS ON/OFF` is per tone (NORMAL) or per layer (TONE MIX, KEY SPLIT); the `STEREO CHORUS`
  knob sets the strength for everything that has chorus on.
- **MASTER TUNE** (+/- 100 cents, 1.7 cents per VALUE press) and **KEY TRANSPOSE** (G to F#) act on the whole
  instrument.

### 7.4 TONE MIX mode

Two tones layered: `TONE 1` and `TONE 2` recall, their `LEVEL` (01-15) balance, `TONE 2 PITCH` (`(+/-)`, `OCT`
0-3, `NOTE` 00-11, `FINE` 00-60) to detune or transpose the second layer, and `CHORUS ON/OFF` per tone. The
result can be written to an operation memory. Note the voice count: 4 notes in TONE MIX.

### 7.5 KEY SPLIT mode

Two tones split across the keyboard: `SPLIT POINT` 01-60, `LOWER` and `UPPER` tone plus `LEVEL` (01-15),
`SUS. PEDAL ENA/DIS` independently per side, `OCT. SHIFT` (`LOWER` 0 to +2, `UPPER` -2 to 0) and `CHORUS
ON/OFF` per side. Writable to an operation memory.

### 7.6 OPERATION MEMORY mode

64 operation memories store the panel state made in NORMAL, TONE MIX and KEY SPLIT modes - that is how a
"setup" survives power-off on this instrument. Recall addresses them by bank/number; `WRITE` stores, `EXCHANGE`
swaps two, `SAVE`/`LOAD` move all 64 to and from a RAM cartridge. Operation data can also be sent over MIDI
(SysEx), which is the `SEND REQUEST 3` / `RECEIVE REQUEST 3` pair in §5.

### 7.7 Tone and operation data over MIDI

- **One tone:** `SEND REQUEST` makes the receiving CZ-1 transmit the tone at a given number; `RECEIVE REQUEST`
  has it store an incoming tone at a given number. Requests 2 are the master/slave pair used when one CZ-1
  drives another, and requests 3 carry operation memory instead of tone memory. Requests 3 are unavailable in
  MULTI CHANNEL mode, and cartridge tone numbers cannot be addressed in MULTI CHANNEL mode either.
- **Bulk:** the keyboard-level `SAVE`/`LOAD` operation sends all 64 tones plus all 64 operations, about 32 s
  over one cord / 15 s over two. Both ends must have `TONE DATA = ENA` and the MIDI key lit; the receiving
  unit's PROTECT switch must be ON afterwards.
- **Cross-model:** the CZ-1 exchanges tone data with a CZ-5000/CZ-3000 (32 CZ-1 tones E1-H8 into CZ-5000
  memory banks) and with a CZ-1000/CZ-101 (16 CZ-1 tones G1-H8 into the CZ-1000/101 internal bank, and 32
  CZ-1000/101 tones - 16 preset + 16 internal - back into the CZ-1; the same tones are loaded to AB and CD,
  EF and GH of the CZ-1).

### 7.8 Care, memory and power notes

- The internal memory is held by a **lithium battery with a life of about 5 years**; when it weakens, memory
  contents "may be altered or lost entirely", and the battery must be replaced by an authorized service
  person. A CZ-1 that forgets its tones is a battery symptom, not a MIDI fault.
- The manual warns against heat, humidity, impacts, liquids and solvent cleaners, and against any
  modification of the unit.
- The voltage selector means the correct line cord matters: "changing the voltage selector may require the use
  of a different line cord".
