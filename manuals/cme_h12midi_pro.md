---
device_id: "cme_h12midi_pro"
manufacturer: "CME"
model: "H12MIDI PRO"
manual_version: "V07b (English)"
---

## 1. Architecture & Signal Flow

H12MIDI PRO is a **USB dual-role TRS MIDI interface and standalone MIDI router / mapper / filter**. It is not a
sound generator: there is no audio path, no CV and no clock source.

```text
                       +----------------------------------+
  6x USB-C HOST 1-6    |                                  |   6x TRS MIDI OUT (Type A/B, per port)
  (16 in / 16 out      |  ROUTER -> MAPPER -> FILTER      |------------------------------>
   via a hub)          |  held in 6 presets, in memory    |
  1x USB-C CLIENT      |                                  |   6x TRS MIDI IN (auto Type A/B)
  (8 in / 8 out)       |                                  |<------------------------------
                       +----------------------------------+
                                   |  DC 9 V socket
```

- **Router** - every input port can be checked into any output port (a source -> destination matrix). Channels are
  not part of a route.
- **Mapper** - reassigns a selected input message to a custom output (source and destination message type, MIDI
  channel, value 1 and 2). A single message can also be blocked from the mapper ("Filter message").
- **Filter** - blocks a MIDI channel or a message class **per input or output port**; "when a MIDI channel is
  selected, all messages on that channel will be blocked".
- Router, mapper and filter settings are written through HxMIDI Tools and **stored in the unit's internal
  memory**, so all three run standalone with no computer attached.
- Port accounting as printed: **16-in / 16-out virtual USB MIDI host ports** behind the six USB-C host jacks,
  **8-in / 8-out virtual USB MIDI client ports**, and **6-in / 6-out TRS MIDI**. CME states "up to 480 MIDI
  channels" - that is 30 port directions x 16 channels, not one 480-channel stream.
- **6 user presets**; in the factory state all six are identical. The unit never generates MIDI clock (see Â§3).

## 2. Physical I/O & Electrical Specs

**Connectors (as printed):** 6 x USB-C (Host), 1 x USB-C (Client), 6 x 3.5 mm (1/8") TRS MIDI inputs and outputs
(compatible with Type A/B), 1 x DC power socket (external 9 V adapter **not included**).

**Buttons and indicators:** 1 x Presets, 1 x Panic, 1 x Standby. 6 USB-C host LEDs, 12 TRS MIDI LEDs (six red at
the inputs, six green at the outputs), 1 client LED (orange), 6 preset LEDs (blue), plus a standby indicator.

**TRS MIDI polarity**

- **Inputs auto-detect Type A or Type B.** No configuration exists.
- **Outputs are selectable A/B per port** ("the TRS MIDI Out ports can be selected as TRS MIDI Type-A/B using the
  free HxMIDI Tools software; the default is Type-A"; the settings page is "TRS Types - configure the wiring types
  of the 6 TRS MIDI OUT respectively"). So this is a **per-port** option, not a global switch.

**Power**

- Two sources: the **USB-C client port** (5 V from a computer, charger or power bank) or the **DC 9 V socket**.
- DC barrel: **5.5 mm x 2.1 mm, centre negative / outer positive**, 500 mA minimum up to 3 A maximum depending on
  the attached USB devices. The adapter is not part of the package.
- No power switch: the unit starts as soon as power is applied. Power consumption 1.6 W.
- Each USB-C host port supplies up to **500 mA** (USB 2.0), **3 A in total** across all six. Above 500 mA on one
  port, the internal protection circuit cuts that port's power until the device is removed. Above 3 A total, CME
  requires a self-powered hub.
- The **Standby** button (>3 s) stops power to the six host ports; pressing it again resumes. Auto-sleep and
  wake-on-USB are configured in the software.

**Virtual port names on the computer** (8 in / 8 out, class compliant, no driver):

| macOS | Windows |
| :--- | :--- |
| `H12MIDI-Pro Port 1` â€¦ `Port 8` (in and out) | `H12MIDI-Pro`, then `MIDIIN2 (H12MIDI-Pro)` â€¦ `MIDIIN8 (H12MIDI-Pro)` and the matching `MIDIOUTâ€¦` |

Windows allows **one application per USB MIDI port**; the workaround the manual gives is to assign a different
H12MIDI Pro client port to each application (HxMIDI Tools itself uses client port 1).

## 3. Sync, Clock & MIDI Routing Rules

**There are no clock-only connectors and the unit never generates clock.** MIDI clock - with transport, MTC, SPP and MPE - is an ordinary message: the router passes it, a filter blocks it, the mapper may transform it. The H12MIDI PRO can therefore follow a rig's clock but cannot be its master, so a rig must declare its clock source elsewhere.

**Routing is a source -> destination matrix; filtering is a per-port mask.** There is no hardware THRU jack: an output carries only what a route sends to it, so "OUT" never implies "what came in goes out". Router, mapper and filter state is stored together in the current preset, and six presets exist.

**Factory default routes (as printed).** All six presets ship identical:

- USB-C Host In 1-16 -> TRS MIDI Out 1-6.
- TRS MIDI In N -> USB-C Virtual Out N (N = 1-6), and TRS MIDI In 1-6 -> USB-C Host Out 1-16.
- USB-C Virtual In N -> TRS MIDI Out N (N = 1-6).
- The USB-C Client ports and the USB-C Host ports have no route between them by default.

**USB-C Host In 1-16 to the USB-C virtual outputs and TRS MIDI Out 1-6:**
|                  | USB-C Virtual Out - 1   | USB-C Virtual Out - 2   | USB-C Virtual Out - 3   | USB-C Virtual Out - 4   | USB-C Virtual Out - 5   | USB-C Virtual Out - 6 7   | USB-C Virtual Out - 8   | MIDI Out - 1   | MIDI Out - 2   | MIDI Out - 3   | MIDI Out - 4   | MIDI Out - 5   | MIDI Out - 6   |
|------------------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|---------------------------|-------------------------|----------------|----------------|----------------|----------------|----------------|----------------|
| USB-C Host In 1  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 2  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 3  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 4  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 5  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 6  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 7  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 8  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 9  |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 10 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 11 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 12 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 13 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 14 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 15 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |
| USB-C Host In 16 |                         |                         |                         |                         |                         |                           |                         | ○              | ○              | ○              | ○              | ○              | ○              |


**TRS MIDI In 1-6 to USB-C Virtual Out 1-8 and USB-C Host Out 1-16:**
|           | USB-C virtual Out - 1   | USB-C virtual Out - 2   | USB-C virtual Out - 3   | USB-C virtual Out - 4   | USB-C virtual Out - 5   | USB-C virtual Out - 6   | USB-C virtual Out - 7   | USB-C virtual Out - 8   | USB-C Host Out - 1~16   |
|-----------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|-------------------------|
| MIDI In 1 | ○                       |                         |                         |                         |                         |                         |                         |                         |                         |
| MIDI In 2 |                         | ○                       |                         |                         |                         |                         |                         |                         |                         |
| MIDI In 3 |                         |                         | ○                       |                         |                         |                         |                         |                         | ○                       |
| MIDI In 4 |                         |                         |                         | ○                       |                         |                         |                         |                         |                         |
| MIDI In 5 |                         |                         |                         |                         | ○                       |                         |                         |                         |                         |
| MIDI In 6 |                         |                         |                         |                         |                         | ○                       |                         |                         |                         |

**USB-C Virtual In 1-8 to TRS MIDI Out 1-6 / USB-C Host Out 1-16:**
|                    | MIDI Out - 1   | MIDI Out - 2   | MIDI Out - 3   | MIDI Out - 4   | MIDI Out - 5   | MIDI Out - 6   | USB-C Host Out - 1~16   |
|--------------------|----------------|----------------|----------------|----------------|----------------|----------------|-------------------------|
| USB-C Virtual In 1 | ○              |                |                |                |                |                |                         |
| USB-C Virtual In 2 |                | ○              |                |                |                |                |                         |
| USB-C Virtual In 3 |                |                | ○              |                |                |                |                         |
| USB-C Virtual In 4 |                |                |                | ○              |                |                |                         |
| USB-C Virtual In 5 |                |                |                |                | ○              |                |                         |
| USB-C Virtual In 6 |                |                |                |                |                | ○              |                         |
| USB-C Virtual In 7 |                |                |                |                |                |                |                         |
| USB-C Virtual In 8 |                |                |                |                |                |                |                         |

## 4. MIDI CC & NRPN Reference Table

**The manual prints no CC or NRPN parameter map and no fixed controller numbers.** H12MIDI PRO is a router, not a
sound generator; its only remote control is preset recall, and that message is user-assigned (see §6). Nothing is
omitted here - there is nothing to list.

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| - | - | (none printed in the manual) | - | - |

## 5. MIDI Implementation Matrix

| Message class | Travels along routes | Filterable per input or output port | Notes |
| :--- | :--- | :--- | :--- |
| Notes (on/off, velocity) | yes | yes - by channel or by message class | the mapper can reassign them |
| Controllers (CC) | yes | yes | the mapper can reassign them |
| Program change | yes | yes | the mapper can reassign it |
| Pitch bend, channel/poly aftertouch | yes | yes | not enumerated in the manual's mapper description |
| SysEx | yes | yes - as a message class | the manual does not enumerate mapper handling |
| MIDI clock, transport, SPP | yes | yes | routed like any message; the unit never generates clock |
| MIDI timecode (MTC) | yes | yes | listed in the specification table |
| MPE | yes | yes | listed in the specification table |

"Travels along routes" always means **when a route and the filters allow it**, never "by default".

## 6. Global Settings & Key Button Combos

### Front-panel controls

- **[Presets] button** - short press steps to the next preset (cyclic; six blue LEDs show the number). Hold >3 s
  restores the *current* preset to its default.
- **[Panic] button** - a quick press sends **All Notes Off on all 16 MIDI channels to all output ports**. Hold
  >3 s and release to restore **all** settings of the unit to the factory state.
- **[Standby] button** - hold >3 s to enter standby (the six USB-C host ports stop supplying power); press again
  to resume. The unit powers on automatically when power is applied - there is no power switch.

### Software settings (HxMIDI Tools)

| Page | What it configures |
| :--- | :--- |
| **MIDI Settings** | which connected device and port is being edited |
| **USB String name** | a distinct name per unit, so several identical CME devices do not collide |
| **Presets** | the MIDI message that switches between the 6 presets remotely |
| **TRS Types** | the wiring type (A/B) of each of the 6 TRS MIDI OUT - the manual's "respectively" |
| **Power** | auto-sleep, and wake-up through the USB port of a computer |
| **Device** | [Start device dump] retrieves USB descriptors of an unrecognised device for CME support |
| **Firmware** | update; CME recommends restarting the unit after an upgrade |
| **View full settings / Reset all to factory defaults** | one overview of filter, mapper and router per port; full reset |

### Platform caveats worth memorising

- **Windows:** one application per USB MIDI port. Assign a different H12MIDI Pro client port to each application
  (HxMIDI Tools itself holds client port 1).
- **Power banks:** disable automatic power-off, or the unit will shut down mid-session.
- **USB host limit:** 16 host ports in total; anything beyond is silently not recognised.
- **Current limit:** 500 mA per host port, 3 A in total; the protection circuit cuts an overloaded port.

## 7. Complete Manual Reference

### Packing list

1. H12MIDI PRO interface
2. USB-C to USB-C cable
3. Quick Start Guide

### What the unit is for

"High-speed USB dual-role TRS MIDI interface" that works as a **USB Host** (plug-and-play USB MIDI devices plus
TRS MIDI devices, selectable Type A/B, bidirectional) and as a **USB client** interface for Mac, Windows, iOS and
Android. All routing, mapping and filtering is stored in the unit, so it also works standalone.

### Connecting it - the manual's three scenarios

1. **Host mode, no computer:** power from a USB charger or DC 9 V; USB MIDI devices into host jacks 1-6 (a hub
   extends this); TRS MIDI IN from another device's OUT/THRU, TRS MIDI OUT to another device's IN. The LED lights
   and the box runs on the preset routing.
2. **Client mode:** the USB-C client port to the computer (several H12MIDI PROs may share a hub), TRS MIDI to the
   gear, then select the H12MIDI PRO ports in the music software.
3. **Standalone router / mapper / filter:** a charger or power bank on the client port, or DC 9 V, and nothing else.

### Host requirements as printed

- **Windows:** XP (SP3) / Vista (SP1) / 7 / 8 / 10 / 11 or later.
- **macOS:** 10.6 or later.
- **iOS:** 5.1 or later (Lightning devices need the Camera Connection Kit / Lightning-to-USB adapter).
- **Android:** 5 or later (an OTG cable may be required).
- Configuration software: macOS, iOS, Windows, Android and Linux Ubuntu; Chrome OS is listed as compatible.

### Specifications (as printed)

| Item | Value |
| :--- | :--- |
| Technology | USB Host and Client, both USB MIDI class (plug and play) |
| Connectors | 6x USB-C (Host), 1x USB-C (Client); 6x 3.5 mm (1/8") TRS MIDI inputs & outputs (compatible with Type-A/B); 1x DC power socket (9 V adapter not included) |
| Ports | 16-in-16-out virtual USB MIDI host ports; 8-in-8-out virtual USB MIDI client ports; 6-in-6-out TRS MIDI ports (selectable Type A/B) |
| LEDs | 6 host, 12 TRS (6 in / 6 out), 1 client, 6 preset |
| Buttons | 1 Presets, 1 Panic, 1 Standby |
| MIDI messages | All messages in the MIDI standard, including notes, controllers, clocks, sysex, MIDI timecode, MPE |
| Wired transmission | "Close to Zero Latency and Zero Jitter" (manufacturer's wording) |
| Power supply | USB-C 5 V from a computer or charger; DC 9 V socket (5.5 mm x 2.1 mm, **centre negative / outer positive**), 500 mA minimum to 3 A maximum depending on attached devices; each host port up to 500 mA |
| Configuration / firmware | via the USB-C client port with HxMIDI Tools (Windows, macOS, iOS, Android over USB) |
| Power consumption | 1.6 W |
| Size | 162 x 60 x 30 mm (6.38 x 2.36 x 1.18 in) |
| Weight | 208 g / 7.34 oz |

### Wireless expansion

Bluetooth MIDI is added by connecting an **external** CME WIDI Uhost (USB-C) or WIDI Jack (TRS MIDI). This model
has no internal WIDI slot.

### Troubleshooting (FAQ)

| Symptom | The manual's checks |
| :--- | :--- |
| No LEDs at all | USB socket or adapter powered; cable; DC polarity; power-bank auto power-off |
| A USB device is not recognised | class-compliant devices only; more than 16 host ports are not recognised; above 3 A use a powered hub |
| The computer receives nothing | correct MIDI input selected in the software; routing and filters in HxMIDI Tools |
| A sound module ignores the computer | same two checks as above |
| Long or disordered notes | **MIDI loopback from custom routing** - check the router, then Panic to send All Notes Off |
| An unrecognised device needs support | [Start device dump] and send the descriptors to CME |

### Support references printed in the manual

`support@cme-pro.com`, `www.cme-pro.com/support/`, TRS Type-A cables: `www.cme-pro.com/trs-midi-cables-type-a/`.


