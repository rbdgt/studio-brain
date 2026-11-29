---
device_id: "iconnectivity_mioxl"
manufacturer: "iConnectivity"
model: "MioXL"
manual_version: "mio X-Series User Guide v2020-04-08 (covers mioXM and mioXL)"
---

## 1. Architecture & Signal Flow

The mioXL is a **1U rack MIDI interface and router**: **8 DIN-MIDI inputs, 12 DIN-MIDI outputs, 10 USB host
ports, one USB device port and one RTP/Network-MIDI port**, with all traffic routed between them by a stored
preset. It generates no sound and terminates no MIDI stream of its own.

**Ports, as the guide describes them:** *"There are 8 DIN-MIDI I/O ports on the front of the mioXL, each carrying
its own unique stream of MIDI data"* and *"the mioXL has a total of 8 DIN-MIDI inputs and 12 outputs"*. The front
panel also carries **4 of the 10 Host Ports**; the rear adds **6 Host Ports**, the further DIN-MIDI ports, the
**RTP/Network MIDI** jack, the **USB-DAW device port** and the **power port**.

**Host ports are dynamic.** *"The Host Ports have no numbers associated with them ... The first USB-MIDI device
plugged in will be assigned HST 1, the second device assigned HST 2, and so on."* Auracle can reserve a number for
a specific device, which is the only way a rig can rely on a host port's identity.

**Presets.** *"Presets are the setup memories (4 on mioXM and 32 on mioXL)"*. A preset stores **Preset Name, MIDI
Routing, MIDI Filters and MIDI Channel Remapping**. Global (non-preset) parameters are **Port Names, USB Host Port
Reservations and RTP/Network MIDI Setup**.

**How it is configured:** on the front panel (touch panel, OLED display, parameter/power knob) or with **Auracle
for X-Series** on a computer, which is where routing is actually drawn. There is no front-panel routing matrix.

## 2. Physical I/O & Electrical Specs

| Connector | Count | Manual's wording |
| :--- | :--- | :--- |
| `DIN-MIDI I/O` | **8 in / 12 out** | 5-pin DIN. *"Data flows into the mioX on MIDI In ports and flows out from the mioX on MIDI Out ports."* |
| `Host Ports` | **10** (4 front, 6 rear) | USB-A sockets for USB-MIDI devices; *"500 mA"* per port, *"3000 mA (3A)"* total on the mioXL. |
| `USB-DAW` (Device Port) | 1 | *"a standard USB Type-B connector ... the mioX will appear on your computer as a USB MIDI interface"*. |
| `RTP / Network MIDI` | 1 | Ethernet-type connector for RTP-MIDI; carries link (yellow) and traffic (green) LEDs. |
| `Power Port` | 1 | See below. |
| `GND` | 1 | Chassis-ground screw, `M3 x 0.5 x 6 mm` pan head. |

**Power adapter, verbatim:** output *"+12V DC, 3A (36W)"*, input *"100V - 240V AC, 50/60 Hz"*, plug *"Center pin
positive 2.5 mm inside diameter 5.5 mm outside diameter 12 mm length"*, model **iConnectivity iCP4**. The guide
insists on the supplied supply.

**Dimensions and weight (mioXL column):** 1U, **19" (483 mm)** wide, **4.72" (120 mm)** deep, height 1.75"
(44.5 mm), **4.02 lbs (1825 g)**.

**Naming ambiguity, recorded:** the guide's front/rear prose is not consistent about which DIN numbers are inputs
and which are outputs - one sentence says DIN 7 and DIN 8 are I/O pairs and DIN 9-12 are output-only, while the
totals are given as **8 in / 12 out**. This file keeps the totals and uses generic `DIN n IN` / `DIN n OUT` labels
rather than claiming a numbering the source does not state consistently.

## 3. Sync, Clock & MIDI Routing Rules

**Every signal path is a preset.** *"Internally, the mioX routes MIDI data between these and all other I/O ports,
as configured by Auracle for X-Series software"* - the same sentence is repeated for DIN, Host, USB-DAW and RTP
ports. There is no fixed thru, no default routing and no THRU jack.

**What a preset holds:** Preset Name, **MIDI Routing**, **MIDI Filters**, **MIDI Channel Remapping**. Filtering
and channel remapping are therefore routing behaviour, not machine-wide settings, and they change with the loaded
preset.

**There is no clock of its own.** The unit neither generates MIDI clock nor terminates one; clock is part of
whichever stream a preset routes. It cannot be a clock master, and whether clock crosses it depends entirely on
the preset.

**Host-port identity depends on order.** Without an Auracle reservation, HST numbers follow plug-in order, so the
same physical device can appear as a different host port after a power cycle - the one thing a saved rig cannot
assume.

## 4. MIDI CC & NRPN Reference Table

**None.** The mioXL is a routing interface: the guide documents no control-change map, no NRPN and no synthesis
parameters. Anything a CC does, it does by being routed to another device - which is the part this class does not
model.

## 5. MIDI Implementation Matrix

The guide prints no MIDI implementation chart. What it states is that the unit forwards whatever a preset routes,
in both directions, on every port type. Since routing is unmodelled here (owner decision, §7), this file claims
**nothing** about which message classes pass, and nothing about clock or program change.

## 6. Global Settings & Key Button Combos

| Group | Item | What the guide says |
| :--- | :--- | :--- |
| Preset memory | 32 presets (mioXL) | Load / save on the front panel or in Auracle; an "edited" indication appears when a preset has unsaved changes |
| Preset parameters | Preset Name, MIDI Routing, MIDI Filters, MIDI Channel Remapping | Saved with the preset |
| Global parameters | Port Names, USB Host Port Reservations, RTP/Network MIDI Setup | Apply to every preset; written immediately when edited in Auracle |
| Naming | Preset names | 1-15 printable ASCII characters |
| Front panel | Touch panel, OLED, Parameter/Power knob | The knob is both a rotary control and the power button |
| Modes | Normal / Bootloader | Bootloader is entered from the front panel for firmware updates |

## 7. Complete Manual Reference

**Source.** `Y:\Gear_Midi_iConnectivity_MioXL\mio+X-Series+User+Guide+v20200408.pdf` (0.67 MB), ingested with
`python tools/ingest_manual.py` (**text layer present, no OCR**) to
`manuals/raw/mio+X-Series+User+Guide+v20200408.md` (641 lines). The same folder holds an *RTP-MIDI Integration
guide for Windows and MacOS*, not summarised here.

**Chapters:** 1 Introduction · 2 Quick Start · 3 Modes of Operation · 4 mioXM hardware · 5 **mioXL hardware** ·
6 Using Presets · 7 Specifications · Appendix A software installation · Appendix B bootloader · Appendix C
resources.

**Deliberately not modelled (owner decision 2026-11-29):** routing, filters and channel remapping. They are three
preset parameters drawn in Auracle, and modelling them faithfully would need the presets themselves - the same
work the H4MIDI needed 15 exports for. The class therefore declares a programmable router with **no** routes, so a
rig containing it reads as unverified rather than silently assuming a path.

**Other gaps:** the DIN input/output numbering is inconsistent in the guide (§2), so no per-socket numbering is
claimed; there is no MIDI implementation chart; the RTP-MIDI companion guide is not summarised.
