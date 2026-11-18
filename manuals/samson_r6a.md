---
device_id: "samson_r6a"
manufacturer: "Samson Technologies"
model: "Rubicon R6a"
manual_version: "Rubicon R5a/R6a operation manual (unversioned)"
---

## 1. Architecture & Signal Flow

The Rubicon R6a is a **self-powered two-way near-field reference monitor** - no audio passes through it to anything else,
and it has no MIDI, no clock and no digital stage.

```
input (XLR | 1/4-inch TRS | RCA)
        |
        v
active electronic crossover 3 kHz, 24 dB/oct
     |                            |
  75 W RMS LF amp             25 W RMS HF amp
     |                            |
  6.5-inch copolymer woofer   2-inch planar ribbon tweeter
     |                            |
     +------------ speaker ---------+
```

- **Bi-amplified**: separate LF (75 W RMS) and HF (25 W RMS) amplifiers behind an active 24 dB/oct crossover at 3 kHz.
- **Frequency response 57 Hz - 27 kHz (+/-3 dB)** for the R6a; the R5a (5-inch woofer, same tweeter) is 58 Hz - 27 kHz.
- **Controls on the rear**: overall **Volume** and a **four-position Ribbon Level** switch that contours the
  high-frequency response.
- Enclosure is MDF with a black textured epoxy finish; the monitor can be used vertically or horizontally.

## 2. Physical I/O & Electrical Specs

| Connector | Type | Level | Notes |
| :--- | :--- | :--- | :--- |
| XLR INPUT | female XLR, balanced | **+4 dBu** | Accepts balanced or unbalanced line level. Fitted on the **R6a** (the R5a has no XLR input). |
| 1/4-INCH PHONE INPUT | TRS, balanced | **+4 dBu** | Accepts balanced or unbalanced line level. |
| RCA INPUT | RCA, unbalanced | **-10 dBV** | Unbalanced consumer-level input. |
| AC INLET | IEC (C14) | - | Mains inlet for the supplied IEC power cable. |

- All three audio inputs are **separate jacks** - they are not combined connectors - and the manual treats them as
  alternatives: connect **one** source at a time.
- **Dimensions (R6a): 235 mm W x 381 mm H x 273 mm D** (9 1/4 x 15 x 10 3/4 in).
- **Weight (R6a): 8.2 kg (18 lbs)**.
- **Mains voltage, fuse rating and power consumption are not stated in the manual.** Nothing is recorded here for them.

## 3. Sync, Clock & MIDI Routing Rules

**None.** The R6a has no MIDI, no clock and no digital audio input or output, so it can neither send nor follow clock and
cannot appear in a MIDI chain. It is an audio endpoint only.

## 4. MIDI CC & NRPN Reference Table

**None.** No MIDI implementation of any kind exists on this monitor, so there are no CC or NRPN numbers.

## 5. MIDI Implementation Matrix

**None.** The manual contains no MIDI implementation chart; the product has no MIDI port.

## 6. Global Settings & Key Button Combos

| Control | Location | Behaviour |
| :--- | :--- | :--- |
| **Volume** | rear | Overall output level of the monitor. The manual suggests starting around the 2 o'clock position. |
| **Ribbon Level** | rear, four positions | Contours the high-frequency response in four steps. |
| **Input choice** | - | Pick **one** of XLR, 1/4-inch TRS or RCA; the jacks are alternatives, not a mixer. |
| **Placement** | - | Vertical or horizontal use; near-field reference positioning per the manual. |


## 7. Complete Manual Reference

### What it is

A self-powered near-field reference monitor for studio and stage: bi-amplified, electronically crossed over, with a
planar ribbon tweeter and a copolymer woofer. The manual covers both the R5a (5-inch) and R6a (6.5-inch); only R6a
values are recorded above, and the two share the same tweeter, amplifiers and inputs except that the **R6a adds XLR**.

### Positioning

Can be used vertically or horizontally. The manual's placement advice is conventional near-field practice: a stable
surface, tweeters aimed at the listening position, and no obstruction of the rear panel (the amplifier and IEC inlet
sit there).

### Connecting

The manual describes three alternatives, chosen for the level that suits the source:

| Source | Input | Level |
| :--- | :-- | :-- |
| Mixer or interface with balanced outputs | XLR (R6a only) or 1/4-inch TRS | +4 dBu |
| Consumer / unbalanced source | RCA | -10 dBV |

Only one input is used at a time. The manual's example workflow sets the Volume control to roughly the 2 o'clock
position before playing material, then adjusts the ribbon level to taste.

### Powering

The monitor has an internal power amplifier and an electronic crossover, so it needs mains power through the **IEC C14
inlet** with the supplied cable. The manual gives no mains voltage, fuse rating or consumption figure.

### Specifications (as printed, R6a where the manual distinguishes)

| Parameter | Value |
| :--- | :--- |
| Transducers | 6.5-inch copolymer woofer with butyl surround; 1 x 2-inch velocity ribbon tweeter |
| Frequency response | 57 Hz - 27 kHz +/-3 dB |
| LF amplifier | 75 W RMS |
| HF amplifier | 25 W RMS |
| Crossover | 3 kHz, 4-pole (24 dB/oct) |
| Balanced input | +4 dBu, XLR and 1/4-inch TRS |
| Unbalanced input | -10 dBV, RCA |
| Construction | MDF, black textured epoxy paint |
| Dimensions | 235 x 381 x 273 mm |
| Weight | 8.2 kg (18 lbs) |

### Troubleshooting and other notes

- **No sound from one monitor**: check which input is patched (XLR, TRS or RCA are alternatives), then Volume and the
  source level; the RCA input is -10 dBV and will sound quiet when fed +4 dBu material.
- **Too bright / too dull**: the four-position Ribbon Level switch is the documented remedy.
- **No MIDI or clock**: the monitor is an audio endpoint; it cannot be part of a MIDI chain or follow tempo.
- **Voltage/fuse**: not documented; the manual only shows the IEC inlet.
- The manual is bilingual (EN/FR/DE/ES/IT) and repeats the same content in each language; this normalization keeps the
  English statements only.
