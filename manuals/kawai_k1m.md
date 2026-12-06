---
device_id: "kawai_k1m"
manufacturer: "Kawai"
model: "K1m"
manual_version: "K1/K1m Owners Manual (English, 48-page scan)"
---

## 1. Architecture & Signal Flow

The K1m is the **rack/module version of the Kawai K1**: a digital synthesiser with
no keyboard, no audio input and no sequencer. One manual covers both models, and it
states the difference plainly - *"The Kawai digital synthesizer and K1m digital
Synthesizer module both offer polyphonic output from Kawai's VM additive synthesis
tone generator. The only difference is the former's 61-key weighted keyboard with
highly accurate touch response."* Throughout the manual, functions that exist only
on the keyboard are parenthesised as **"(K1 only)"** - the pitch-bend wheel, the
modulation wheel, the HOLD pedal, and the entire MIDI **transmit** group except the
data dump.

**Tone generation.** 256 built-in waveforms: **204 formed by additive synthesis of
the first 28 harmonics** and **52 recorded with PCM sampling**. A **SOURCE** mixes up
to four waveforms; **AM (ring modulation)** extends the range. A **SINGLE patch** uses
up to four SOURCEs; **16 voices (32 SOURCEs)** are available at once.

**Patch structure.** 96 internal tone patches - **64 SINGLE + 32 MULTI** - and the
same again per optional **DC-8 memory card** (blocks E and e), for 192 selectable in
total. A **MULTI patch** is divided into **eight SECTIONs**, each a SINGLE patch plus
its own zone, velocity switch, poly mode, receive channel, transpose/tune/level and
output. The **LINK** function chains up to eight tone patches (SINGLE or MULTI,
INTERNAL or EXTERNAL) and steps through them with the LINK switches.

A **percussion section** (nine drum and other sounds) is built in.

```text
   MIDI IN ---> 8 SECTIONs (MULTI) --------\
                or one SINGLE patch --------+--> OUTPUT L(MONO) / R --> amp or mixer
   STICK / front panel ---> edit the above  +--> PHONES
   DC-8 card slot <------> patch storage
```

## 2. Physical I/O & Electrical Specs

The specification page (printed p49, PDF p46) lists the K1m's connectors in its
`Controls` row: **`DC IN, OUTPUT R/MONO-L, PHONES JACK, CARD SLOT, MIDI IN-OUT THRU`**.

| Feature | K1 | K1m |
| :--- | :--- | :--- |
| Pitch range | C-4 ~ G8 | C-4 ~ G8 |
| Number of keys | 61 (K1 only) | - |
| Voices | 16 max. (32 SOURCEs) | 16 max. (32 SOURCEs) |
| Tone patches | 96 internal (64 SINGLE, 32 MULTI) | 96 internal (64 SINGLE, 32 MULTI) |
| External | 96 per DC-8 card (64 SINGLE, 32 MULTI) | 96 per DC-8 card (64 SINGLE, 32 MULTI) |
| Display | 16 x 2 LCD, backlit | 16 x 2 LCD, backlit |
| Dimensions (W x D x H) | 936 x 260 x 80 mm | **370 x 201 x 58 mm** |
| Weight | 6.8 kg | **1.3 kg (2.8 lbs)** |
| Power consumption | 4 W | **4 W** |
| Accessories | AC adapter, Owner's Manual, Data format, Audio cable | **AC adapter, Owner's Manual, Data format, MIDI cable** |

- The **`OUTPUT L(MONO)`** jack sums both channels for a single-amplifier setup
  ("If there is only one keyboard amplifier, use the R/MONO jack. The K1/K1m will
  then combine both channels to produce a monaural output").
- **No jack type is printed anywhere in the manual** - not for the audio outs, the
  headphones, the DC input, nor a connector size for any of them. The three MIDI
  jacks are described only as "the three MIDI jacks on the rear panel".
- The **DC-8 card slot** is a data-storage slot, not a signal connector, and the
  model here has no connector type for it.
- The manual prints **no supply voltage** and no current figure, only "Use only the
  AC adapter shipped within the voltage" in the safety notes.
- The K1's keyboard "supports both velocity ... and aftertouch", but **the module has
  no keys**, so aftertouch and pitch-bend reach it only as incoming MIDI.

## 3. Sync, Clock & MIDI Routing Rules

- **Three MIDI jacks: IN, OUT and THRU**, so the THRU jack is a **hardware thru** and
  the unit really does forward what arrives.
- **No MIDI clock.** The implementation chart lists `System Real Time -> Clock
  Commands` as **X**, so the K1m is never a clock master or follower.
- **The K1m is essentially a receiver.** Every transmit parameter - `TRS CH`, `PGM`,
  `PRS` (aftertouch), `BEND`, `MOD`, `HOLD` - is marked **"(K1 only)"**. The only
  transmit function the module has is **`TRS-8 DATA DUMP`**, which sends one or 32
  tone patches to another K1/K1m.
- **Receive settings are rich and per-section.** `RCV CH` sets the receive channel;
  `OMNI ON/OFF` monitors all channels; `PRS`, `BEND`, `MOD`, `VOL`, `HOLD`, `VEL` and
  `EXCL` each switch a message class on or off. In a MULTI patch the **SECTIONs
  receive on independent channels**, which is what makes the K1m eight-part
  multitimbral.
- Auxiliary messages documented in the chart: **Local ON/OFF**, Active Sense, Reset.

## 4. MIDI CC & NRPN Reference Table

**The manual publishes no CC map and no NRPN table.** Nothing on the K1m is
controller-numbered: the front panel and the STICK are not documented as transmitters
of CC data, and `TRS MOD` (a K1-only transmit switch) sends modulation data rather
than a documented CC number.

What the manual does document is **program-change behaviour**, through `RCV-4 PGM`:

| Mode | Behaviour |
| :--- | :--- |
| `OFF` | All incoming program changes are ignored. |
| `NORM` | 0-63 selects a SINGLE patch, 64-127 selects a MULTI patch. |
| `SECT` | 0-63 selects the SINGLE patch of the SECTION on that MIDI channel; 64-127 selects a MULTI patch. |
| `LINK` | The command advances to the next tone patch in the LINK series. |

For `NORM` and `SECT` the unit keeps the bank (INT/EXT) the current patch is in.
The manual's chart then maps value ranges (`31`, `32-63`, `64-95`, ...) to the patch
they select; its OCR is noisy, so no per-value table is transcribed here.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognized | Remarks |
| :--- | :--- | :--- | :--- |
| Basic channel | - | 1-16 | `TRS CH` is K1 only; `RCV CH` sets it on the module, per SECTION in MULTI. |
| Mode | - | OMNI ON/OFF, POLY | Mode 3 (OMNI OFF, POLY) is the chart's default mode. |
| Note on/off | - | Yes | Independent per SECTION. |
| Velocity | - | Yes | `RCV-10 VEL` switches it. |
| Aftertouch | - | Yes | `RCV-5 PRS`; the module has no keyboard to generate it. |
| Pitch bend | - | Yes | `RCV-6 BEND`. |
| Control change | - | Volume only | `RCV-8 VOL` switches the one documented controller class; no CC map. |
| Program change | - | Yes | `RCV-4 PGM`: OFF / NORM / SECT / LINK. Transmit is K1 only. |
| System exclusive | Data dump | Yes | `RCV-11 EXCL`; `TRS-8 DATA DUMP` sends patches. |
| MIDI clock | - | - | Chart: Clock Commands = X. |
| MIDI THRU | - | - | Hardware THRU jack. |

## 6. Global Settings & Key Button Combos

Two parameter groups, both reached with the **SYSTEM switch** (each press cycles to
the next parameter; the **joystick** or **+YES / -NO** changes the value):

- **`TRS` (transmission)** - `TRS-2 TRS CH`, `TRS-3 PGM`, `TRS-4 PRS`, `TRS-5 BEND`,
  `TRS-6 MOD`, `TRS-7 HOLD` are all **K1 only**; `TRS-8 DATA DUMP` is the module's
  only transmit function (`PACH` or `BLOCK`, then `EXEC?` -> `YES`).
- **`RCV` (reception)** - `RCV-2 RCV CH` (1-16), `RCV-3 OMNI` (ON/OFF), `RCV-4 PGM`
  (OFF/NORM/SECT/LINK), `RCV-5 PRS`, `RCV-6 BEND`, `RCV-7 MOD`, `RCV-8 VOL`,
  `RCV-9 HOLD`, `RCV-10 VEL`, `RCV-11 EXCL`.
- **System housekeeping** - `TUNE`, `TRANSPOSE`, `INT PROTECT`, `CARD PROTECT`,
  `CARD FORMAT`, `SAVE`, `LOAD`. A card must be formatted for the K1/K1m before it
  can store anything.
- **MULTI patch per SECTION** - `SINGLE ASSIGN`, `ZONE LO/HI`, `VEL SW`, `POLY`,
  `RCV CH`, `TRANSPOSE`, `TUNE`, `LEVEL`, `OUTPUT`.
- **`STICK CONTROL`** - the STICK switch enables or disables the joystick's control
  function; the joystick moves between the four SOURCEs of a SINGLE patch (or the
  four SECTIONs of a MULTI patch) and adjusts parameter values.
- Edits live in a **temporary copy that disappears at power-off**; a patch must be
  written to the internal memory or a DC-8 card to survive. A MIDI activity sign
  appears at the upper-left of the display whenever data arrives.

## 7. Complete Manual Reference

Source: `manuals/raw/k1m.md` - the **K1/K1m Owners Manual**, a 48-page Manualslib
scan whose only text layer is the watermark, so the whole body was transcribed with
EasyOCR in five chunked runs (`--ocr --scale 2.0`, about ten pages per run) and the
transcript is **noisy**: expect `KIm` for `K1m`, `Ihe` for `the`, and digits read as
letters. Completeness is checked against the contents page.

The **specification table is a picture inside the page**, so Docling emitted an
`<!-- image -->` placeholder for its body; it was read by rendering PDF page 46 at 3x
and running EasyOCR on it, which is where the dimensions, weight, consumption and the
connector list in §2 come from.

Page map: Introduction and Features p6; Connections and rear panel p7-8 (HOLD pedal
K1 only; three MIDI jacks p8); Play mode p10-13; EDIT windows p14-39; SYSTEM and MIDI
parameters p40-45; percussion and MIDI charts p43-45; **Specifications printed p49
(PDF p46)**.

What the manual does not state: **any jack or connector type or size**, the DC supply
voltage and polarity, and any CC or NRPN number.

