---
device_id: "steinberg_cc121"
manufacturer: "Steinberg"
model: "CC121"
manual_version: "Operation Manual (English, 28 pp)"
---

## 1. Architecture & Signal Flow

The CC121 is a **USB-MIDI control surface for Cubase** - Steinberg calls it an
"ADVANCED INTEGRATION CONTROLLER" - not an audio device and not a MIDI
instrument. A 100 mm touch-sensitive motorized fader, a PAN knob, channel and EQ
sections, transport and FUNCTION sections and an AI KNOB send remote-control
messages to the host. No audio path passes through the unit.

The link is **software**: `TOOLS for CC121` installs a **USB-MIDI Driver** and the
**Steinberg CC121 Extension**, and Cubase reaches the unit as the Remote Device
"Steinberg CC121" (Device Setup > Remote Devices). The unit is not class-compliant.

Power is unusual and worth stating plainly: the CC121 is **USB bus-powered**, and
the AC adaptor is an **auxiliary supply for the motorized fader and touch
sensitivity only**. The manual (p8): "Connecting the power adaptor to the CC121
and turning on the power does not supply the CC121 with necessary power; the power
adaptor is merely an auxiliary power source for the motorized fader."

So a CC121 with nothing but a USB cable is a **fully working controller** - it
still drives Cubase. What the adaptor adds is the fader's **motor and its touch
sensitivity**: without it the fader moves by hand and does not detect a hand
(p16, p22). A rig can therefore use this unit with no free wall socket and lose
fader feedback, not control.

## 2. Physical I/O & Electrical Specs

The specification block, verbatim (p24):

|                    |                                                                                                                                                                                                                            |
| :----------------- | :------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------------- |
| Connectors         | USB TO HOST terminal, FOOT SW jack, DC IN jack                                                                                                                                                                             |
| Power Supply       | USB bus-powered: 5V/500mA Power adaptor (for driving the motorized fader): PA-3C, PA-130 or equivalent recommended by Yamaha                                                                                                |
| Power Consumption  | USB bus-powered: 1.5W Power adaptor (for driving the motorized fader): 5W                                                                                                                                                   |
| Dimensions         | 284 x 72 x 185 mm (W x H x D)                                                                                                                                                                                              |
| Weight             | 1.5kg                                                                                                                                                                                                                      |
| Accessories        | Power adaptor (PA-3C, PA-130 or equivalent), USB cable, CD-ROM (TOOLS for CC121), DVD-ROM (Cubase AI), Operation Manual (this book)                                                                                          |

All three jacks are on the **rear panel** (p22), next to the `[STANDBY/ON]`
switch - a switch, not a connector. The manual prints **no** USB connector letter,
**no** FOOT SW jack type, and **no** DC voltage or polarity. It does say "Use an
**AB type** USB cable of 1.5 meters or less" (p9), which fixes the host end as
Type B; the remaining three types were confirmed by the owner on 2026-12-06.

| Jack         | Type                                                        | Notes                                                                                                  |
| :----------- | :---------------------------------------------------------- | :----------------------------------------------------------------------------------------------------- |
| USB TO HOST  | USB Type B (the manual requires an AB cable; owner-confirmed) | To the computer. Bus power arrives here.                                                              |
| FOOT SW      | 1/4-inch TRS (owner-confirmed)                               | Optional foot switch, assignable in Cubase. Connect it before Cubase starts.                           |
| DC IN        | Barrel, 12 V DC centre-positive (owner-confirmed)            | Adaptor only. The manual names PA-3C / PA-130 and warns that a substitute "may result in equipment damage, overheating, or fire". |

Power rules the manual states: **the controller runs on bus power, and only the
fader's motor and touch sensitivity need the adaptor** (p16) - so the surface works
with no adaptor at all; bus power works only when the unit is connected
**directly to the computer or through a self-powered hub** (p8); the DC output
cable should be wrapped round the cable clip (p9); the adaptor may be connected or
disconnected while the switch is ON (p9); a small current still flows in STANDBY
(p9); and you must wait **six seconds or more** between power cycles or USB
replugs (p9).

## 3. Sync, Clock & MIDI Routing Rules

- **No 5-pin DIN MIDI and no MIDI THRU**: there is nothing to forward and no loop
  to close.
- **No MIDI clock** transmit or receive and **no program change** are documented,
  so the unit is never a clock source in a rig.
- The only path is **USB to the host**: a USB-MIDI port carrying the Steinberg
  extension's remote-control protocol, not channel-addressed MIDI.
- Order matters: install Cubase before TOOLS for CC121; connect the foot switch
  before Cubase starts; quit applications before powering the unit on or off;
  exit any power-saving mode before connecting.

## 4. MIDI CC & NRPN Reference Table

**The manual publishes no CC table, no NRPN table and no MIDI implementation
chart.** Control runs over the proprietary `Steinberg CC121 Extension`, so no
control has a documented CC number and none is invented here.

The panel controls are documented **by function only** (pp. 15-21):

| Section   | Controls                                                                                                                              |
| :-------- | :------------------------------------------------------------------------------------------------------------------------------------ |
| Channel   | Fader (100 mm, touch-sensitive, motorized), PAN knob, Mute, Solo, Read Automation, Write Automation, Monitoring, Record Enable, Edit Channel Settings, Edit Instrument, CHANNEL SELECT `<` `>` |
| EQ        | `[Q]`, `[F]` (frequency) and `[G]` (gain) knobs for four bands, `[ON]` per band, `[EQ TYPE]`, `[ALL BYPASS]`                            |
| Transport | Previous, Rewind, Forward, Next, Cycle, Stop, Play, Record                                                                            |
| Function  | `[VALUE]` knob (touch-tone encoder), FUNCTION `[1]`-`[4]`                                                                              |
| AI KNOB   | AI KNOB, `[LOCK]`, `[JOG]`                                                                                                             |

## 5. MIDI Implementation Matrix

| Function                 | Transmitted | Recognized | Remarks                                                                                     |
| :----------------------- | :---------- | :--------- | :------------------------------------------------------------------------------------------ |
| USB MIDI                 | Yes         | Yes        | Requires the Yamaha USB-MIDI Driver plus the Steinberg CC121 Extension; not class-compliant. |
| Control-change messages  | -           | -          | No CC map is documented.                                                                    |
| Program change           | -           | -          | Not documented.                                                                             |
| MIDI clock               | -           | -          | Not documented.                                                                             |
| 5-pin DIN MIDI           | -           | -          | No DIN ports.                                                                               |
| MIDI THRU                | -           | -          | None.                                                                                       |

## 6. Global Settings & Key Button Combos

- **Touch sensitivity (1-8)**: hold **CHANNEL SELECT `<` and `>`** while moving
  `[STANDBY/ON]` from STANDBY to ON. All LEDs light briefly, then some light to
  show the firmware version; the CUBASE READY lamp flashes and the eight
  Channel-section buttons show the stored value. Pressing a button sets that value
  and "store[s] the specified value to the internal memory of the CC121" (p23).
  `1` is the most gradual response, `8` the most sensitive. **No factory value is
  printed.**
- **Bank functions** (FUNCTION section): Studio Control, Monitor Control, User
  Assignable, Metronome Level, Main Mix Volume, CR Volume, CR Phones. Chosen with
  the `[VALUE]` knob, from the CC121 control panel window, or in Cubase's Device
  Setup (`Bank` column).
- **User Assignable**: FUNCTION `[1]`-`[4]` and the foot switch are assigned in
  Cubase's Device Setup (Remote Devices > Steinberg CC121 > User Commands);
  `Reset` returns them to their default.
- **AI KNOB**: follows the mouse pointer; `[LOCK]` pins the parameter; `[JOG]`
  selects Jog / Shuttle / Scrub, and the Jog speed lives in Cubase's pull-down.
- **EQ TYPE mode**: `[EQ TYPE]` enters the per-band shape selection; `[ALL
  BYPASS]` bypasses the EQ; `[ON]` can invert the gain curve.
- Bank function and Jog mode are **working modes**, not stored device settings,
  and command assignments are Cubase project content.

## 7. Complete Manual Reference

Source: `manuals/raw/CC121_OperationManual_en.md` - the CC121 Operation Manual
(English, 28 pp), which carries a real text layer, so it was ingested with Docling
and **no OCR** (`python tools/ingest_manual.py
"pdfs_to_process/CC121_OperationManual_en.pdf"`).

Page map: Introduction and Main Features p6; Package Contents p7; Turning the
Power On and Off p8-9; Software Installation (Cubase AI, then TOOLS for CC121)
p10-13; Starting the CC121 and Cubase p14; The Controls and Connectors p15-22
(rear panel p22); Adjusting the touch sensitivity of the fader p23; Troubleshooting
p24; **Specifications p24**.

What the manual does not state: the USB connector letter (only "AB type cable"),
the FOOT SW jack type, the DC voltage and polarity, any CC or NRPN number, any
implementation chart, the factory touch-sensitivity value, and how many MIDI ports
the driver exposes. The three physical gaps were closed by the owner on
2026-12-06 and are marked as owner facts above, never as printed specifications.
