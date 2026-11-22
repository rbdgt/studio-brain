---
device_id: "yamaha_sy_tg"
manufacturer: "Yamaha"
model: "SY77 / TG77"
manual_version: "SY77 Operating Manual; TG77 Operating Manual"
---

## 1. Architecture & Signal Flow

The SY77 and TG77 share Yamaha's **RCM hybrid synthesis**: an AFM (FM) engine and
an AWM2 sample engine. The SY77 adds a 61-note keyboard and an internal sequencer;
the TG77 is the rack tone generator. Both are **16-part multitimbral** with four DSP
effect units and voice-programmable pan/output routing.

## 2. Physical I/O & Electrical Specs

Common:

- **OUTPUT 1** (L/MONO, R) and **OUTPUT 2** (L, R) stereo pairs. If Output 2 is not
  plugged in, Output 1 carries both groups; L/MONO alone carries both channels.
- **MIDI IN, OUT, THRU** on 5-pin DIN; THRU re-transmits MIDI IN unchanged.
- **PHONES** stereo headphone jack.

SY77 (keyboard):

- **61-note keyboard**, key velocity and channel aftertouch.
- Rear jacks: **BREATH**, **FOOT VOLUME**, **FOOT CONTROLLER**, **SUSTAIN**,
  **FOOT SWITCH** (optional Yamaha FC/BC controllers). The scan does not print the
  jack type; 1/4-inch pedals are the physical family but are flagged in quirks.
- **Power:** 220-240 V (Europe), **28 W**, internal supply. 1046 x 407 x 119 mm,
  **17 kg**. 3.5" floppy drive and synthesizer/waveform card slots.

TG77 (rack):

- **OUTPUT 1** (L/MONO, R), **OUTPUT 2** (L, R) and **INDIVIDUAL OUTPUTS 1-8**;
  an individual output carries the un-panned, un-processed voice and cannot be
  combined with the stereo outputs at the same time.
- No keyboard. **Power cable** input; the supplied scan does not print voltage,
  consumption, dimensions or weight.

## 3. Sync, Clock & MIDI Routing Rules

- 16-part multitimbral operation; each part/channel can use a different voice.
- MIDI THRU forwards everything received at MIDI IN; there is no merge.
- The SY77 has an internal sequencer (16 tracks, 99 patterns, 16,000 notes).
- **SY77:** the implementation chart supports **MIDI clock and Commands**
  (transmitted and recognized) and Song Position. It is the sequencer's timebase.
- **TG77:** the implementation chart has **Clock X and Commands X** — it does not
  support MIDI clock.

## 4. MIDI CC & NRPN Reference Table

The TG77 chart (dated 07-MAY-1990, Version 1.0) recognizes these controllers; it
does **not** transmit them:

| CC# | Function |
| :---: | :--- |
| 1 | Modulation wheel |
| 2 | Breath control |
| 4 | Foot control |
| 6 | Data entry |
| 7 | Volume |
| 64 | Sustain |
| 65 | Portamento |
| 96 | Data entry +1 |
| 97 | Data entry -1 |
| 0-6, 8-120 | Assignable |

The SY77 chart (dated 25-NOV-1989, Version 1.0) shows **controllers 0-120
transmitted and recognized**; assignments are per voice. It publishes no fixed
per-CC map either.

Controllers are otherwise assigned per voice. The TG77 manual notes that SY77 voices
may expect the **MODULATION 2 wheel on CC13** by default, so a controller sending
that voice must be set to CC13. No NRPN map is documented.

## 5. MIDI Implementation Matrix

TG77 chart (07-MAY-1990, Version 1.0):

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | - | 1-16 | Memorized. |
| Mode | - | 1,2,3,4 | Memorized; mode messages not recognized. |
| Note number | - | 0-127 (true voice 1-127) | |
| Velocity | - | Note on 1-127 | Note off not recognized. |
| Aftertouch | - | Channel | Key aftertouch not recognized. |
| Pitch bend | - | 0-12 semitones | 7-bit resolution. |
| Control change | - | Yes | See table. |
| Program change | - | 0-127 | Voice 0-63 / multi 0-15 if PC switch is not off. |
| System Exclusive | Yes | Yes | Voice/multi data. |
| Clock / Commands | - | - | Not supported. |
| Song position / song select / tune | - | - | Not supported. |
| Active Sense | Yes | Yes | Local ON/OFF, All Notes Off and Reset are not recognized. |

The SY77 chart (25-NOV-1989, Version 1.0):

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | 1-16 | 1-16 | Memorized. |
| Mode | - | - | Mode messages not recognized. |
| Note number | 0-127 | 0-127 | |
| Velocity | Note on/off | Note on 1-127 | |
| Aftertouch | Channel | Channel | Key aftertouch not recognized. |
| Pitch bend | Yes | Yes | |
| Control change | 0-120 | 0-120 | Voice-programmable. |
| Program change | 0-127 | 0-127 | True voice 0-127. |
| System Exclusive | Yes | Yes | Song/voice data. |
| Song position | Yes | Yes | |
| Song select / tune | - | - | |
| Clock / Commands | Yes | Yes | SY77 sequencer timebase. |
| Local / All Notes Off | - | - | Not supported. |
| Active Sense | Yes | - | Transmitted only. |

The TG77's own chart is different and is listed above; do not apply the SY77 clock
or CC rows to the TG77.

## 6. Global Settings & Key Button Combos

- SY77: five modes (Voice, Multi, Edit, Utility, Sequencer); Utility sets master
  tuning, velocity, controllers, MIDI channel and program change.
- TG77: Voice, Multi and Utility modes; Utility sets the same global MIDI options.
- Both use the same voice/multi data model; SY77 voices that rely on the MODULATION 2
  wheel may need CC13 remapping when played from a TG77 or another controller.

## 7. Complete Manual Reference

Sources: `pdfs_to_process/Yamaha-Sy-77-Operating-Manual.pdf` (rear panel pp. 34-35,
specifications p260), `TG77E1_1.PDF` (rear panel pp. 32-33, individual outputs
pp. 26-27), `tg77_Operating_manual.pdf` (specification page PDF 203 / printed 193),
`TG77E2.PDF` (MIDI Data Format, 19 pp, chart p18, dated 07-MAY-1990 Version 1.0)
and `sy77_midi_impl.pdf` (SY77 MIDI Data Format, chart p20, dated 25-NOV-1989
Version 1.0). TG77 specifications: 28 W, 120 V US/Canada or 220-240 V general,
3U 480 x 132 x 390 mm, 8 kg, output levels +5 dBm individual/headphone and -1 dBm
stereo. The SY77 breath/pedal jacks are 1/4-inch, confirmed by the owner.
