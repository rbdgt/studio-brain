---
device_id: "akai_mpc_one_g2"
manufacturer: "Akai Professional"
model: "MPC One G2"
manual_version: "3.9 (user guide) + 3.10.1 release notes"
---

# Akai MPC One G2 - normalized manual

Source: `manuals/raw/MPC Standalone OS - User Guide - v3.9.md`. The guide covers
every MPC 3 model; **only the MPC One G2 chapters are carried here** (rear panel,
technical specification table, and the OS sections that apply to the G2). Firmware
notes above 3.9 come from `manuals/raw/MPC_fw_notes.txt` (3.9.1, 3.10, 3.10.1).
Anything the guide does not state is marked as not documented - nothing is inferred.

## 1. Architecture & Signal Flow

The MPC One G2 is a **standalone sampler, drum machine, sequencer and CV/Gate
sequencer** running the MPC 3 operating system (MPC2 projects import through a
conversion dialog and do not behave identically - see section 7).

```
INPUTS 1-2 (1/4" TRS) ---------+
USB-C (computer: audio + MIDI) -+--> sampler / audio tracks / recorder
USB-A (host: MIDI, audio I/F, storage) -+
                                        |
tracks (project content, up to 128):    |
  AUDIO | DRUM | KEYGROUP | PLUGIN | MIDI | CV
                                        |
                                        v
                              internal mixer, effects, master
                                        |
        +-------------------------------+------------------+
        v                               v                  v
   MAIN OUT L/R                    HEADPHONES        USB audio (device)
                                                     (8 or 24 ch, G2 only)

MIDI IN / MIDI OUT (5-pin DIN, NO THRU)  <--> sequencer + tracks
CV/GATE OUTS 1-4 (3.5 mm TRS, 8 outputs) <--> CV tracks (Melodic or Drum)
```

- **Six track types** exist in one project: Audio, Drum, Keygroup, Plugin, MIDI,
  CV. A project holds **up to 128 tracks**; a keygroup track holds up to 128
  keygroups of up to eight samples each.
- **Tracks, sequences, clips, programs, samples and effects are project content.**
  The track count, the chosen track types and every per-track value belong to the
  project, not to a rig (ARCHITECTURE §11).
- A **MIDI track** sends its events to an external device and carries MIDI Input
  Port, MIDI Input Channel, MIDI Output Port, MIDI Output Channel, MIDI Send
  (track-to-track routing), MIDI Monitor (Off / In / Auto / Merge), an optional
  Program Change (1-127) plus Bank MSB/LSB, Transpose and a MIDI CC filter.
- A **CV track** is either *Melodic* (CV Port, Gate Port, Mod Wheel Port, Velocity
  Port, Note Priority: Note/Last) or *Drum* (each pad assigned a CV Port and a
  Data Type). The Pro Pack add-on adds an advanced CV playground (routing,
  Env 1-4, LFO 1-4, Stepper, Utilities, Matrix).
- **USB-A is a host port** in standalone mode: USB flash drives, class-compliant
  MIDI controllers and supported class-compliant audio interfaces. **USB-C is the
  device/computer link** (audio + MIDI, Controller Mode). Both can be active.
- **There is no MIDI THRU jack.** Incoming MIDI cannot be forwarded to another
  device: the MPC is never a link in a MIDI chain.

## 2. Physical I/O & Electrical Specs

### Connectors (One G2)

| Port | Direction | Signal | Connector | Level / notes |
| :--- | :--- | :--- | :--- | :--- |
| MAIN OUT L / R | out | audio | 2 x `trs_1_4`, balanced | Max output **+9 dBu**, output impedance **100 Ω**; no nominal level printed. |
| INPUT 1 / 2 | in | audio | 2 x `trs_1_4`, balanced | Max input **+16 dBu**, sensitivity **-13.5 dBu**, gain range **29.5 dB**. Rec Vol knob sets the input level. |
| HEADPHONES | out | audio | `trs_3_5` (1/8" stereo) | Level not stated for the One G2. |
| MIDI IN | in | midi | `din_5` | 5-pin DIN current loop. |
| MIDI OUT | out | midi | `din_5` | 5-pin DIN current loop. **No MIDI THRU jack.** |
| CV/GATE OUT 1-4 | out | cv / gate | 4 x `ts_3_5` (3.5 mm TRS jack) | One signal per jack with a TS cable; a **TRS-to-dual-mono-TS breakout** (e.g. Hosa YMM-261) gives **two per jack = 8 outputs total**. **Voltage span/scale is not stated anywhere in the guide.** |
| USB-A | bidir | usb_data | `usb_a` | **Host port** (standalone): flash drive, class-compliant MIDI controller, supported class-compliant audio interface. |
| USB-C | bidir | usb_data | `usb_c` | **Device port**: MIDI + audio to a computer / Controller Mode. One G2 needs MPC 3.9 or greater on the desktop side. |
| SD card slot | bidir | - | - | SD / SDHC / SDXC (front panel). Not a connector type modelled by the schema. |
| DC IN | in | power | `barrel_dc` | **12 V, 3 A, centre-positive** (included adapter). Barrel dimensions are not printed. |

### Digital audio

- ADCs and DACs: **24-bit at 44.1, 48 or 96 kHz**; internal DSP **32-bit float**.
- Line in: frequency response 20 Hz - 20 kHz (+0/-0.8 dB), dynamic range 113 dB
  (A-weighted), SNR 111 dB (1 kHz, +4 dBu), THD+N 0.002%.
- Line out: dynamic range 113 dB, THD+N 0.003% (1 kHz, -1 dBFS).
- **A class-compliant USB audio interface must run at 44.1 kHz with a 128-sample
  buffer** (Preferences > Audio Device). The buffer, latency compensation and
  sample rate become adjustable only with the 3.10.1 *Advanced Audio Settings*
  enhancement, "where supported by the audio hardware".

### Power

- Included adapter: **12 V / 3 A, centre-positive**. No battery, no USB bus power
  (USB-C is a device port). Power switch and adapter restraint on the rear panel.

### Mechanical

- **272 x 272 x 53 mm**, **2.1 kg**.
- 16 velocity- and pressure-sensitive RGB pads (8 banks A-H), 4 touch-sensitive
  Q-Link knobs, 1 data encoder, 31 function buttons, 7" full-colour touchscreen.
- CPU: G2 eight-core, 4 GB RAM, 64 GB internal storage. Wi-Fi 802.11a/b/g/n/ac
  (2.4/5 GHz), Bluetooth 5 (HID). **No Ethernet jack** is listed for the One G2.

## 3. Sync, Clock & MIDI Routing Rules

### Clock and sync (Preferences > MIDI / Sync)

| Field | Documented values | Notes |
| :--- | :--- | :--- |
| **Receive** | `Off`, `MIDI Clock`, `MIDI Time Code (MTC)`, `Ableton Link` | The same setting appears as the **Sync** field in the toolbar. |
| **Send** | `Off`, `MIDI Clock`, `MIDI Time Code (MTC)` | Selects what the MPC transmits as master. |
| **Ableton Start/Stop Sync** | on / off | Shares start/stop commands between Ableton Link devices. |
| **Receive MMC** | on / off | MIDI Machine Control receive. |
| **Send MMC** | on / off | MIDI Machine Control send. |
| **MTC Frame Rate** | not enumerated | "In most cases, you should select 25." |
| **Start Time** | hours:minutes:seconds:frames | Sent when Send is anything other than Off. |
| **Filter 'All Notes Off' CC** | on / off | When on, MIDI panics from other devices are ignored. |
| **Program Change** | `Sequence` or `Track` | What an incoming program change selects. |

- **Audio recording is disabled while receiving MIDI Clock.** The guide states:
  "Use MIDI Time Code to record audio while receiving MIDI sync." A slaved MPC
  therefore records from its inputs only under MTC (or when not slaved).
- The guide prints **no factory default** for Receive, Send or any other
  MIDI / Sync field.

### MIDI ports (Preferences > MIDI / Sync)

- **Input Ports** list: per port, `Global` (data always goes to the current
  track), `Control` (data goes to MIDI Learn) and `Track` (port appears as a
  track MIDI input). Double-tapping the keyboard icon renames a port; the reset
  arrow restores the port settings.
- **Output Ports** list: per port, `Sync` (sends sync according to *Send*) and
  `Track` (port appears as a track MIDI output).
- **Enable MIDI Ports When Discovered**: when on, a newly attached device has its
  `Track` option enabled automatically, so it can be picked as an input/output.
- **MIDI Control Mode Output**: which port the hardware controls send on when
  MIDI Control Mode is active.
- Track-level MIDI routing (MIDI and CV tracks): Input Port (`All Ports` or one
  port), Input Channel (`Any` or 1-16), Output Port, Output Channel (MIDI tracks),
  MIDI Send (route the track's data to another track), MIDI Monitor Off/In/Auto/Merge.

### USB and network

- **USB-A (host)**: standalone hosting of flash storage, class-compliant MIDI
  controllers/devices and *supported* class-compliant audio interfaces.
- **USB-C (device)**: audio + MIDI to a computer, including Controller Mode and
  Ableton Live control; the One G2 connects directly over USB-C and does **not**
  need the Akai Network Driver.
- **Class-compliant audio interface**: 44.1 kHz, 128-sample buffer. The
  **USB Audio Channel Out** switch (One G2 and Key 37 G2 only) chooses
  **8 In / 8 Out** or **24 In / 24 Out**; a *32 Inputs/Outputs* checkbox exists on
  the same page.
- **Ableton Link** runs over Wi-Fi (built in) or through the USB-C computer link;
  the One G2 lists no Ethernet jack.
- **No MIDI THRU**: the MPC cannot forward incoming MIDI, and a MIDI chain cannot
  pass through it.

## 4. MIDI CC & NRPN Reference Table

**No parameter CC map and no NRPN table are published for the MPC hardware.** The
only CC list in the guide is the **per-track MIDI CC filter** (Track Edit /
Channel Mixer > MIDI Filter). Parameter control from an external controller is
**MIDI Learn**, i.e. user-assigned, so a CC number belongs to a project or a rig,
never to this device class.

Verbatim source list (guide, Track MIDI Perform Settings):

```text
CC1 Modulation
CC2 Breath
CC3 Undefined
CC4 Foot
CC5 Portamento
CC7 Volume
CC10 Pan
CC11 Expression CC65 Pmento (Portamento) On/Off CC66 Sost (Sostenuto) On/Off CC67 Soft Ped (Soft Pedal) On/Off CC68 Legato Switch CC128 Pitchbend CC130 Program Change CC129 Channel Pressure CC131 Aftertouch
CC64 Sustain On/Off
```

The same rows, read as a table (the guide prints the CC128-131 entries with those
numbers; they are reproduced as printed, not renumbered):

| CC | Parameter | Range | Section |
| :--- | :--- | :--- | :--- |
| 1 | Modulation | on/off filter | Track MIDI filter |
| 2 | Breath | on/off filter | Track MIDI filter |
| 3 | Undefined | on/off filter | Track MIDI filter |
| 4 | Foot | on/off filter | Track MIDI filter |
| 5 | Portamento | on/off filter | Track MIDI filter |
| 7 | Volume | on/off filter | Track MIDI filter |
| 10 | Pan | on/off filter | Track MIDI filter |
| 11 | Expression | on/off filter | Track MIDI filter |
| 64 | Sustain On/Off | on/off filter | Track MIDI filter |
| 65 | Portamento On/Off | on/off filter | Track MIDI filter |
| 66 | Sostenuto On/Off | on/off filter | Track MIDI filter |
| 67 | Soft Pedal On/Off | on/off filter | Track MIDI filter |
| 68 | Legato Switch | on/off filter | Track MIDI filter |
| 128 (as printed) | Pitchbend | on/off filter | Track MIDI filter |
| 129 (as printed) | Channel Pressure | on/off filter | Track MIDI filter |
| 130 (as printed) | Program Change | on/off filter | Track MIDI filter |
| 131 (as printed) | Aftertouch | on/off filter | Track MIDI filter |

There is **no NRPN row** in the guide.

## 5. MIDI Implementation Matrix

The guide documents message *behaviour*, not a formal implementation chart; the
table below lists only what it states.

| Message | Transmit | Receive | Where the guide states it |
| :--- | :--- | :--- | :--- |
| Note On / Off | yes (tracks, pads) | yes (tracks) | Track types; MIDI tracks; pads |
| Velocity | yes (pads, velocity curve) | yes (1-127) | Pads; Keyboard Control; track velocity range filter |
| Channel pressure (aftertouch) | yes (pads) | yes | Keyboard Control ("Aftertouch (Channel Pressure): As Played / Disable"); pad aftertouch Channel/Poly |
| Poly aftertouch | yes (pads) | yes | Pad aftertouch = Poly; *Record Pad Aftertouch Events* |
| Pitch bend | yes (MIDI tracks) | yes | Track CC filter list (printed as "CC128 Pitchbend") |
| Control Change | yes (user-assigned) | yes, per-track filtered | Track MIDI CC filter list in section 4; MIDI Learn |
| Program Change | yes (per MIDI track, 1-127) | yes (targets Sequence or Track) | MIDI Tracks; Preferences > MIDI / Sync |
| Bank Select (MSB/LSB) | yes (per MIDI track) | not documented | MIDI Tracks |
| MIDI Clock | yes (Send) | yes (Receive) | Preferences > MIDI / Sync; toolbar Sync |
| MIDI Time Code (MTC) | yes (Send) | yes (Receive) | Preferences > MIDI / Sync; MTC Frame Rate |
| MIDI Machine Control (MMC) | yes (Send MMC) | yes (Receive MMC) | Preferences > MIDI / Sync |
| Ableton Link | link participant | link participant | Receive; Ableton Start/Stop Sync |
| MIDI Start / Stop / Continue | not documented | not documented | only Ableton Link start/stop is documented |
| Song Position Pointer | not documented | not documented | - |
| System Exclusive | not documented | not documented | - |

## 6. Global Settings & Key Button Combos

### Preferences pages (Menu > Preferences)

Info, Activations, Wi-Fi, Ethernet, Bluetooth, **Audio Device**, **Audio/Export**,
**MIDI / Sync**, **Hardware**, Sequencer, Project Defaults, Project Load/Save,
General, Splice, and - from 3.10.1 - **Enhancements**.

Settings that change how a rig behaves (recorded in `devices/akai_mpc_one_g2.yaml`):

- **Audio Device**: internal sound device or a class-compliant USB interface
  (44.1 kHz / 128-sample buffer); *32 Inputs/Outputs* checkbox;
  **USB Audio Channel Out = 8 In / 8 Out or 24 In / 24 Out** (One G2 only).
- **MIDI / Sync**: the fields in section 3 (Receive, Send, Ableton Start/Stop Sync,
  Receive MMC, Send MMC, MTC Frame Rate, Start Time, Filter 'All Notes Off' CC,
  Program Change target, Input/Output Ports lists, Enable MIDI Ports When
  Discovered, MIDI Control Mode Output).
- **Hardware**: pad brightness, pad threshold, pad sensitivity, velocity/aftertouch
  meters, solo behaviour (Single/Multi), rec-arm behaviour (Single/Multi), record
  track mute/solo events, record pad aftertouch events, place events recorded
  during count-in at start point, note length on recording (truncate to sequence
  length / to sequence end / as played), Q-Link playhead increment, Q-Link swing
  applies TC on release, display resolution (PPQN display only).
- Cosmetic or performance-only values above are deliberately **not** modelled as
  settings; the manual does not print their factory defaults either.

### One G2 button combos (documented, top panel)

| Combo | Function |
| :--- | :--- |
| Shift + Track Edit/Track Settings | Track Settings window for the current track |
| Shift + Grid Edit/Step Seq | Step Sequencer |
| Shift + Mute/Track Mute | Pad Mute Mode |
| Shift + Sample Edit | Sampler |
| Shift + Full Level | User Level velocity (default Half Level = 64; hold to set it) |
| Shift + 16 Level | Pad Perform (Notes) |
| Shift + Note Repeat | Latch Note Repeat |
| Shift + Copy | Delete |
| Shift + Automation Read/Write | Disable/enable Global Automation |
| Shift + Keyboard Control | MIDI Control Mode |
| Shift + Edit | XYFX Mode |
| Shift + Undo | Redo |
| Shift + Stop / Return | Stop and return the playhead to the loop start |

### Firmware 3.10.1 - experimental Enhancements (opt-in)

Offered individually under Menu > Preferences > Enhancements: MPC Plugin SDK, USB
mouse support, screenshot capture, **expanded track/plugin limits** (removes the
separate audio/plugin track limits while keeping the overall track limit),
**advanced audio settings** (buffer size, latency compensation, sample rate where
the audio hardware supports it), developer panel and remote screen.

The release notes warn: *projects saved above the standard track or plugin limits
lose the extra tracks/instances if reopened with the enhancement disabled.*

## 7. Complete Manual Reference

### Projects, sequences and arrangement

- A project holds sequences; each sequence holds up to **128 tracks** (section 1).
  MPC3 unifies tracks and programs into a single track container, so **MPC2
  projects import through a Project Import dialog** (all sequences, or selected
  ones) and are not behaviour-identical. Programs shared by several MPC2 tracks
  become one primary track plus MIDI tracks that send to it.
- Main Mode, Arrange Mode, Clip Matrix Mode and the Clip Editor (clip features
  belong to the Pro Pack / Clip Launching behaviour).
- Saving, exporting audio (Track or Main), audio tail length, include track
  volume/pan, bypass track effects, default warp algorithm (Pro Ten / Repitch).
  Export bit depth 16 or 24; recording bit depth configurable; disk streaming needs
  a restart and prefers an SSD through the internal SATA port.

### Recording and sampling

- Sampler, Looper, audio tracks (input selection, ascending inputs, record-enable,
  input monitoring Off/On/Auto/Merge), resampling, sample edit and process pages,
  chop mode, pad slicing, 16 Level, note repeat, pad perform, Q-Link modes.
- Audio recording input level comes from the rear **Rec Vol** knob; the meters live
  on the Hardware preferences page.

### Sequencing aids

- Timing Correct (TC) with swing, grid view, step sequencer, metronome (click),
  MIDI monitor, tuner, undo history, locate and time counter.
- 16 Level copies the last pad to all 16 pads and fixes one parameter across them.
- Automation: global state Read/Write plus per-track automation recording.

### Pro Pack add-ons (documented in the same guide)

- Advanced CV track editing (the Routing tab sets a destination and output voltage
  per CV Out, plus Depth; Env 1-4, LFO 1-4, Stepper, Utilities, Matrix, Q-Link
  envelope follower/LFO, Super Warp).
- Additional plugins (AIR Visual EQ4, AIR Reverb Pro, AIR Utility, AIR Fabric
  Select and others) with their own MIDI Settings tabs (mod wheel, aftertouch,
  expression and footswitch destinations; Control LFO).
- Clip launching / Clip Matrix and Ableton Live project import (.als).

### Glossary entries worth keeping

- **CV**: an analog control message to an external synth/drum machine; ranges
  differ per device (e.g. 1 V/oct) and **mismatched ranges re-scale the octaves**
  - the guide warns about this but prints no MPC-side voltage span.
- **Gate**: an analog on/off message, normally paired with CV, sent from the CV out
  jacks to the external device's CV/Gate inputs.
- **MIDI channel**: 1-16; a receiver answers only its own channel. **MIDI THRU**
  passes the incoming signal unchanged - the One G2 has no such jack.

### Compatibility notes

- MPC 3.10 / 3.10.1 standalone projects are **not backward-compatible with MPC
  2.15 desktop** (3.4-3.10 projects carry the same warning).
- **MPC One G2 requires MPC 3.9 or greater** on the desktop side.
- Force is not compatible with MPC 3 desktop; that does not affect the One G2.


