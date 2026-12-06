---
device_id: "native_instruments_traktor_kontrol_x1"
manufacturer: "Native Instruments"
model: "Traktor Kontrol X1"
manual_version: "Reference Manual (English, 39 pp)"
---

## 1. Architecture & Signal Flow

The TRAKTOR KONTROL X1 is a **two-deck DJ controller with no audio path**: two FX
control sections, a browse/load section, a loop section and a transport section,
all sending control data to the host over a single USB connection. Audio comes from
whatever interface TRAKTOR is configured to use - never from this unit.

It has **two mutually available modes** (p14-15):

- **Native NHL mode** - the default with TRAKTOR 1.2.3 or later. The unit talks to
  TRAKTOR over USB using Native Instruments' proprietary NHL protocol, which
  "features high resolution translation of the TRAKTOR KONTROL X1 knobs superior to
  MIDI". The mappings live in a `.tsi` file and are edited in TRAKTOR's Controller
  Manager.
- **MIDI mode** - reached by holding **SHIFT** and pressing **HOTCUE** (HOTCUE then
  stays lit green). The unit "will transmit MIDI data like a normal MIDI controller"
  through a **virtual MIDI port provided by the TRAKTOR KONTROL X1 driver**. In this
  mode the green HOTCUE button is an indicator only.

The two modes may be used simultaneously - NHL for TRAKTOR, MIDI for other software
or hardware - and MIDI mode can be switched off entirely in TRAKTOR's preferences.

## 2. Physical I/O & Electrical Specs

The manual prints **two** items on the back panel (p14) and no specification table
at all:

| Item | Detail |
| :--- | :--- |
| USB socket | The only connector. A single cable carries both control data and power. |
| Kensington lock slot | A physical security slot, not a signal connector. |

- **Power comes from the USB port**; there is no DC input, no battery and no mains
  inlet anywhere in the manual.
- The manual asks for a **USB 2.0 port**, connected **directly** to the computer
  ("Make sure you are connecting directly to an USB port of the computer and not
  through an USB hub", p30). A **powered USB 2.0 hub** is offered as a fix when
  connection problems occur, not as the normal arrangement.
- It asks for "a cable bearing the official USB logo" (p29) but prints **no
  connector type** - the text says only "USB socket". The socket is a **USB Type B**,
  owner-confirmed on 2026-12-06.
- **No dimensions, no weight and no power-consumption figure are printed** anywhere
  in the 39 pages.

## 3. Sync, Clock & MIDI Routing Rules

- **No 5-pin DIN MIDI, no MIDI THRU** and therefore nothing to forward: the unit can
  never close a MIDI loop.
- **No MIDI clock** transmit or receive and **no program change** are documented, so
  the X1 is never a clock master or follower in a rig.
- The only MIDI path is the **virtual MIDI port the driver exposes to the operating
  system** while the unit is in MIDI mode (p15). That is a host-side port, not a
  chassis connector.
- **The MIDI channel and CC numbers of individual controls are set in the Native
  Instruments Controller Editor**, not on the unit and not in this manual (p15):
  "To customize the TRAKTOR KONTROL X1's MIDI properties, such as MIDI channel or CC
  numbers of its individual controls, Native Instruments has included the Controller
  Editor."
- In NHL mode the data is not MIDI at all, so a rig that expects ordinary MIDI must
  switch the unit to MIDI mode first.

## 4. MIDI CC & NRPN Reference Table

**The manual prints no CC table in text.** Two tables exist in the appendix and both
are **page-sized graphics**, which is why `CC` appears nowhere in the extracted text:

- **10.4.1 Basic MIDI Mapping** (p38)
- **10.4.2 MIDI Mapping with SHIFT Button** (p39)

Rendered and read by OCR for this manual, the two graphics are laid out as a picture
of the hardware in **four columns - deck A FX 1, deck A FX 2, deck B FX 1, deck B
FX 2** - with the row labels `ON`, `FX 1`/`FX 2`, `HOTCUE`, `OUT`, `BEAT`/`BEAT +`,
`CUE | REL`, `CUP | ABS` and `PLAY`/`SYNC`. The values run **CC 0-43** in 10.4.1 and
**CC 44-87** in 10.4.2.

**No control-to-CC pairing is recorded from that OCR, deliberately.** The numbers sit
above the labels in a drawing, so which control owns which number cannot be read off
the page with certainty - and a CC number is exactly the kind of fact this project
refuses to guess. The Controller Editor is the authority (p15), and the mapping is
editable there anyway.

There is **no NRPN table** and no implementation chart anywhere in the manual.

## 5. MIDI Implementation Matrix

| Function                | Transmitted | Recognized | Remarks                                                                                     |
| :---------------------- | :---------- | :--------- | :------------------------------------------------------------------------------------------ |
| Proprietary NHL         | Yes         | Yes        | Default mode with TRAKTOR 1.2.3+; high-resolution, "superior to MIDI". Not a MIDI protocol.  |
| USB MIDI (virtual port) | Yes         | Yes        | MIDI mode only (SHIFT + HOTCUE); requires the TRAKTOR KONTROL X1 driver.                     |
| Control changes         | Yes         | -          | Default numbers are printed only as graphics; assignable in the Controller Editor.           |
| Program change          | -           | -          | Not documented.                                                                             |
| MIDI clock              | -           | -          | Not documented.                                                                             |
| 5-pin DIN / MIDI THRU   | -           | -          | No DIN ports and no thru.                                                                    |

## 6. Global Settings & Key Button Combos

- **SHIFT** unlocks a second function on every button ("Primary functions are direct,
  just press the desired button. To access the secondary functions, hold SHIFT",
  p16).
- **SHIFT + HOTCUE** switches to MIDI mode (HOTCUE lit green). This can be disabled.
- TRAKTOR's **Preferences > Traktor Kontrol X1** page (p27-28) holds, in the
  software rather than in the unit:
  - `Effect Knobs - Recalibrate`: drives a routine that turns all eight analog knobs
    left, right and centre to recalibrate their absolute range when they drift.
  - `LEDs - On-State/Off-State Brightness`: on- and off-state intensity, adjustable
    separately.
  - `Page/Layer Switches - Shift/Hotcue`: changes SHIFT and HOTCUE from a **Hold
    (Gate)** to a **Toggle** action.
  - `MIDI Mode`: the checkbox that enables the SHIFT+HOTCUE switch to MIDI mode.
  - `Restore Default`: restores the mappings; changes take effect after closing
    Preferences or reconnecting the unit.
  - `Two Controllers`: assigns each of two X1 units a TRAKTOR deck pair; `Swap`
    performs a 1:1 exchange of their mappings.
- The manual also documents an optional **carrying case/performance stand** (p12).

## 7. Complete Manual Reference

Source: `manuals/raw/Traktor Kontrol X1 Manual English.md` - the TRAKTOR KONTROL X1
Reference Manual (English, 39 pp), which carries a real text layer, so it was
ingested with Docling and **no OCR** (`python tools/ingest_manual.py
"pdfs_to_process/Traktor Kontrol X1 Manual English.pdf"`). Only the two appendix
mapping tables (p38-39) are graphics, and they were read by rendering those pages
and running EasyOCR on them.

Page map: Welcome p6; Safety Considerations p7-8; Minimum System Requirements p9;
Installation p10-11; Hardware and Modes p12-16 (back panel p14, MIDI mode p15);
Using the X1 with TRAKTOR p17-26; Preferences p27-28; Troubleshooting p29-31
(USB troubleshooting p30); Getting Help p32; Appendix - default TRAKTOR mapping
tables p33-37 and default MIDI mapping p38-39.

What the manual does not state: the **USB connector type** (only "USB socket"), any
dimensions, weight or power consumption, any CC number in text, the factory state of
the MIDI-mode checkbox, and the number of virtual MIDI ports the driver exposes.

