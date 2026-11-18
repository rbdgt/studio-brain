---
device_id: "cme_h4midi_wc"
manufacturer: "CME"
model: "H4MIDI WC"
manual_version: "V05 (English, v05b)"
---

## 1. Architecture & Signal Flow

H4MIDI WC is a **USB dual-role MIDI interface and standalone MIDI router / mapper / filter**. It is not a sound
generator and it has no audio path at all: every signal is MIDI.

```
USB-A HOST (up to 8 in / 8 out via a hub; 5 V, max 1 A to the device)
        |
2 x 5-pin DIN MIDI IN   --->+                                     +---> 2 x 5-pin DIN MIDI OUT
2 x 5-pin DIN MIDI OUT  <---+        ROUTER / MAPPER / FILTER      +---> USB-C CLIENT (4 in / 4 out)
USB-C (computer, 4x4)   <---+        (HxMIDI Tools, stored         +---> WIDI Core BLE MIDI (optional,
        |                            internally, 4 presets)              16 channels, 1-in-1-out)
        +---> power (5 V USB) or DC 9 V 1 A socket (adapter not included)
```

- **Dual role.** As a **USB host** it powers and talks to plug-and-play USB-MIDI devices (up to 8 in/8 out through
a hub) with no computer present. As a **USB client** it is a class-compliant 4-in/4-out MIDI interface for
macOS, Windows, iOS (via Camera Connection Kit / OTG) and Android.
- **All routing lives in the box.** Router, mapper and filter settings made in HxMIDI Tools are stored in internal
memory, so the unit works standalone; a computer is only needed to change them (or to upgrade firmware).
- **Automatic discovery.** When a USB-MIDI device is recognised on the host port, the H4MIDI WC automatically
routes that port to DIN MIDI 1/2 and to the USB-C port, so a fresh device is immediately playable in both
directions. Custom routing replaces that default.
- **128 MIDI channels** are supported across the ports (the manual states the figure without a per-port breakdown).
- **4 user presets**, recalled from the front button (or remotely by MIDI note / program change / control change,
configured in the software).
- **Optional Bluetooth:** a WIDI Core module in the internal expansion slot adds bi-directional BLE MIDI
(16 channels, 1-in/1-out) with central/peripheral roles and WIDI groups (up to 1-to-4 thru / 4-to-1 merge).
- No audio, no CV, no clock-only ports: word clock does not exist here, and MIDI clock simply passes through the
router like any other message.

## 2. Physical I/O & Electrical Specs

| Item | Detail (as documented) |
| :--- | :--- |
| USB-A host port | 1x, for plug-and-play USB-MIDI class-compliant devices; up to **8 in / 8 out** through a USB hub (a multi-port device counts as its number of virtual ports). Provides power to connected devices: **5 V, max 1 A**. |
| USB-C client port | 1x, to a computer / iOS / Android host; **4 virtual MIDI ports in, 4 out**; class compliant, no driver. Also accepts a plain 5 V USB power supply for standalone use. |
| DIN MIDI OUT 1 / 2 | 2x 5-pin DIN, send MIDI to the MIDI IN of other devices. |
| DIN MIDI IN 1 / 2 | 2x 5-pin DIN, receive from the MIDI OUT or THRU of other devices. |
| DC power socket | 1x, **9 V 1 A** adapter (not included), outer 5.5 mm, **positive outside / negative inside**. |
| Indicators | 11 LEDs total (port activity + preset/WIDI status). WIDI LEDs stay dark until a WIDI Core is fitted. |
| Power consumption | **318 mW**. |
| Size | 140 x 38 x 33 mm (5.51 x 1.50 x 1.30 in). |
| Weight | 102 g (3.6 oz). |
| Power switch | **None** - the unit starts as soon as it is powered. |
| MIDI channel capacity | Up to **128 MIDI channels**. |
| Supplied accessories | H4MIDI WC interface, USB cable, Quick Start Guide. |
| Compatible OS | macOS, iOS, Windows, Android, Linux and Chrome OS (minimum versions in section 7). |

Notes that belong to the electrical layer:

- The **USB-A port can source up to 1 A**. Above that total, the manual requires a **self-powered hub** (or separate
power for the device); a non-powered hub plus a weak supply is called out as a malfunction source.
- Use a power bank with **low-current charging mode and no auto power-save** for standalone operation, otherwise the
unit can be cut off mid-session.
- **Polarity matters:** the DC socket wants positive on the outside, negative on the inner pin. A guitar-pedal
supply with the opposite polarity is the classic way to damage this unit.

### Virtual port names on the computer

macOS **and** iOS:

| MIDI IN Device Name   | MIDI OUT Device Name   |
|-----------------------|------------------------|
| H4MIDI WC Port 1      | H4MIDI WC Port 1       |
| H4MIDI WC Port 2      | H4MIDI WC Port 2       |
| H4MIDI WC Port 3      | H4MIDI WC Port 3       |
| H4MIDI WC Port 4      | H4MIDI WC Port 4       |

Windows:

| MIDI IN Device Name   | MIDI OUT Device Name   |
|-----------------------|------------------------|
| H4MIDI-WC             | H4MIDI-WC              |
| MIDIIN2 (H4MIDI-WC)   | MIDIOUT2 (H4MIDI-WC)   |
| MIDIIN3 (H4MIDI-WC)   | MIDIOUT3 (H4MIDI-WC)   |
| MIDIIN4 (H4MIDI-WC)   | MIDIOUT4 (H4MIDI-WC)   |

## 3. Sync, Clock & MIDI Routing Rules

**There are no clock-only connectors and the unit never generates clock.** MIDI clock (and transport, MTC, SPP) are
ordinary messages that the router passes, filters or blocks like anything else. Whether a rig is clocked by a
DIN master or by a DAW through USB-C is decided by the routing, not by this box.

### The routing model (all configured in HxMIDI Tools, stored in the unit)

| Layer | What it does |
| :--- | :--- |
| **Router** | Views and changes the signal flow of MIDI messages between the unit's ports. |
| **Mapper** | Reassigns (remaps) selected input data so it is output according to custom rules. |
| **Filter** | Blocks selected MIDI message types on a chosen input or output. |
| **Presets** | Four complete user setups; the front button cycles through them. |

- **Settings persist internally.** Router, mapper and filter settings are saved in the device, so it runs
  standalone with no computer attached.
- **Automatic default routing.** A newly recognised USB-MIDI device is auto-routed to DIN MIDI 1/2 and USB-C, which
  makes a fresh device immediately usable - and can create paths you did not draw once a custom setup exists.
- **Reset is destructive.** Hold the preset button for more than 5 s while powered on to return to the factory
  default state; that wipes all routing, mapping and filtering.
- **Remote preset recall** can be enabled by MIDI note, program change or control change in the software's Presets
  page. The numbers are **assigned by the user**; the manual documents none.
- **All Notes Off utility.** The button can be configured to send All Notes Off on 16 MIDI channels to all outputs -
  the documented remedy for hung notes.

### Hazards that matter when designing a rig

- **MIDI loopbacks.** The manual names custom routing as the cause of "long or disordered notes" and recommends the
  factory reset. Any H4MIDI WC routing that feeds an output back into its own input (directly or through other
  gear) is a real fault, exactly like the loops `validation.py` looks for.
- **Windows has no multi-client MIDI.** Only one application at a time may open the virtual ports; a second app has
  to wait until the first releases them.
- **Port-count limit.** Beyond 8 host ports the extra ports are simply not recognised (silent loss, not an error).
- **Power budget.** More than 1 A total on the USB-A port needs a self-powered hub, or devices will misbehave.

### Bluetooth (only with the optional WIDI Core fitted)

- Adds bi-directional **BLE MIDI, 16 channels, 1 in / 1 out**.
- Roles: the module can act as **central** or **peripheral**. Holding the WIDI button for 3 s forces *Force
  Peripheral* (for connecting to a computer or phone) and drops any existing Bluetooth links.
- **Groups:** up to 1-to-4 MIDI thru and 4-to-1 MIDI merge, built in the WIDI App; *Group Auto-Learn* lets a central
  scan and adopt up to four BLE peripherals, including other brands.
- **Pairing caveats:** iOS 16+ auto-pairs and can steal the module from the WIDI App - turn Bluetooth off after
  setup; Windows needs an app with the UWP Bluetooth-MIDI API (Cakewalk, Cubase 12+) or the Korg BLE MIDI driver;
  Android needs a bridge app (MIDI BLE Connect); iOS uses midimittr.
- **Groups exclude phones/tablets/computers:** iOS, Windows 10/11 and Android are not eligible to join a WIDI group;
  on macOS, use *Advertise* in MIDI Studio's Bluetooth configuration.
- Wireless figures from the manual: latency as low as **3 ms** (two units with WIDI Core), range **20 m / 65.6 ft**
  unobstructed. Strong interference (walls, trees, crowded 2.4 GHz) degrades both.

## 4. MIDI CC & NRPN Reference Table

**The manual contains no CC or NRPN parameter map, and no fixed controller numbers.** H4MIDI WC is a router, not a
parameterised instrument: there is nothing to automate with a fixed CC number. What the manual does state:

| CC# | NRPN | Parameter | Range / Values | Section |
| :--- | :--- | :--- | :--- | :--- |
| *(none documented)* | *(none documented)* | No parameter map in the manual | - | - |
| user-assigned | - | Preset recall trigger | Configured in HxMIDI Tools > Presets; MIDI note, program change or control change | Software Settings |
| user-assigned | - | Button sends "All Notes Off" | On/off; sends to all outputs for 16 MIDI channels | Presets button |

Consequences for the studio model:

- Any CC number for this unit would be an invention. If a rig ever needs to recall presets remotely, the number is
  a **setup-level** fact recorded in `setups/<setup_id>.yaml`, not in the device class.
- Filtering is configured per message *type* per port, not per CC number, so "filter CC 74" is expressed as
  "filter controllers on this port".

## 5. MIDI Implementation Matrix

**The manual prints no transmit/receive matrix.** There is no table of message types with o / x marks, so none is
asserted here. The documented statements are:

| Message class | Documented behaviour |
| :--- | :--- |
| Notes (note on/off, velocity) | Pass through the router/mapper/filter; used for preset recall and the All Notes Off utility |
| Controllers (CC) | Pass through; can be filtered per port; usable as a preset-recall trigger |
| Program change | Pass through; usable as a preset-recall trigger |
| MIDI clock, transport, SPP | Pass through as ordinary messages (no clock generation) |
| SysEx | Pass through; the manual lists sysex among supported messages |
| MIDI time code | Listed as supported |
| MPE | Listed as supported |
| Channel count | Up to **128 MIDI channels** across the interface |
| Thru / merge | Only as configured in the router (there is no hardware THRU jack); Bluetooth groups add 1-to-4 thru / 4-to-1 merge |

Because the router is transparent by default, the unit cannot be described as "transmits X, does not receive Y" -
the honest statement is: **everything standard passes unless a filter, mapper or routing rule says otherwise.**

## 6. Global Settings & Key Button Combos

### Power

- **There is no power switch.** Apply USB-C 5 V (computer, charger, power bank) or DC 9 V 1 A and the unit runs.
- The DC socket is **positive outside, negative inside**, 5.5 mm outer diameter; the adapter is not included.
- Standalone, use a power bank with **low-current mode and no auto power-save**, or the unit may power down on its
  own mid-session.

### Front-panel controls

| Control | Behaviour |
| :--- | :--- |
| **Preset button** (short press) | Cycles preset 1 -> 2 -> 3 -> 4 -> 1. All LEDs flash the preset number (preset 2 = two flashes). |
| **Preset button** (hold > 5 s, powered) | **Factory reset**: routing, mapper, filters and presets return to the factory state. |
| **Preset button** (configured) | Can send **All Notes Off** on 16 MIDI channels to all outputs - the documented hung-note remedy. |
| **WIDI button** (hold 3 s, powered) | Forces the WIDI Core into **Force Peripheral** role (computer/phone pairing) and drops existing Bluetooth links. |
| **WIDI button** (hold while powering on) | Resets the WIDI Core to its factory state; the WIDI LED flashes slowly three times to confirm. |

### LED semantics

| LED | Meaning |
| :--- | :--- |
| Port LEDs (green, steady) | Power on. |
| Port LEDs (green, fast flash) | MIDI traffic on that port (IN/OUT direction indicated by the label). |
| WIDI indicator, slow dark blue | BLE started, waiting for a connection. |
| WIDI indicator, solid dark blue | Connected as a Bluetooth **peripheral**. |
| WIDI indicator, turquoise | Connected as a Bluetooth **central**. |
| WIDI indicator, solid green | WIDI Core is in firmware-upgrade mode (use the WIDI App). |
| WIDI LEDs dark | No WIDI Core fitted (normal). |

### Software settings (HxMIDI Tools)

| Page | Purpose |
| :--- | :--- |
| Settings | Pick the CME product and port to configure; **Rescan MIDI** after attaching a new unit; enable remote preset switching. |
| Router | View/edit the signal flow between ports. |
| Mapper | Remap selected input data to custom output rules. |
| Filter | Block chosen message types per input or output. |
| View full settings | One overview of filter, mapper and router settings for every port. |
| Reset all to factory defaults | Same effect as the 5-second button hold. |
| Firmware | Automatic update prompt, or manual update on this page; **restart the unit after upgrading**. |

All of these settings are stored **inside the interface**, which is what makes standalone use possible.

### Platform caveats worth memorising

- **Windows: single client only.** One application at a time may open the virtual ports.
- **macOS/iOS** show four ports named `H4MIDI WC Port 1..4`; **Windows** shows `H4MIDI-WC`, `MIDIIN2..4`,
  `MIDIOUT2..4`.
- **iOS** needs the Camera Connection Kit / Lightning-to-USB adapter; **Android** needs a USB OTG cable.
- **iOS 16+** auto-pairs BLE devices; switch Bluetooth off (or forget the pairing) after configuring, or it will keep
  grabbing the WIDI Core.

## 7. Complete Manual Reference

### Packing list

H4MIDI WC interface; USB cable; Quick Start Guide. The DC adapter and the WIDI Core module are **not** included.

### What the unit is for

The manual positions it as the first USB **dual-role** MIDI interface with expandable wireless Bluetooth MIDI:
USB host for plug-and-play USB-MIDI devices, USB client for computers/phones, two DIN in and two DIN out, an
internal WIDI Core slot, and up to 128 MIDI channels. The pitch is sub-millisecond USB timing from a 32-bit
controller, and "close to zero latency, zero jitter" on the wired path.

### Panel elements in the manual's own terms

- **DIN MIDI OUT 1/2** send to a device's MIDI IN; **DIN MIDI IN 1/2** receive from a device's MIDI OUT or THRU.
- **USB-A host** takes class-compliant USB-MIDI devices (hub for several); it also powers them within 1 A and reports
  activity on separate INPUT/OUTPUT LEDs.
- **USB-C** is the computer/phone link (4 in / 4 out) and the usual power inlet.
- **DC 9 V** socket for pedalboard supplies.
- **WIDI button + slot + LEDs** are inert until a WIDI Core is installed.

### Connecting it (both directions)

- *Device -> interface:* power the unit, plug USB-MIDI gear into USB-A (hub if several), and/or wire DIN OUT of the
  gear to DIN IN 1/2 and DIN IN of the gear to DIN OUT 1/2. The recognised USB port is auto-routed to DIN 1/2 and
  USB-C.
- *Interface -> computer:* USB cable from USB-C to the computer; multiple H4MIDI WCs can share a hub. Choose the
  H4MIDI WC ports in the software's MIDI preferences.
- The manual's initial signal-flow diagram is explicitly **customisable** in HxMIDI Tools; the Bluetooth branch only
  exists once a WIDI Core is fitted.

### Host requirements as printed

| OS | Requirement |
| :--- | :--- |
| Windows | Any USB port; XP (SP3) / Vista (SP1) / 7 / 8 / 10 / 11 or later |
| macOS | Any USB port; Mac OS X 10.6 or later |
| iOS | iPad/iPhone/iPod touch; Camera Connection Kit or Lightning-to-USB adapter; iOS 5.1 or later |
| Android | USB data port; USB OTG cable may be required; Android 5 or later |

### WIDI Core: fitting it, upgrading it

1. Remove all connections, unscrew the two screws under the bottom label, open the shell.
2. Discharge static, then seat the module horizontally into the expansion socket at 90 degrees, in the direction
   shown in the printed guide.
3. Close the case and refit the screws. The manual warns that wrong orientation, hot-plugging or static can damage
   both boards.
4. Firmware: install the WIDI App (BLE 4.0+ phone/tablet), select the module, Start -> Upgrade, keep the screen on,
   then restart the H4MIDI WC.

### Bluetooth MIDI scenarios

- **Two H4MIDI WCs**: they pair automatically (one becomes central, LED turquoise; the other peripheral, dark blue).
- **Built-in-BT instrument**: automatic pairing; solid turquoise indicates success.
- **macOS**: Bluetooth on -> Audio MIDI Setup -> Window > Show MIDI Studio -> Bluetooth icon -> Connect.
- **iOS**: install *midimittr*, pair there, keep it running in the background, then select the module in the music app.
- **Windows 10/11**: the app must use the UWP Bluetooth-MIDI API (Cakewalk, Cubase 12+), or install the **Korg BLE
  MIDI driver** as a bridge; set the module to Force Peripheral and rename units for clarity.
- **Android**: install *MIDI BLE Connect*, scan, connect, accept the system pairing, keep it in the background.
- **Groups**: up to 1-to-4 thru / 4-to-1 merge, several groups at once; *Group Auto-Learn* adopts up to four BLE
  peripherals, then press the central's button to store the group. iOS/Windows/Android cannot join a group; on
  macOS click *Advertise* in MIDI Studio.

### Specifications

See section 2 (single source of truth). The manual adds: *"Specifications subject to change without notice."*

### Troubleshooting (FAQ)

| Symptom | Documented cause / remedy |
| :--- | :--- |
| No LED at all | No power on the USB socket or adapter; wrong DC polarity; power bank with auto power-save |
| USB device not recognised | Device is not class-compliant (needs a driver), or is a non-MIDI USB device; more than 8 host ports; more than 1 A total draw |
| Computer receives nothing from a keyboard | Wrong MIDI input selected in the app; custom routing/filter still active -> 5 s factory reset |
| External module does not respond | Wrong MIDI output selected; custom routing/filter -> factory reset |
| Long or disordered notes | **MIDI loopback** from custom routing -> check the router, then factory reset |
| Bluetooth device not found | Module not seated, or WIDI LED already solid (auto-connected to something else); turn other BLE gear off |
| WIDI cannot send/receive | Wrong port chosen in the DAW; Bluetooth link not established; DIN cabling wrong |
| Short range / high latency / dropouts | Interference or obstruction (walls, trees, crowded 2.4 GHz) - the manual gives no other remedy |

### Configuration software (HxMIDI Tools)

_The manual describes this software only in prose; its option lists are screenshots. The facts below were read from
the app itself (HxMIDI Tools 8.6, host firmware 4.7, device firmware V7.0) and are backed by the captures in
`docs/h4midi/`. Facts that are **per-preset** rather than per-device are marked as such._

**Router page.** Seven endpoints, each with a renameable label (the label is per-preset):

| Group | Endpoints |
| :--- | :--- |
| USB device | **USB-C Virtual In 1-4** and **USB-C Virtual Out 1-4** - four virtual MIDI ports on the single USB-C jack |
| Bluetooth | **WIDI Core BLE In / Out** - greyed out and inactive until a WIDI Core module is fitted |
| MIDI | **MIDI In 1 / 2** and **MIDI Out 1 / 2** (5-pin DIN) |

Routing is drawn as connections between endpoint boxes and stores **only the link** - there is no channel
selection on this page. Channels and message classes are filtered separately on the Filter page, per input or
output. Buttons: *Reset router*, *USB-A Host Ports reservation*, *Clear router*. Renaming a port (pencil icon) is
part of the preset, not of the device.

Probe exports decode the router table completely (`docs/h4midi/ROUTER-BITS.md`): **the cell index is the source and
a bit inside it is the destination** - one link is one bit, never one cell. Cells 8-11 are USB-C Virtual In 1-4,
cell 12 the BLE input, cells 13/14 MIDI IN 1/2, and cells 0-7 eight USB-A host reservations; bits 8-11 address
USB-C Virtual Out 1-4, bits 13/14 MIDI OUT 1/2. *Clear router* removes the drawn links but leaves per-source state
and the host reservations, so a cleared patch is not an all-zero file.

**Filter page.** One port is selected at a time, then filtered by **16 channel buttons x 18 message types**:

- *Messages*: Note Off, Note On, Key Pressure, Program Change, Control Change, Channel Pressure, Pitch Bend,
  System Exclusive
- *Common*: MIDI Time Code, Song Pointer Pos, Song Select, Tune Request
- *Real-time*: Clock, Start, Continue, Stop, Active Sense, System Reset

Filters are per port **and** per message type, with channel selection; *Reset all filters* clears them.
Channels are a 16-bit mask per port (bit 0 = channel 1) and message classes a bit mask following the page order;
a filter only acts when **both** are set - a channel selection alone is inert. The export format is decoded in
`docs/h4midi/FILTER-BITS.md`.

**Mapper page.** 16 mapper slots, each a **transformer** rather than a simple remap:

- message in -> message out (two dropdowns)
- channel min/max and output channel min/max, with *Transpose channel* and *Keep original*
- **Value 1** and **Value 2**: in min/max -> out min/max, with *Follow*, *Invert*, *Curve*, *Use input value 1/2* and
  *Compress/Expand*
- a per-input *Disable inputs* status selector and *Reset selected / Reset all mappers*, *Edit curves*

**Settings page.** Product and port selection (*#1 CME H4MIDI-WC*, MIDI in/out `H4MIDI-WC`, *Auto detect*,
*Rescan MIDI*), the USB string name, and **preset recall**: a checkbox "Enable changing preset from MIDI
messages", a message type (Program Change / note / control change), a channel (including *Any*) and a program
number range **0-3** - i.e. the four presets. No factory CC number is printed anywhere, because recall is
user-configured.

**Firmware page.** Manual update (load firmware / start upgrade) and *Restore official firmware*; three separate
version numbers are reported: **device firmware**, **host firmware** and **app version**.

**What the app does not tell us** (still unverified, see `docs/h4midi/PROBES.md`): which sources the remaining
router cells stand for, what the static baseline words mean, how the Filter arrays encode channels and the enable
flag, and the byte layout of the mapper configuration. Each needs one controlled export, not more reading.

### Support references printed in the manual

support@cme-pro.com; www.cme-pro.com/support/; BluetoothMIDI.com (WIDI App download); product page for the WIDI
Core; Korg BLE MIDI driver download page. Several sections of the source text say "U4MIDI WC" where the H4MIDI WC
is meant - this transcription treats those as H4MIDI WC.
