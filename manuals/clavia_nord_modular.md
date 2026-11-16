---
device_id: "clavia_nord_modular"
manufacturer: "Clavia DMI"
model: "Nord Modular (incl. Micro Modular references)"
manual_version: "3.0 (Edition 3.0)"
---

## 1. Architecture & Signal Flow

The Nord Modular is a **virtual-modular synthesizer**: the patch is built in the Editor on a computer, but all sound processing happens in the hardware's DSP "Sound engine". The computer only draws the patch and sends instructions; **no audio passes through the computer**.

```
SLOT A / B / C / D  (one patch each, up to four at once = multitimbral)
        |
   PATCH = POLY VOICE AREA  (duplicated per voice: oscillators, filters, envelopes…)
                |
                |  only 2 audio signals may cross the boundary, one way
                v
           COMMON VOICE AREA (acts on the sum: effects, mixers, Audio In/Out…)
                |
                v
   4 virtual mix buses --> OUT 1-4 (and HEADPHONES = buses 1 & 2)
```

Structural facts:

- **Ten module groups**: IN/OUT, Oscillator, LFO, Envelope, Filter, Mixer, Audio Modifier, Control Modifier, Logic, Sequencer.
- A patch may theoretically hold **up to 254 modules** (127 in the Poly Voice Area, 127 in the Common Voice Area) — in practice the **Sound engine Load** runs out first. Adding a module briefly mutes the outputs while patch data is recalculated.
- Most modules can be used several times per patch **except** `Keyboard voice`, `Keyboard Patch`, `MIDI Global` and `Audio In` (max twice: once per area) and `Poly Area In` (once, Common Voice Area only).
- **Signal types are colour-coded**: audio signals use red connectors, logic signals yellow connectors, control signals the remaining colour. Control values run **−64 … +64 units**.
- **Maximum modulation** into a module input is **±64 units** from the parameter's set value — **except filter frequencies with a mod input, which accept ±128 units**. Modulation amount is the sum of all signals at the inputs.
- **Polyphony** is requested per patch (1–32 voices as long as Sound engine power allows); the actual number is shown next to the requested number in the toolbar and on the DISPLAY.
- **Morph groups**: four groups, up to **25 parameters total**, each group knob assignable to a front-panel KNOB, a pedal, an external MIDI controller, or — unique to morph — **MIDI note values or keyboard velocity**.
- **18 assignable KNOBS** on the Nord Modular (3 on Micro Modular) can drive patch parameters and/or transmit MIDI controller data; `PANEL SPLIT` splits them into four groups, one per slot.
- **Micro Modular restrictions**: 3 knobs, 2 audio outs, 99 memory locations, one bank, no slots/multitimbral operation, no pedal inputs, no ROTARY DIAL editing, no keyboard mode.

## 2. Physical I/O & Electrical Specs

### Nord Modular rear panel

| Port | Direction | Signal | Connector | Level / Notes |
| :--- | :--- | :--- | :--- | :--- |
| POWER ON/OFF | – | power | – | Mains switch. |
| PC IN / PC OUT | bidir | midi | din_5 | Dedicated link to the computer running the Editor (both must be connected). |
| MIDI IN | in | midi | din_5 | External MIDI equipment: sequencer, master keyboard, controller. |
| MIDI OUT | out | midi | din_5 | Patch/controller data to external gear; also carries the MIDI clock. |
| SUSTAIN PEDAL / ON-OFF PEDAL | in | gate | jack | Footswitch input; **polarity adjustable** (Normal/Inverted). |
| CONTROL PEDAL | in | cv | jack | Continuous control pedal. |
| OUT 1–4 | out | audio | jack (type not specified in the transcribed text) | Audio from the **four virtual mix buses**. In mono use, connecting only OUT 1 also routes OUT 2 to it. |
| INPUT L / INPUT R | in | audio | jack | **Line level** inputs so external sources can be patched and processed inside the Nord. |
| HEADPHONES | out | audio | jack | Carries the signals assigned to **mix buses 1 and 2**. |

### Nord Modular front panel

**Left section:** MASTER VOLUME (level of the four OUT ports + HEADPHONES); `PANEL SPLIT` assigns the 18 KNOBS into four groups, one per slot; each KNOB's LED lights when the knob is assigned to a parameter. Keyboard version: `OCT SHIFT` buttons transpose in octave steps and are saved with the patch. Rack version: MIDI ACTIVE LED flashes on incoming MIDI.

**Right section:** DISPLAY (active patch name + its polyphony in parenthesis; other active patches' voices without parenthesis) · `STORE` · `SYSTEM` (Synth/Patch settings) · `EDIT` · `PATCH/LOAD` · SLOT buttons `A B C D` · `SHIFT` · `ASSIGN` · `NAVIGATOR` buttons · `ROTARY DIAL`.

### Micro Modular

Front: `SHIFT`, MASTER VOLUME (2 OUTs + headphones), **3 KNOBS** (SHIFT gives Master Tune, MIDI Channel, Patch Selector), DISPLAY (patch number), two patch-select buttons (with SHIFT: note trig / assignable switch). Rear: PC IN/OUT, MIDI IN/OUT, **OUT 1 & 2** (only OUT 1 connected = OUT 2 also routed there), INPUT L/R line level, HEADPHONES (buses 1 & 2).

**Not specified in the transcribed manual:** physical jack size/type and nominal output level for OUT 1–4, INPUT L/R and the pedal inputs — the source text only carries the rear-panel illustration references, so these must be confirmed from the printed panel or a hardware photo before being encoded as electrical facts.

## 3. Sync, Clock & MIDI Routing Rules

### MIDI clock (`SYSTEM > SYNTH > MIDI CLOCK`, or Editor `Synth|Synth Settings`)

| Setting | Behaviour |
| :--- | :--- |
| **Clock source `INT`** | Internal clock; tempo set with the ROTARY DIAL on the tempo indication. |
| **Clock source `EXT`** | Any incoming MIDI clock can be used as clock source in a patch. The tempo setting has no effect. |

The MIDI clock is present at the **Clock output of the MIDI Global module** and at the **synthesizer's MIDI OUT port**.

### Global Sync

MIDI clock transmits **24 pulses per quarter note**. `Global Sync` divides those pulses and emits them as logic signals at the **Sync output of the MIDI Global module** — used to reset sequencer modules to the first beat of the bar (patch Sync → sequencer `Rst`). A setting of "4 quarter notes" gives one pulse per 96 clock pulses. If synchronizing to an external MIDI clock, this function also **tracks incoming MIDI Song Position Pointer** messages. It is described as *absolutely essential* for synchronizing patches in different slots to each other or to an external sequencer.

### Local control, program change, keyboard mode

| Setting | Behaviour |
| :--- | :--- |
| **LOCAL on** | Keyboard and pedals control the Nord Modular itself and MIDI data is also transmitted on MIDI OUT. |
| **LOCAL off** | Keyboard/pedal actions are **transmitted only via MIDI** and do not play the synth — for use when MIDI OUT is routed back through an external sequencer. |
| **PROGRAM CHANGE** | `Off`, `Send`, `Receive` or `Send and Receive`, covering Program Change and Bank Change (**MIDI Controller #32**). |
| **KEYBOARD MODE** | `Active Slot` = keyboard controls only the active slot's patch; `Selected Slots` = all selected slots (layered). On the rack model this works from the Editor's Keyboard Floater; to layer slots from an external master keyboard, **assign the slots the same MIDI channel**. |
| **PEDAL POLARITY** | Normal or Inverted sustain-pedal polarity (not supported on Micro Modular). |
| **MIDI VEL SCALE** | Rescales incoming velocity (min/max); e.g. if the master keyboard tops out at 112, set the maximum to 112. |
| **MIDI CHANNELS** | Per-slot MIDI channel (A–D), used for both reception and transmission. Selecting `--` makes that slot send/receive **no MIDI at all**. |
| **SYNTH NAME** | Names the unit — useful when the Editor drives up to **four** Modular/Micro Modular synths simultaneously. |
| **MEMORY PROTECT** | ON/OFF for the entire internal patch memory. |

### Slots and multitimbral use

Four slots (A–D), one patch each. `SHIFT` + ROTARY DIAL changes the **number of requested voices** for the active slot. For multitimbral operation, load a patch per slot and press the wanted SLOT buttons simultaneously: the active slot's LED flashes, the others are solid green; `SHIFT` + SLOT button deactivates/reactivates a slot. The Editor supports four synthesizers at once.

### Loop & double-clock hazards

- **`LOCAL off` plus a sequencer with "echo"/soft-thru enabled** doubles every note (the manual warns that double notes appear when a Local-On keyboard is played through an echoing sequencer).
- **Two Modulars or slots on the same MIDI channel** both respond to the same notes and the same CCs — intentional when layering, a fault when not.
- **External clock keeps running while the master sequencer is stopped** — MIDI permits it. The MIDI Global `Clock` output therefore keeps pulsing; use the `Active` output (Start/Stop/Continue) if the patch must actually stop.
- **PC IN and PC OUT must both be connected** for the Editor; a one-cable path through a merger is the classic cause of editor/synth communication problems (see the troubleshooting chapter).

## 4. MIDI CC & NRPN Reference Table

**There is no fixed CC assignment table.** Almost any parameter in any module can be assigned to a MIDI Controller: `right[PC]/Ctrl[Mac]`-click the parameter, choose `MIDI controller`, then one of four predefined controllers or `Other` to pick from the full list. Documented rules and constraints:

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| 0–120 | - | Any assignable module parameter | Full parameter range — "a MIDI Controller will always affect the entire range of a parameter" | Ch. 4 "MIDI controllers" (p. 39) |
| 0–120 | - | Morph group amount (4 groups) | Assignable to a controller, a KNOB, a pedal, **MIDI note values** or **keyboard velocity** | Ch. 4 "Morph groups" (p. 40) |
| 0–120 | - | KNOBS used as pure MIDI controllers | Assign knob → parameter of an unused module (e.g. `Constant`) → assign that parameter to the controller | Ch. 4 "Using the knobs as MIDI controllers" |
| 32 | - | **Bank Change — NOT selectable** in the controller list | Reserved; handled by the PROGRAM CHANGE setting (Send/Receive), banks 1–9 | Ch. 4 / MIDI chart |
| 64 | - | **Sustain Pedal — NOT selectable** in the controller list | Reserved for the sustain pedal | Ch. 4 (p. 39) |
| 121, 123 | - | Recognised by the synth | The chart lists Receive range `0–121, 123` | MIDI implementation chart (p. 99) |

- Up to **119 MIDI Controllers** may be assigned to module parameters.
- Editing an assigned parameter — from the Editor **or** with the ROTARY DIAL on the synth — **transmits controller data**.
- **De-assign** by highlighting a controller and clicking `No controller`.
- **`Send Controller Snapshot`** transmits the current values of all assigned controllers **on the synth's MIDI OUT, not on PC OUT**, so a sequencer can capture the exact sound state.
- **NRPN:** the manual documents no NRPN parameters anywhere; only CC is used for parameter control.
- **Editor display helpers:** `F5` shows morph ranges, `F7` shows the morph group a parameter belongs to, `F9` shows controller assignments and `F12` shows current controller values in hintboxes.

## 5. MIDI Implementation Matrix

Verbatim from the printed **MIDI IMPLEMENTATION CHART** (`O` = yes, `X` = no).

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic Channel — Default / Changed | 1 / 1-16 | 1 / 1-16 | |
| Mode — Default / Messages | Mode 3 / X | Mode 3 / X | |
| Note Number | 0-127 | 0-127 | |
| Velocity — Note ON / Note OFF | v=0-127 / v=0-127 | v=1-127 / v=0-127 | |
| Aftertouch — Key / Channel | X / X | X / 0-127 | Channel aftertouch is recognized |
| Pitch Bender | X | O | Received, not transmitted |
| Control Change | 0-120, value 0-127 | 0-121 **and 123**, value 0-127 | 119 assignable controllers (§4) |
| Program Change | 0-98 | 0-98 | **Programs 1-99** |
| Bank Change | 0-8 | 0-8 | **Banks 1-9 (Nord Modular), MIDI Controller #32** |
| System Exclusive | X | X | |
| System Common — Song Position / Song Select / Tune | X / X / X | O / X / X | Song Position Pointer recognized (used by Global Sync) |
| System Real Time — Clock / Commands | O / X | O / O | Clock transmitted and received; Start/Stop/Continue received only |
| Aux Messages — Local ON/OFF, All Notes OFF, Active Sense, Reset | X X X X | X X X X | No auxiliary messages |
| Notes | Notes | Notes | Notes |

## 6. Global Settings & Key Button Combos

### Front panel operation

| Control | Function |
| :--- | :--- |
| **STORE** | Stores a patch in internal memory: press once (LED flashes), choose bank **1–9** with the UP/DOWN NAVIGATOR buttons and location **1–99** with the ROTARY DIAL, confirm with STORE again, abort with any other button. |
| **SYSTEM** | Opens the Synth or Patch settings menus on the synth itself. |
| **EDIT** | Puts the synth in Edit mode: navigate parameters with the NAVIGATOR buttons, change values with the ROTARY DIAL (not Micro Modular). |
| **PATCH/LOAD** | Patch mode; also loads patches from internal memory into the slots. |
| **SLOT A–D** | Activates a slot for playing/editing. `SHIFT` + SLOT deactivates/reactivates slots in a multitimbral setup. |
| **SHIFT + ROTARY DIAL** | Changes the number of **requested voices** for the active slot. |
| **ASSIGN** | Assigns a parameter to a KNOB: put the parameter in focus (Editor), press `EDIT`, then hold `ASSIGN` and turn a KNOB — the KNOB LED lights when assigned. |
| **PANEL SPLIT** | Splits the 18 KNOBS into four groups, one per slot. |
| **OCT SHIFT** (keyboard version) | Transposes the keyboard in octave steps; saved with the patch. |

### Knob / morph assignment in the Editor

| Task | How |
| :--- | :--- |
| Assign a KNOB | `right[PC]/Ctrl[Mac]`-click the parameter → `Knob` → pick a knob. The bottom of the same popup also assigns `Pedal`, `Aftertouch` and the `On/Off switch`. |
| De-assign a KNOB | `Disable` at the bottom of the knob popup, or oversassign a different knob. |
| Assign a MIDI controller | Same popup → `MIDI controller` → predefined controller or `Other`. |
| Assign a Morph group | Click a Morph group knob in the toolbar (blue frame), then double-click the parameter. |
| Set the Morph range | `Ctrl[PC]/Alt[Mac]`-drag on the knob (a coloured sector appears), or double-click the parameter and drag, or use `+`/`-` with Ctrl/Alt on the focused parameter. For selector switches, Ctrl/Alt-click the *last* step to be morphed. |

Morph ranges always start at the parameter's current value; the parameter↔range relationship stays fixed even if the value is moved afterwards. Up to **25 parameters** can be shared across the four morph groups.

**F-keys:** F5 = morph ranges, F7 = morph group assignment, F9 = MIDI controller assignments, F12 = current controller values; F5–F12 also give read-outs of parameter settings and knob assignments in hintboxes.

### Patch settings (`PATCH/LOAD > Patch Settings`, or Editor `Patch|Patch Settings`)

| Setting | Values / behaviour |
| :--- | :--- |
| Voices (requested polyphony) | 1–32 as far as Sound engine load allows; actual count shown in the display/toolbar |
| Velocity range | Lowest/highest velocity; the patch only sounds within this range |
| Keyboard range | Lowest/highest key; the patch only responds within this range |
| Pedal mode | `Sustain pedal` or `On/Off switch` — as a switch it must be assigned to a module parameter |
| **Bend range** | **0–24 semitones**; added to Note outputs of the Keyboard modules and to the KBT parameter, so oscillators/LFOs/filters using KBT follow pitch bend |
| Portamento | `Normal` (always active) or `Auto` (legato only) + Time; a Time of 0 = off. **Only available for 1-voice (monophonic) patches** — for polyphonic portamento use the Portamento modules |
| Octave shift | Saved with the patch; active only on keyboard-version Modulars |
| Voice retrig | Retrigger behaviour for monophonic patches, selectable separately for Poly and Common Voice Areas |
| Resources used | Displays Sound engine usage (Poly Voice Area and Common Voice Area cycles); PVA cycles = toolbar "Load", PVA+CVA = "Σ Load" — the figure that usually runs out first |

### Synth settings (apply to all four slots)

Per-slot MIDI channel and MIDI active, MIDI clock source/rate, Global Sync, Master Tune (**±100 cents**; only master oscillators are affected — an unconnected slave keeps its tuning), Knob Mode (`Immediate` or `Hook`), Pedal polarity, Program Change send/receive, Keyboard Mode, Local Off, LEDs Active (disables module LEDs to save computer power), MIDI Velocity Scale, Synth name, Memory Protect.

**Important:** changes made in the Editor's Synth Settings dialog are **not** saved with patch data — you must use `Save Synth Settings` on the synth (Micro Modular stores them automatically).

### Patch/store utilities

| Command | Effect |
| :--- | :--- |
| `File|New` → choose slot or `Local` | New patch; `Local` = off-line editing without a slot (can be downloaded later) |
| `Patch|Download To Slot` | Downloads the Editor patch to a chosen slot (overwrites it) |
| `File|Save` / `Save As` / `Save All` | Save patches to disk as `.pch` (on a Mac, type the extension manually so PC Editors can read it) |
| `Save In Synth` | Saves the active/selected slot's patch to any bank (1–9) and location (1–99) |
| `Upload Active Slot` | Uploads the synth's active slot patch into a new Editor patch window (recycles the previous window) |
| `Send Controller Snapshot` | Sends all assigned controller values on the synth's MIDI OUT (not PC OUT) |
| Bank Upload / Bank Download | Uploads a whole bank to disk as individual patch files plus a `.pchList` file, or downloads a bank/folder back. **Do not save several bank files in the same folder** — duplicate patch names get renamed and confuse later downloads. Folders with more than 99 patches: the overflow is ignored. |

## 7. Complete Manual Reference

### 1. Introduction

Welcome / about the Nord Modular system: the synth is a modular in software form — you build patches visually in the Editor and the hardware does the processing. The manual explains Editor handling conventions for PC and Macintosh (right-click vs Ctrl-click, `[PC]`/`[Mac]` markers), how to read it in Adobe Acrobat Reader, the Windows 95/98/NT4.0 and Mac OS 8.6 environment assumptions, and Clavia's internet presence.

### 2. Overview

Front panel (left/right sections), rear panel, and the corresponding Micro Modular panels — all reproduced in §2 of this document. Key panel concepts: MASTER VOLUME covers OUT 1–4 plus headphones; PANEL SPLIT divides the 18 knobs across slots; the DISPLAY shows patch name and per-slot voice counts; the slot buttons select/activate patches; NAVIGATOR + ROTARY DIAL provide front-panel editing.

### 3. Getting started

Editor system requirements: PC Windows 95/98/NT4.0 (Pentium 133 MHz+) or Macintosh PowerPC Mac OS 8.6+ (120 MHz+), CD-ROM drive and mouse, MIDI interface with drivers, minimum 800×600 (1024×768 recommended), 16-bit colour; Mac requires **OMS** installed and active. The computer has nothing to do with sound processing.

Installation on PC (`d:\Modular3.exe`, install into `Program Files\Clavia`), on Mac (drag `Modular Editor 3.0`, `Modular Update 3.0`, `Micro Update 3.0` to the hard disk and run the update for your model). Starting up: make all audio connections first, connect the computer to **both PC IN and PC OUT**, then power up. The chapter also covers **USB MIDI interfaces**, multiport MIDI interfaces, Macintosh/OMS configuration, the sound system, launching the Editor, the PC help files, loading a patch from internal memory (Modular and Micro Modular), creating a patch from scratch, and other useful Editor functions (remove cables, move modules, delete modules, put a parameter in focus, edit a factory patch).

### 4. Basic functions

**Signal types:** audio signals use **red** connectors; **logic signals** use yellow connectors (see "Logic signals, yellow connectors"). Control signals carry values in units, ±64 nominal.

**Pitch modulation vs FM:** a signal into a Pitch input shifts pitch in the note scale (equal semitone shifts), while a signal into an **FM input** modulates linearly in frequency (equal Hz shifts either side of the fundamental). Both are illustrated with an A4 example.

**Sync:** an oscillator with a Sync input is forced to restart whenever the modulating wave rises above 0 — pitch locks to the modulator, and the oscillator's own pitch then controls timbre rather than pitch.

**Maximum modulation:** ±64 units from the set value, except filter frequencies with mod inputs (±128 units). Modulation is summed across all inputs — the Master Oscillator example shows pitch freezing at +64 semitones of total modulation, after which positive modulation has no effect (useful for one-directional LFO effects).

**KNOBS and controllers:** 18 KNOBS (3 + 1 button on Micro Modular) plus control/on-off pedals (not on Micro Modular) are modulation sources assignable to almost any parameter; two assignment methods are documented (Editor popup, or EDIT + hold ASSIGN + turn a knob). KNOB LEDs light when assigned.

**MIDI controllers:** assignment, transmission on edit, 119 controllers, controller #32/#64 exclusions, de-assignment, and the "knobs as pure MIDI controllers" trick (assign knob → parameter of an unused module, e.g. `Constant`, → assign that parameter to a controller). MIDI channel comes from the Synth Settings.

**Morph groups:** four groups, up to 25 parameters, one control source each (KNOB, pedal, MIDI controller, MIDI note value or keyboard velocity), with range editing described step by step.

**Voices:** a patch can request 1–32 voices if Sound engine power allows; the polyphonic part must be built in the Poly Voice Area.

**Slots, patches, poly/common areas:** four slots (A–D) holding one patch each; patches can be stored in internal memory (several hundred on Nord Modular, **99 locations** on Micro Modular) and played with no computer attached; a patch splits into **Poly Voice Area** (per-voice modules) and **Common Voice Area** (acts on the voice sum, saves load); only two audio signals cross from Poly to Common, one-way. Creating, downloading and storing patches (including the `.pch` extension rule) is covered here, as are the slot buttons, MIDI TRIG LED (rack version), slot voices, multitimbral playing, and MIDI clock/global sync/local/patch settings summaries.

**Editor windows and F-keys:** patch window with Poly/Common areas, toolbar (bend range, portamento, load meters), and the F5–F12 read-out helpers.

### 5. Panel reference

The synth's own menus: **SYNTH settings** (MIDI channel per slot, MIDI active, MIDI clock, Global Sync, Local, Program Change, Keyboard Mode, Pedal polarity, Knob Mode, LEDs Active, MIDI Velocity Scale, MIDI channels, Synth name, Memory Protect) and **PATCH settings** (velocity range, keyboard range, pedal mode, bend range 0–24, portamento, octave shift, voice retrig, resources used). Also: Edit mode, Patch/Load operations, storing patches, saving synth settings, and the Micro Modular's knob/button functions (SHIFT, Volume, 1/Master Tune, 2/MIDI Channel, 3/Patch Selector).

### 6. Editor reference

Menus, dialogs and windows of the Editor: file/patch/synth menus, download-to-slot, save-in-synth, synth settings, keyboard floater, patch settings, the toolbar read-outs (Bend r., Porta., Load, Σ Load), naming, and all assignment dialogs (knob, controller, morph). Patch settings are reproduced in §6 of this document.

### 7. Module reference — module index

Ten module groups, accessed via toolbar tabs. Modules are identified by illustrations; hovering shows a description plus the **Load** (Sound engine cost, PC version only). Parameter/port names below are as printed in the manual; per-parameter ranges live in the source manual's module pages (pp. 89–210).

**IN/OUT GROUP**

| Module | Parameters / ports |
| :--- | :--- |
| KEYBOARD | Note (pitch + pitch bend, E4/MIDI 64 = 0 units, note 0 = −64, note 127 = +63, bipolar), Gate (logic, +64), Vel (unipolar), Rel Vel (unipolar) — hardwired to every KBT control |
| KEYBOARDPATCH | Latest Note, Patch Gate, Latest Vel On, Latest Rel Vel |
| MIDIGLOBAL | Clock (24 pulses/quarter note), Sync (divided by Global Sync), Active (Start/Stop/Continue) |
| AUDIOIN | +6 dB, Outputs L/R — line inputs L/R; max twice per patch |
| POLYAREAIN | Outputs L/R — the two signals crossing from Poly to Common Area; once per patch |
| 1 OUTPUT | Dest, M, Mix, Level |
| 2 OUTPUTS | Destination, M, Mix Bus L/R, Level |
| 4 OUTPUTS | Mix Bus, Level |
| NOTEDETECT | Note knob, Outputs |
| KEYBSPLIT | Lower, Upper, Note/Gate/Vel inputs and outputs |

**OSCILLATOR GROUP** — master oscillators (more parameters, more load) and slave oscillators (pitch controlled from a master); all except Master Osc produce a constant sound and need an envelope.

| Module | Parameters / ports |
| :--- | :--- |
| MASTEROSC | Slv output, display box, Coarse, Fine, Pitch mod inputs [Att. II], KBT |
| OSCA | Freq display, Slv output, Coarse, Fine, KBT, Pitch mod inputs [Att. II], FMA mod input [Att. II], Sync input, PWidth, Pulse Width mod input [Att. I], waveform selectors, M, Output |
| OSCB | Freq display, Slv output, Coarse, Fine, KBT, Pitch mod inputs [Att. II], FMA mod input [Att. II], PWIDTH mod input [Att. I], waveform selectors, M, Out |
| OSCC | Freq display, Slv output, Coarse, Fine, Pitch mod input [Att. II], AM mod input, FMA mod input [Att. II], KBT, M, Out |
| SPECTRALOSC | Freq display, Slv output, Coarse, Fine, Pitch mod inputs, FMA mod input, KBT, Spectral shape, Partials, M, Out |
| FORMANTOSC | Freq display, Coarse, Fine, Pitch mod inputs, Timbre, Slv output, KBT, M, Out |
| OSCSLVA–E | Mst input, display box, Partials, Detune, Fine, + waveform selectors / PW mod [Att. I] / AM input / FMA mod input [Att. II], M, Out |
| OSCSINEBANK | Display boxes, partial selectors, tune & fine, M, AM input, Level, Mst input, Sync input, Mix in, Out |
| OSCSLVFM | Mst input, display box, Partials, Detune, Fine, Sync input, FMB mod input [Att. II], −3 OCT, M, Out |
| NOISE | White/Colored, Out |
| PERCOSC | Amp input, Trig input, Click, Decay, display box, Pitch, Fine, Pitch mod input [Att. II], Punch, M, Out |
| DRUMSYNTH | Trig, Vel mod input, Pitch mod input, master & slave display boxes/knobs, Noise filter (Res, Swp, Dcy, HP/BP/LP), Bend (Amt, Dcy), Click, Noise, Preset, M, Out |

**LFO GROUP** — master LFOs (more parameters) and slave LFOs (pitch controllable from a master); outputs swing −64…+64 units; also contains clock generators.

| Module | Parameters / ports |
| :--- | :--- |
| LFOA | Rst input, Slv output, Rate display, Rate, Rate mod input [Att. II], Mono, Hi/Lo/Sub, Phase, Graph, KBT, waveform selectors, M, Out |
| LFOB | Rst input, Slv output, Rate display, Rate, Rate mod input [Att. II], waveform selectors, M, Out |
| LFOC | Rst input, Slv output, Rate display, Rate, Rate mod input [Att. II], waveform selectors, M, Out |
| LFOSLVA–E | Mst input, Rate display, Rate, waveform/phase selectors, M, Out |

**ENVELOPE GROUP**

| Module | Parameters / ports |
| :--- | :--- |
| ADSR-ENV | Gate input, Retrig input, Amp input, Attack characteristics buttons, Invert, A, D, S, R, Graph, Input (envelope output), Output |
| AD-ENV | Gate/Trig selector, Gate/Trig input, Amp input, Attack, DCY, Graph, Input, Envelope output, Output |
| MOD-ENV | Amp input, Gate input, Retrig input, A, D, S, R, A/D/S/R control inputs [Att. I], Graph, Invert, Input, Envelope output, Output |
| AHD-ENV | Trig input, Amp input, A, H, D, A/H/D control inputs [Att. I], Graph, Input, Envelope output, Output |
| MULTI-ENV | Gate input, Amp input, bipolar linear / unipolar exponential / unipolar linear buttons, L1-L4, T1-T5, Graph, Sustain, Input, Env output, Output |
| ENVFOLLOWER | ATK, REL, Input, Output |

**FILTER GROUP** — from traditional LP/HP/BP to complex offerings; most are dynamically controllable.

| Module | Nature |
| :--- | :--- |
| FILTERA, FILTERB, FILTERC, FILTERD, FILTERE, FILTERF | The six multimode/character filter modules |
| FILTER SELECTOR | Switches between filter types |
| VOCODER | Vocoder filter module |
| FILTER BANK | Bank of filters |
| EQMID, EQSHELVING | Parametric mid EQ and shelving EQ |

**MIXER GROUP**

| Module | Parameters / ports |
| :--- | :--- |
| 3 INPUTS MIXER | Inputs, Output |
| 8 INPUTS MIXER | Inputs, −6 dB, Output |
| GAINCONTROL | Control input, Unipolar button, Input, Output |
| X-FADE | X-fade modulation input [Att. I], 1/2 knob, Input 1 & 2, Output |
| PAN | Pan modulation input [Att. I], L/R knob, Input, L/R outputs |
| 1TO2FADE | Fade, Input, Output 1 and 2 |
| 2TO1FADE | Fade, Input 1 and 2, Output |
| LEVMULT | Uni, Gain control, display box, Input, Output |
| LEVADD | Uni, Offset control, display box, Input, Output |
| ONOFF | On, Input, Output |
| 4-1SWITCH | Inputs, input selector, M, Output |
| 1-4SWITCH | Input, output selector, M, Output |
| AMPLIFIER | Amplification knob, display box, Input, Output |

**AUDIO MODIFIER GROUP** — shapers and effects for audio signals (usable on control signals too).

| Module | Parameters / ports |
| :--- | :--- |
| CLIP | Sym, modulation input [Att. I], Clip, Graph, In, Out |
| OVERDRIVE | modulation input [Att. I], Overdrive, Graph, In, Out |
| WAVEWRAPPER | modulation input [Att. I], Wrap, Graph, In, Out |
| QUANTIZER | display box, Bits, In, Out |
| DELAY | modulation input [Att. I], display box, Time knob, In, 2.65 ms output, Output |
| SAMPLE&HOLD | Trig input, Input, Out |
| DIODE | selector, In, Out |
| STEREOCHORUS | Detune, Amount, In, B, L/R outputs |
| PHASER | Rate display, Rate, Depth, LFO, Center freq display, Center freq, Center freq mod input [Att. I], Feedbk, Peaks, Graph, Spread, Spread mod input [Att. I], Input, B, Output |
| INVLEVSHIFT | Inv, Bipolar, Unipolar negative, Unipolar positive, Input, Output |
| SHAPER | Shape buttons, In, Out |
| RINGMOD | Mod depth input [Att. I], 0/AM/RM, Mod, In, Out |
| DIGITIZER | Quant off, Bits display, Bits, Sample display, Sample off, Sample rate mod input [Att. I], Rate, In, Out |
| COMPRESSOR | Input L/R, Side chain/Act/Mon, Graph, gain reduction indicator, Lim active, Attack, Release, Thresh., Ratio, Ref lvl, Limiter, B, Output L/R |
| EXPANDER | Input L/R, Side chain/Act/Mon, Graph, gain reduction indicator, Gate active, Attack, Release, Thresh., Ratio, Gate, Hold, B, Output L/R |

**CONTROL MODIFIER GROUP**

| Module | Parameters / ports |
| :--- | :--- |
| CONSTANT | Uni, display box, control signal knob, Output |
| SMOOTH | display box, Time knob, Input, Output |
| PORTAMENTOA | Time, In, On, Output |
| PORTAMENTOB | Time, JMP, In, Output |
| NOTESCALER | display box, Range knob, In, Output |
| NOTEQUANT | Range display, Range knob, Notes display, Notes, In, Out |
| KEYQUANT | Notes, Range display, Range knob, Cont, In, Out |
| PARTIALGEN | Range display, Range knob, Input, Out |
| CONTROLMIXER | Lin, Inv switches, inputs and knobs, Output |
| NOTEVELSCAL | Vel, Note, Vel sens [Att. I], L gain, Brk pnt, R gain, Graph, Output |

**LOGIC GROUP** — modulate and generate logic (yellow) signals.

| Module | Parameters / ports |
| :--- | :--- |
| POSEDGEDELAY | display box, Time knob, Input, Output |
| NEGEDGEDELAY | display box, Time knob, Input, Output |
| PULSE | display box, Time knob, Input, Output |
| LOGICDELAY | display box, Time knob, Input, Output |
| LOGICINV | Input, Output |
| LOGICPROC | Condition buttons, Inputs, Output |
| COMPARELEV | display box, Level limit knob, A, Out |
| COMPAREAB | A, B, A>=B |
| CLKDIV | Clock, Rst, Divider display, Divider, Output |
| CLKDIVFIX | MIDI CL, Rst, 8, T8, 16 |

**SEQUENCER GROUP** — 16-step sequencers that can be linked and clocked from modules or MIDI clock; their performance is **not** transmitted at MIDI output.

| Module | Parameters / ports |
| :--- | :--- |
| EVENTSEQ | Clk, Rst, SNC, Clr, Loop button, Step, Link, trigger buttons, G buttons, Out |
| CTRLSEQ | Clk, Rst, SNC, Loop, Step, Clr, Rnd, Sliders, Link, Uni, Out |
| NOTESEQA | Clk, Rst, SNC, Clr, Loop, Step, record button, Stop, < >, Sliders, Link, GClk, Out |
| NOTESEQB | Clk, Rst, Clr, Rnd, SNC, Loop, Step, record button, Stop, < >, control-signal arrow buttons, grid-position scroll bar, Link, GClk, Out |

**Sequencing examples** (end of the chapter): general information, **parallel** vs **serial** connection of sequencers, mixing different time signatures, and **synchronizing sequencers in different patches to each other** (requires Global Sync → Sync → every sequencer's Rst).

### 8. Synthesis basics

A theory chapter for patching from first principles: subtractive synthesis (oscillator → filter → amplifier with envelopes and LFOs), "modules — the building blocks", oscillator types and waveforms, **filter types**, **keyboard tracking (KBT)**, envelopes (ADSR segments and behaviour), LFOs, and sequencer theory. It exists so that the module reference can be read as a system rather than a list of parts.

### 9. Appendix

Troubleshooting (editor/synth communication problems on PC and Macintosh, running the Editor alongside other MIDI applications, "MIDI in background" in OMS setup), the **MIDI implementation chart** (§5 of this document), and the index. Headroom and a multi-patch example are covered earlier in the appendix material.






