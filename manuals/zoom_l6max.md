---
device_id: "zoom_l6max"
manufacturer: "ZOOM CORPORATION"
model: "L6max"
manual_version: "unversioned operation manual (©2025)"
---

## 1. Architecture & Signal Flow

The L6max is a **14-track digital mixer / recorder and USB audio interface** with four sound pads. It is not a synthesizer: all sound comes from external inputs, the microSD recorder or USB.

```
INPUT 1-4 (mono, XLR/TRS combo, +48 V phantom, Hi-Z)
INPUT 5/6 (stereo line, switchable to 2× mono)
INPUT 7/8 (stereo line; can instead take USB 1/2 or USB 3/4 from a host)
        |
        v
channel strip per channel:  EQ HI / MID / LO  ->  PAN  ->  LEVEL  ->  SUB-MIX send
        |
        +--> AUX1 send ---> AUX SEND 1 jack (external effect)
        +--> AUX2 send ---> AUX SEND 2 jack (external effect)
        +--> EFX send ----> internal send effect (6 types, incl. Delay, Echo, AI Noise Reduction)
        |
        v
   buses: MASTER · SUB-MIX · AUX SEND 1/2 · SEND EFX
        |
        +--> MASTER L/R (with COMP)      +--> MONITOR out
        +--> SUB OUT (with SUB-OUT knob) +--> 14-track recorder -> microSD
        +--> USB audio interface (14 in / 4 out)
```

- **Dual A/D converter circuits**: two A/D converters run in parallel so that **input gain adjustment is unnecessary** — the unit switches between converters to keep the best dynamic range, which is what allows the very high claimed audio quality while mixing.
- **32-bit float WAV recording** preserves resolution and cannot clip the same way 16/24-bit files do; recording formats are 48 kHz, 32-bit float, mono/stereo WAV.
- Six internal send-effect types; two external effect loops (AUX SEND 1/2); a compressor on the MASTER outputs; four **SOUND PAD** buttons for one-shot audio playback; four **scenes** (A–D) storing and recalling the whole unit setup.
- Recorder: maximum **14 simultaneous recording tracks** and **14 simultaneous playback tracks**; BOUNCE combines 8 recorded tracks into a bounce track and empties tracks 1–8.
- **USB Type-C** serves four roles: editor/app control, file transfer (computer only), audio interface, and MIDI control.

## 2. Physical I/O & Electrical Specs

### Connectors

| Port | Direction | Signal | Connector | Level / Impedance |
| :--- | :--- | :--- | :--- | :--- |
| INPUT 1–4 | in | audio | xlr / trs_1_4 combo (4 jacks) | **XLR: 2 HOT, TRS: TIP HOT.** Max input XLR **+4 dBu** / TRS **+24 dBu**. Impedance XLR ≥ 3.8 kΩ; TRS ≥ 18 kΩ (Hi-Z off) or ≥ 1 MΩ (Hi-Z on). **Phantom +48 V**, channel total ≤ 20 mA. |
| INPUT 5 / 6 (L/R) | in | audio | ts_1_4 (4 jacks) | Stereo channels usable with **TS** plugs; MONO button splits into 2 mono devices. |
| INPUT 7 / 8 (L(MONO)/R) | in | audio | ts_1_4 (4 jacks) | Stereo channels; connect mono sources to the **L (MONO)** jack. Channel 8 can instead take **USB 3/4**; channel 7 can take **USB 1/2**. |
| LINE inputs (5–8, aggregate) | in | audio | 8 × TS phone jacks | Impedance ≥ 30 kΩ. Max input **+4 dBu (PAD 0 dB)** / **+24 dBu (PAD −20 dB)**. |
| AUX SEND 1 / 2 | out | audio | trs_1_4 (2 jacks, impedance balanced) | Max output **+9.5 dBu**, output impedance **147 Ω**. |
| MASTER L / R | out | audio | trs_1_4 (2 jacks, balanced) | Max output **+15 dBu**, output impedance **147 Ω**. |
| MONITOR | out | audio | trs_1_4 | Max output **50 mW + 50 mW (63 Ω load)**, output impedance **14.7 Ω**. |
| SUB OUT | out | audio | trs_1_4 | Max output **50 mW + 50 mW (63 Ω load)**, output impedance **14.7 Ω**. |
| MIDI IN / MIDI OUT | in / out | midi | trs_3_5 | **3.5 mm TRS. The manual specifies 5-pin DIN-TRS MIDI (Type-A) conversion cables** for DIN-equipped gear — i.e. this is a **Type A** TRS implementation, stated explicitly. |
| USB (Type-C) | bidir | usb_data / audio | usb_c | Audio interface 14 in / 4 out, 48 kHz, 32-bit float / 24-bit, **USB 2.0**; mass-storage class card reader over USB 2.0 High Speed. **USB bus power supported.** |
| microSD slot | bidir | usb_data (card) | microSD / microSDHC / microSDXC | Class 10 or higher recommended; recording media for the 14-track recorder. |
| DC 5 V inlet | in | power | USB/DC (AD-17) | **ZOOM AD-17: DC 5 V / 1 A**, or **4 × AA** (alkaline / lithium / NiMH), or USB bus power. |

### Electrical / physical

| Parameter | Value |
| :--- | :--- |
| Sampling frequency (all paths) | **48 kHz** |
| Bit depth | 32-bit float / 24-bit |
| Audio interface I/O | **14 channels in / 4 channels out** |
| Frequency response | 20 Hz – 20 kHz, −1.0 dB / +0.5 dB |
| Equivalent input noise | **−120 dBu or less (IHF-A) at 150 Ω** |
| Power consumption | **5 W maximum** |
| Dimensions | 284 mm (W) × 114 mm (D) × 46.5 mm (H) |
| Weight | 673 g (main unit only) / 767 g with batteries |
| Battery life (14-track recording, phantom off, 63 Ω headphones, no MASTER connections) | Alkaline ≈ 1.5 h · NiMH 1900 mAh ≈ 2.5 h · Lithium ≈ 5 h |
| Reference | 0 dBu = 0.775 Vrms |

### Controls on the top panel

POWER button · channel operation section (encoders + per-channel buttons: LEVEL, PAN, SUB-MIX, AUX1, AUX2, EFX, MONO, pad −20 dB, phantom, mute, Hi-Z) · MIDI IN/OUT · USB Type-C · send-effect section (AUX SEND 1/2 jacks, TAP, internal-effect indicators, SEL, EFX RTN, SOUND PAD knob) · output section (MASTER L/R, level meters −48 dB…0 dB, COMP, MASTER knob, MONITOR jack/knob, SUB OUT jack, SUB-OUT switch, SUB-OUT knob) · scene buttons A–D · display · function buttons (BACK/MENU, UP/search-back, DOWN/search-forward, Confirm/UNDO) · recorder section (record, play/stop, BOUNCE) · four SOUND PAD buttons.

## 3. Sync, Clock & MIDI Routing Rules

### Physical vs USB MIDI

| Path | Behaviour |
| :--- | :--- |
| **MIDI IN / OUT jacks** | 3.5 mm TRS (Type A). Governed by `Mixer Control via MIDI` (Off/On), `MIDI Out Mode` (Out/Thru) and `MIDI Channel` (CH 1–16). |
| **USB MIDI** | The unit exposes **three** MIDI ports to a host (see below). |

**USB MIDI port map (when connected to a computer):**

| Port name | Role | Use |
| :--- | :--- | :--- |
| `ZOOM L6max` | L6max MIDI I/O Port | Use this port to drive the **MIDI IN/OUT jacks as a USB MIDI interface**: record what arrives at MIDI IN, and send out of MIDI OUT to control external gear. |
| `MIDIIN2 / MIDIOUT2 (ZOOM L6max)` | L6max Mixer Control Port | **Control the L6max itself**: parameters assigned with `MIDI CC# Mapping`, recording L6max operations into a DAW, playing sound pads with MIDI notes, making the internal delay follow tempo. |
| `MIDIIN3 / MIDIOUT3 (ZOOM L6max)` | L6 Editor port | **Dedicated to the ZOOM L6 Editor app — do not use it for anything else.** |

### Settings that govern MIDI behaviour

| Setting | Values | Meaning |
| :--- | :--- | :--- |
| **Mixer Control via MIDI** | `Off` / `On` | Whether MIDI devices connected to the **MIDI IN/OUT jacks** may control the L6max. |
| **MIDI Out Mode** | `Out` / `Thru` | `Out` = MIDI generated by the L6max (or by a computer) is transmitted; `Thru` = what arrives at MIDI IN is passed out unchanged. |
| **MIDI Channel** | CH 1–16 | Channel used by the L6max to send and receive. |
| **MIDI CC# Mapping** | per parameter | Assignable control numbers (§4). `Not Mapped` disables a parameter; `Default settings` restores factory assignments. |
| **SOUND PAD MIDI Note** | per pad, or `Not Mapped` | Note number that triggers each sound pad and that the pad transmits when played. |
| **MIDI Clock Sync** (sound pads) | `Off` / `On` | Whether pad recording/playback is quantized to incoming MIDI clock. |
| **MIDI Clock Source** | `Auto` / `MIDI IN` / `USB MIDI` | Which clock is used. **`Auto` gives MIDI IN priority over USB MIDI.** |

### Clock behaviour

- **The L6max does not transmit MIDI clock** — it is a clock *follower* for its sound-pad operations (the printed chart shows Clock and Command as `×` transmit / `○` receive).
- When MIDI clock is input, the **tempo is quantized to note values**; if the incoming clock tempo changes, **tap tempo follows it**.
- Changing the synchronization setting **while pads are playing** can break clock sync — stop playback first.

### Loop & double-clock hazards

- **`MIDI Out Mode` = `Thru` turns a mixer inside a chain into a pass-through node.** If anything downstream feeds back, Thru completes the loop. Use `Out` when the L6max should originate MIDI.
- **DIN and USB MIDI both connected while `MIDI Clock Source` = `Auto`**: MIDI IN wins the clock, so a USB host and a DIN master can silently disagree about tempo while CC traffic still arrives on both.
- **A DAW launched before the ZOOM L6 Editor grabs `MIDIIN3/MIDIOUT3`**, blocking the editor. Launch the editor first, or exclude those ports in the DAW.
- **Two devices both acting as clock master** (L6max following USB clock while a DIN device also sends clock) produces half-tempo/drift artefacts; enable exactly one source.
- `Thru` passes **everything**, so re-check the setting after any menu change if the L6max must not relay upstream traffic.

## 4. MIDI CC & NRPN Reference Table

**The L6max has no factory-fixed CC number table.** Control numbers are **assigned per parameter** in `MIDI CC# Mapping` (via ZOOM L6 Editor), and the printed implementation chart only declares which **CC ranges** the unit accepts. There are **no NRPN parameters** anywhere in the manual.

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| user-assigned | - | EQ HI LEVEL (CH 1-8) | Boost/cut high frequencies, per channel | MIDI CC# Mapping |
| user-assigned | - | EQ MID FREQ (CH 1-8) | Centre frequency of the mid band, per channel | MIDI CC# Mapping |
| user-assigned | - | EQ MID LEVEL (CH 1-8) | Boost/cut middle frequencies, per channel | MIDI CC# Mapping |
| user-assigned | - | EQ LO LEVEL (CH 1-8) | Boost/cut low frequencies, per channel | MIDI CC# Mapping |
| user-assigned | - | SUB MIX SEND (CH 1-8) | Level sent to the SUB-MIX, per channel | MIDI CC# Mapping |
| user-assigned | - | AUX1 SEND (CH 1-8) | Level sent to the AUX SEND 1 jack, per channel | MIDI CC# Mapping |
| user-assigned | - | AUX 2 SEND (CH 1-8) | Level sent to the AUX SEND 2 jack, per channel | MIDI CC# Mapping |
| user-assigned | - | EFX SEND (CH 1-8) | Level sent to the internal effect, per channel | MIDI CC# Mapping |
| user-assigned | - | PAN (CH 1-8) | Left-right position, per channel | MIDI CC# Mapping |
| user-assigned | - | LEVEL (CH 1-8) | Channel level, per channel | MIDI CC# Mapping |
| user-assigned | - | MUTE (CH 1-8) | Mute/unmute the channel, per channel | MIDI CC# Mapping |
| user-assigned | - | MONO ×2 (CH 5-6) | Change the channel 5/6 input to dual mono | MIDI CC# Mapping |
| user-assigned | - | USB 1/2, USB 3/4 | Input audio from computer channels 1-2 or 3-4 into L6max channel 7/8 | MIDI CC# Mapping |
| user-assigned | - | EFX TYPE | Select the internal effect | MIDI CC# Mapping |
| user-assigned | - | COMPRESSOR | Turn the compressor on/off | MIDI CC# Mapping |

**CC ranges accepted by the unit** (printed chart, §5): CC **1–31**, **33–95**, **102–119** are transmitted and received; CC **0**, **32**, **96–101**, **120–127** are neither transmitted nor received.

Because numbers are user-assigned, the manual's own advice applies: *"See the manual for the MIDI device used with the L6max for its MIDI CC numbers."* The only fixed mapping is program change — **PC 0–2 → SCENE A–D** (as printed in the chart; the scene buttons are labelled A–D).

## 5. MIDI Implementation Matrix

Transcribed from the printed **MIDI implementation chart** (appendix). `○` = yes, `×` = no, `**************` appears in the original for "Altered".

| Function | Transmitted | Received | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel — default (powered on) | 1–16 | 1–16 | |
| Basic channel — changed | 1–16 | 1–16 | |
| Mode — default (powered on) | Mode 3 | Mode 3 | Mode 1 = OMNI ON, POLY; Mode 2 = OMNI ON, MONO; Mode 3 = OMNI OFF, POLY; Mode 4 = OMNI OFF, MONO |
| Mode — messages | × | × | |
| Mode — altered | ************** | ************** | |
| Note number | 0–127 | 0–127 | |
| Note number — true voice | 0–127 | 0–127 | **SOUND PAD 1–4** |
| Velocity — Note On | × | × | |
| Velocity — Note Off | × | × | |
| Aftertouch — keys | × | × | |
| Aftertouch — channel | × | × | |
| Pitch bend | × | × | |
| Control Change **0** | × | × | |
| Control Change **1–31** | ○ | ○ | |
| Control Change **32** | × | × | |
| Control Change **33–95** | ○ | ○ | |
| Control Change **96–101** | × | × | |
| Control Change **102–119** | ○ | ○ | |
| Control Change **120–127** | × | × | |
| Program Change | ○ | ○ | |
| Program Change — settable range | 0–2 | 0–2 | **SCENE A–D** |
| System Exclusive | × | × | |
| System Common — Song Position | × | ○ | |
| System Common — Song Select | × | × | |
| System Common — Tune | × | × | |
| System Real Time — Clock | × | ○ | The L6max follows clock, never generates it |
| System Real Time — Command | × | ○ | Transport commands received (used by pad sync) |
| Aux Messages — Local ON/OFF | × | × | |
| Aux Messages — All Notes OFF | × | × | |
| Aux Messages — Active Sense | × | × | |
| Aux Messages — Reset | × | × | |

**Manual inconsistency to be aware of:** the chart lists the program-change settable range as **0–2**, yet four scenes (A–D) exist and MIDI program change is described as a way "to recall scenes". Treat the fourth scene's PC number as unverified in this manual.

## 6. Global Settings & Key Button Combos

### Menu / settings map (Menu Screen, entered with `BACK/MENU` = operation button 1)

| Area | Items |
| :--- | :--- |
| **Mixer** | Mixer Control via MIDI (Off/On) |
| **MIDI settings** | MIDI Out Mode (Out/Thru) · MIDI Channel (CH 1–16) · MIDI CC# Mapping (via editor) · sound-pad MIDI Note per pad · MIDI Clock Sync (Off/On) · MIDI Clock Source (Auto/MIDI IN/USB MIDI) |
| **microSD** | SD Card state (capacity, free space, available recording time) · Format · Card test (quick test / full test) |
| **Various settings** | Date and time · Battery type · Auto Power Off · Display brightness · Display power saving · **Restore factory defaults** |
| **Firmware** | Check version · Update (files from `zoomcorp.com/help/l6max`; follow the "L6max Firmware Update Guide") |

Most of these can also be changed from **ZOOM L6 Editor** over USB (date/time, battery type, auto power off, factory reset, firmware version, sound-pad play modes and levels, MIDI CC# Mapping).

### Hardware controls and combos worth memorising

| Control | Behaviour |
| :--- | :--- |
| **POWER** | Powers the unit on/off. |
| **Operation button 1 (BACK/MENU)** | Opens the Menu Screen from Home; steps back / returns to Home from menus. |
| **Operation button 2 (UP / search back)** | Start of project / previous project; hold to search backwards; in menus, jump to the top item. |
| **Operation button 3 (DOWN / search forward)** | Next project; hold to search forward; in menus, jump to the bottom item. |
| **Operation button 4 (Confirm / UNDO)** | Confirms/executes menu items; during BOUNCE overdub it opens the screen that restores the state just before bouncing. |
| **(record)** | Starts recording; lights while recording. |
| **(play/stop)** | Plays recorded files; lights while playing; press again to stop. |
| **(BOUNCE)** | Combines 8 recorded tracks into a bounce track and empties tracks 1–8 (undoable). |
| **SOUND PAD 1–4** | Trigger the audio file assigned to each pad; **SOUND PAD** knob sets pad level. |
| **Scene buttons A–D** | Save and recall complete L6max setups (also recallable by MIDI program change). |
| **SEL / EFX RTN** | Cycles the internal effect type / sets internal effect level (`EFX RTN` is disabled when "AI Noise Reduction" is selected). |
| **TAP** | Sets delay time to the tapped tempo when "Delay" or "Echo" is selected (button blinks at the delay tempo); with "AI Noise Reduction" it starts environmental-noise analysis. |
| **AUX1 / AUX2 / EFX buttons** | Arm the channel encoders for send level to AUX SEND 1, AUX SEND 2 or the internal effect. |
| **LEVEL / PAN / SUB-MIX buttons** | Arm the channel encoders for level, stereo position or SUB-MIX level. |
| **MONO button** | Turns INPUT 5/6 into two mono inputs. |
| **(pad) −20 dB switch** | Attenuates line inputs (max input +4 dBu at 0 dB, +24 dBu at −20 dB). |
| **Phantom power button** | +48 V to INPUT 1–4 (channel total ≤ 20 mA). |
| **Hi-Z** | Raises TRS input impedance to ≥ 1 MΩ for instruments. |

### Power / media housekeeping

- Power options: **4 × AA** (alkaline, lithium or NiMH — set the battery type correctly or runtime metering is wrong), **ZOOM AD-17 (DC 5 V/1 A)**, or **USB bus power**.
- To maximise battery runtime: set the battery type correctly and disconnect unused cables; NiMH (especially high-capacity) and lithium cells outlast alkaline when consumption is high.
- **Auto Power Off** can be enabled/disabled in the menu or the app.
- The recorder writes to **microSD/microSDHC/microSDXC (Class 10+)**; format the card **in the L6max**, and use the built-in card test before trusting a card for a session.
- **Restore factory defaults** is available in the menu and from the app.
- Safety/maintenance: keep vents clear, avoid liquids, no aggressive cleaners, disconnect cables before cleaning, do not exceed 40 °C ambient, use only recommended accessories/PSU.

## 7. Complete Manual Reference

### L6max overview

Digital mixer/recorder built around **dual A/D converter circuits**: two converters are switched dynamically so input gain never has to be set, preserving headroom and dynamic range. Recording is **32-bit float WAV** at 48 kHz — the manual explains both the resolution advantage and the clipping advantage versus 16/24-bit files. Eight input channels (1–4 mono mic/line, 5–8 stereo line) feed a channel strip with 3-band EQ, pan, level, SUB-MIX and three sends; two external effect loops plus one internal send effect (6 types, including Delay, Echo and AI Noise Reduction) serve the mix; MASTER, MONITOR and SUB-OUT outputs plus a stereo compressor on MASTER, four sound pads and four scenes complete the unit. As an audio interface it offers **14 in / 4 out at 48 kHz, 32-bit float / 24-bit, USB 2.0**.

### Functions of the parts

**Top:** POWER · channel operation section · MIDI IN/OUT (3.5 mm TRS, Type-A adapter cables for DIN) · USB Type-C (app settings and file transfer on computer only, audio interface, MIDI control, USB bus power) · send-effect section (with 2 external effects) · output section (MASTER, MONITOR, SUB-OUT; compressor on MASTER to raise loudness while preventing clipping) · scene buttons · display · function buttons · recorder section · sound-pad section.

**Inputs:** INPUT 1–4 are mono channels accepting **XLR and TRS** (mics or instruments); INPUT 5/6 and INPUT 7/8 are stereo channels accepting **TS** plugs, with INPUT 5/6 convertible to 2 mono inputs via the MONO button, mono sources going to the L (MONO) jacks, and channels 7/8 able to take **USB 1/2** or **USB 3/4** from a host instead of the analog jacks (lighting USB 3/4 disables the INPUT 8 jacks).

**Sends and outputs:** AUX SEND 1/2 for external effects (TRS); TAP for delay tempo or AI-noise analysis; internal-effect indicators; SEL to cycle effect types; EFX RTN for effect level; MASTER L/R (TRS); master level meters (−48 dB…0 dB); COMP; MASTER knob; MONITOR jack and knob; SUB OUT jack with SUB-OUT switch and knob.

### Connections

Mic connection guidance (dynamic and condenser; phantom only on INPUT 1–4), synthesizer/effect connection to the stereo line inputs, headphone/powered-monitor/mixer connection, and computer/smartphone/tablet connection over USB-C. AC-adapter operation is described, and every analog connection point states the required plug type.

### Sound pads

Audio files are assigned per pad; play modes and levels are set on the unit or in the app. Pads can be triggered from the panel, from computers/smartphones/tablets/other MIDI devices (per-pad MIDI note), and can be quantized to **MIDI clock** — with `MIDI Clock Sync` (Off/On) and `MIDI Clock Source` (Auto/MIDI IN/USB MIDI, MIDI IN priority). Note numbers can also be sent to a host when the hardware pads are played. Changing sync settings during pad playback may break sync.

### Recording and playback

Recording to microSD, choosing the recorded file type (16/24-bit or 32-bit float WAV), playing recordings and **overdubbing** in BOUNCE mode (including the undo screen for the pre-bounce state). Naming and folder structure of recordings are covered in the project chapter.

### Managing projects

Folder and file structure on microSD cards, naming of recording files and folders, creating empty projects, selecting projects, assigning files to tracks, deleting projects and changing project names.

### Effects

Internal send-effect selection and parameters, AUX 1/2 external effect routing, per-channel effect send levels, and the **AI Noise Reduction** workflow (TAP starts the analysis; EFX RTN is not adjustable in that mode).

### Using a computer, smartphone or tablet

USB audio-interface operation (14 in / 4 out), file transfer (computer only), editor-app control of detailed hardware and sound-pad settings, and the DAW MIDI-port caveats (`MIDIIN3/MIDIOUT3` reservation, launch order).

### MIDI

Connecting MIDI devices (3.5 mm TRS, Type-A DIN adapters), the three USB MIDI ports, Mixer Control via MIDI enable, MIDI Out Mode, MIDI Channel, per-parameter CC assignment, per-pad MIDI notes and MIDI clock sync/source — all detailed in §3 and §4.

### Appendix

Troubleshooting (no sound / quiet output, distorted output, recording level problems, recording not possible, corrupted files, date/time reset, battery issues), the **block diagram**, the **MIDI implementation chart** (§5) and the **specifications** (§2).




