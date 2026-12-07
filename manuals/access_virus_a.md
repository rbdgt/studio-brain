---
device_id: "access_virus_a"
manufacturer: "Access"
model: "Virus A"
manual_version: "VIRUS Owner's Manual, software OS 2.x (80-page English edition, 'access_virus_a_os2_manual.pdf')"
---

## 1. Architecture & Signal Flow

The Virus is a **virtual-analog** instrument: analogue-style oscillators, filters and envelopes are computed on a
DSP, so the signal path is analogue in shape and digital in fact. It is the original Virus (1997), later called the
Virus A; the 1999 "Virus b/kb" addendum in the same folder is a **different machine** and is not used here.

```
 per voice:
   OSC 1 ─┬─ (66 waveshapes, pulse width, semitone, key follow)
   OSC 2 ─┤  SYNC + FM between the two, sub-oscillator, noise generator
   SUB   ─┤
   NOISE ─┘
        │
     MIXER (osc balance, osc/sub/noise volume)
        │
   ┌────┴──────────────── FILTER ROUTING: Ser 4 / Ser 6 / Par 4 / Split ────────────────┐
   │  FILTER 1 (LP/HP/BP/BS)  ──►  SATURATION stage  ──►  FILTER 2 (LP/HP/BP/BS)         │
   │  up to 6 poles in series (36 dB/oct) when routed Ser 6; parallel = two separate paths │
   └────┬──────────────────────────────────────────────────────────────────────────────┘
        │
      STEREO VCA (amp envelope) ──► PANORAMA ──► per-PART OUTPUT SELECT ──► OUT 1 / OUT 2 / OUT 3
        │                                                              └──► AUX 1 / AUX 2 (internal)
      CHORUS/FLANGER (per program; four instances in MULTI)  +  DELAY (one, global in MULTI)
```

- **Twelve voices**, allocated dynamically over **up to sixteen PARTS** in MULTI MODE.
- **Two main oscillators plus a sub-oscillator** and a **noise generator**. Each oscillator offers **66
  waveshapes**, three of which are dynamically mixable inside one oscillator. OSC 2 can be **synchronised** to
  OSC 1 and can **frequency-modulate** it.
- **Two multimode filters** (low-pass, high-pass, band-pass, band-stop) with **four routing options**: `Ser 4`,
  `Ser 6` (six poles, 36 dB/oct), `Par 4` and `Split`. The **saturation stage sits between the two filters**, so a
  resonant filter can be overdriven and re-filtered inside the same voice.
- **Two envelopes** (filter and amplifier), each with `ATTACK`, `DECAY`, `SUSTAIN`, a **bipolar `SUSTAIN TIME`**
  (`FALL` … `INFINITE` … `RISE`) and `RELEASE`.
- **Three LFOs**, five shapes each (sine, triangle with variable symmetry, saw, square, and sample & hold /
  sample & glide), polyphonic or monophonic, with key-trigger options. LFO 1 and 2 have clocked rates; LFO 3 is
  a global/destination LFO.
- **TWIN MODE** plays two slightly detuned, panned voices per note, which **halves the polyphony**.
- **Effects:** a chorus/flanger per program (four independent instances in a MULTI program), one **delay** shared
  by the whole MULTI program, and a **punch** (percussive attack) intensity per program.
- **Arpeggiator:** `OFF` / `UP` / `DOWN` / `UP & DOWN` / `AS PLAYED`, 1 to 4 octaves, clocked by the internal clock
  generator or by incoming MIDI clock.
- **External audio:** a **dual audio input** (`IN L` / `IN R`) can replace the oscillators of any PART
  (`INPUT MODE` = `DYNAMIC` or `STATIC`), and **two internal stereo aux paths** (`AUX 1`, `AUX 2`) let one PART
  feed the filters of another. `STATIC` opens the filter and amplifier without playing a note, so the PART
  becomes an effects section for the input signal.
- **Six audio outputs**, usable as **three stereo pairs** (`OUT 1`, `OUT 2`, `OUT 3`); a PART's destination is its
  per-part `OUTPUT SELECT`.


## 2. Physical I/O & Electrical Specs

The manual names the sockets in passing rather than in a specification table - **it prints no jack type, no
dimensions, no weight and no power rating anywhere**.

| Socket | Documented as | Notes |
| :--- | :--- | :--- |
| OUT 1 L | audio out, left of dual Output 1 | stereo pair 1; `OUT 1 L` alone is the mono left jack |
| OUT 1 R | audio out, right of dual Output 1 | "in order to receive a signal, as a minimum you must connect the output OUT 1 R/MONO" - this jack carries the summed signal when used alone |
| OUT 2 L / OUT 2 R | dual Output 2 | stereo pair 2 |
| OUT 3 L / OUT 3 R | dual Output 3 | stereo pair 3 |
| IN L / IN R | "the external dual audio input" / "the two external inputs" | processed by a PART's filters, envelopes and amplifier |
| MIDI IN | receives notes, controllers, PolyPressure, program change, SysEx, MIDI clock | |
| MIDI OUT | transmits; with `MIDI SOFT THRU = ON` it also re-sends everything arriving at MIDI IN | **there is no MIDI THRU socket** - the manual only ever says "much like a MIDI THRU" |
| PHONES | not mentioned in the manual | owner-confirmed on the unit |

- **Owner-confirmed on 2026-12-07 (unit in the room):** 1/4-inch jacks on `OUT 1-3 L/R` and `IN L/R`, and a
  `PHONES` jack.
- **Power (owner-confirmed from the supply's own label):** external PSU, **12 V DC / 1000 mA, centre positive**.
  The barrel size is not printed and was not measured, so it is not modelled.
- **Form factor:** desktop/rack unit with **no keyboard** (owner-confirmed). The Virus A has no pitch or
  modulation wheels of its own; bend and modulation arrive over MIDI.
- **Installed OS:** 2.x (owner-confirmed on 2026-12-07), so this manual's parameter set matches the machine.
- **Three stereo outputs plus two internal aux paths** is the whole routing story: `OUTPUT SELECT` per PART
  chooses `OUT 1 L`, `OUT 1 L+R`, `OUT 1 R`, `OUT 2 L`, `OUT 2 L+R`, `OUT 2 R`, `OUT 3 L`, `OUT 3 L+R`, `OUT 3 R`,
  `AUX 1 L`, `AUX 1 L+R`, `AUX 1 R`, `AUX 2 L`, `AUX 2 L+R` or `AUX 2 R`.
- **`INPUT DIRECT THRU`** can send the unprocessed input signal straight to dual-jack Output 1, so the Virus can
  act as a two-input line mixer without an external console.
- **`INPUT BOOST`** raises the two external inputs by up to **36 dB** in the digital domain, which also lifts the
  converter noise - the manual says to dial in the loudest clean signal first and to watch the LED level display
  (`SYSTEM LED MODE = INPUT` turns the LFO RATE LEDs into input level meters).

## 3. Sync, Clock & MIDI Routing Rules

- **One internal clock generator** (62-190 BPM) drives the arpeggiator, the clocked LFO 1 / LFO 2 rates and the
  delay. In SINGLE MODE the tempo belongs to the program; in MULTI MODE every part follows the **one** clock stored
  in the MULTI program, and the parts' own tempos are ignored.
- **It receives MIDI clock and nothing else.** "If you activate the MIDI CLOCK in a connected sequencer and send it
  to the Virus, the Virus clock generator is AUTOMATICALLY synchronized to the incoming MIDI CLOCK; the internal
  CLOCK TEMPO setting is ignored." A lower-case `c` appears in the display while clock arrives, and the internal
  tempo takes over again the moment clock stops.
- **No clock transmission is documented anywhere in the manual** - the Virus is a clock *follower*, never a master.
- **MIDI clock is not MIDI Time Code.** The manual says so explicitly: MTC carries hours/minutes/seconds and is of
  no use here, so a rig must send clock, not MTC.
- **There is no MIDI THRU socket.** `MIDI SOFT THRU` (`ON` / `OFF`) makes MIDI OUT re-send everything arriving at
  MIDI IN "much like a MIDI THRU". With it ON, OUT carries *both* the forwarding stream and the Virus's own data -
  which is exactly how a chain picks up a loop.
- **`MIDI PANEL DESTINATION`** decides where panel and controller action goes:
  - `INTERNAL` - to the sound engine only, nothing to MIDI OUT;
  - `INT+MIDI` - to the engine **and** to MIDI OUT;
  - `MIDI` - to MIDI OUT only, "the internal signal path is severed ... equivalent to the classic Local Off".
- **Channels:** `GLOBAL CHANNEL` (1-16) is the channel a SINGLE program answers and also selects the program-change
  mode for whole MULTI programs. In MULTI mode each of the 16 PARTs has its own `MIDI CHANNEL`, so a rig can spread
  parts over sixteen channels - all sharing twelve voices.
- **When several PARTs sit on one channel, only the PART with the lowest PART number receives Controller data.**
  The manual states this as a deliberate convention, so a layered part silently ignores CC.
- **Per-part MIDI gates:** `PART ENABLE` (answer at all), `MIDI VOLUME ENABLE` (CC 7), `HOLD PEDAL ENABLE` (CC 64),
  `PRG CHG ENABLE` (program change), plus `LOW KEY` / `HIGH KEY` for the part's note range. The same volume and
  program-change gates exist globally.
- **Parameter control is split over two pages.** Page 1 is addressed by **MIDI Controllers**, page 2 by
  **PolyPressure** - a data type most sequencers send only from aftertouch, so a DAW needs explicit PolyPressure
  events to reach page 2. `MIDI CONTROL LOW PAGE` and `MIDI CONTROL HIGH PAGE` can switch either page to SysEx
  instead (`CONTR` / `SYS EX`, `POLY PRS` / `SYS EX`); the third page (MULTI and global parameters) is **SysEx only**.
- **SysEx identity:** `MIDI DEVICE ID` must be the same on both units before two Viruses can exchange dumps.
- **Key handling is per program:** `KEY MODE` is `POLY` or `MONO 1`-`MONO 4` (multi-trigger vs single-trigger, and
  whether portamento applies always or only legato). The Virus A is monotimbral in SINGLE mode; MULTI mode is what
  makes it multitimbral.

## 4. MIDI CC & NRPN Reference Table

**No NRPN implementation exists.** All parameters are addressed as three *pages*: page 1 by MIDI Controller
number, page 2 by PolyPressure controller number, page 3 by SysEx only. The two maps below are transcribed from the
manual's Appendix ("MIDI CONTROLLER Assignments" and "POLY PRESSURE CONTROLLER Assignments").

### Page 1 - MIDI Controller assignments

| CC | Range | Parameter | Value range / remarks |
| :--- | :--- | :--- | :--- |
| 0 | 0...1 | Bank Select | 0: Bank A, 1: Bank B |
| 1 | 0...127 | Modulation Wheel | 0...127 |
| 5 | 0...127 | Portamento Time | 0...127 |
| 7 | 0...127 | Channel Volume | 0...127 |
| 10 | 0...127 | Panorama | -64...0...+63 (Left..Center..Right) |
| 17 | 0...127 | Osc1 Shape | -64...0...+63 (Wave..Saw..Pulse) |
| 18 | 0...127 | Osc1 Pulsewidth | 0...127 |
| 19 | 0...64 | Osc1 Wave Select | 0...64 (Sine, Triangle, Wave 3..64) |
| 20 | 0...127 | Osc1 Semitone | -64...+63 |
| 21 | 0...127 | Osc1 Keyfollow | -64...+63 (default 32) |
| 22 | 0...127 | Osc2 Shape | -64...0...+63 (Wave..Saw..Pulse) |
| 23 | 0...127 | Osc2 Pulsewidth | 0...127 |
| 24 | 0...64 | Osc2 Wave Select | 0...64 (Sine, Triangle, Wave 3..64) |
| 25 | 0...127 | Osc2 Semitone | -64...+63 |
| 26 | 0...127 | Osc2 Detune | 0...127 |
| 27 | 0...127 | Osc2 FM Amount | 0...127 |
| 28 | 0...1 | Osc2 Sync | 0: Off, 1: On |
| 29 | 0...127 | Osc2 Filt Env Amt | -64...+63 |
| 30 | 0...127 | FM Filt Env Amt | -64...+63 |
| 31 | 0...127 | Osc2 Keyfollow | -64...+63 (default 32) |
| 32 | 0...1 | Bank Select | 0: Bank A, 1: Bank B |
| 33 | 0...127 | Osc Balance | -64...+63 (Osc1..Osc1+2..Osc2) |
| 34 | 0...127 | Suboscillator Volume | 0...127 |
| 35 | 0...1 | Suboscillator Shape | 0: Square, 1: Triangle |
| 36 | 0...127 | Osc Mainvolume | 0...127 |
| 37 | 0...127 | Noise Volume | 0...127 |
| 40 | 0...127 | Cutoff | 0...127 |
| 41 | 0...127 | Cutoff2 | -64...+63 |
| 42 | 0...127 | Filter1 Resonance | 0...127 |
| 43 | 0...127 | Filter2 Resonance | 0...127 |
| 44 | 0...127 | Filter1 Env Amt | 0...127 |
| 45 | 0...127 | Filter2 Env Amt | 0...127 |
| 46 | 0...127 | Filter1 Keyfollow | -64...+63 |
| 47 | 0...127 | Filter2 Keyfollow | -64...+63 |
| 48 | 0...127 | Filter Balance | -64...+63 |
| 49 | 0...6 | Saturation Curve | 0: Off, 1: Light, 2: Soft, 3: Middle, 4: Hard, 5: Digital, 6: Shaper |
| 51 | 0...3 | Filter1 Mode | 0: LP, 1: HP, 2: BP, 3: BS |
| 52 | 0...3 | Filter2 Mode | 0: LP, 1: HP, 2: BP, 3: BS |
| 53 | 0...3 | Filter Routing | 0: Ser 4, 1: Ser 6, 2: Par 4, 3: Split |
| 54 | 0...127 | Filter Env Attack | 0...127 |
| 55 | 0...127 | Filter Env Decay | 0...127 |
| 56 | 0...127 | Filter Env Sustain | 0...127 |
| 57 | 0...127 | Filter Env Sustain Time | -64...+63 (Fall...Infinite...Rise) |
| 58 | 0...127 | Filter Env Release | 0...127 |
| 59 | 0...127 | Amp Env Attack | 0...127 |
| 60 | 0...127 | Amp Env Decay | 0...127 |
| 61 | 0...127 | Amp Env Sustain | 0...127 |
| 62 | 0...127 | Amp Env Sustain Time | -64...+63 (Fall...Infinite...Rise) |
| 63 | 0...127 | Amp Env Release | 0...127 |
| 64 | 0...127 | Hold Pedal | - |
| 67 | 0...127 | Lfo1 Rate | 0...127 |
| 68 | 0...5 | Lfo1 Shape | 0: Sine, 1: Tri, 2: Saw, 3: Square, 4: S&H, 5: S&G |
| 69 | 0...1 | Lfo1 Env Mode | 0: Off, 1: On |
| 70 | 0...1 | Lfo1 Mode | 0: Poly, 1: Mono |
| 71 | 0...127 | Lfo1 Symmetry | -64...+63 |
| 72 | 0...127 | Lfo1 Keyfollow Amt | 0...127 |
| 74 | 0...127 | Osc1 Lfo1 Amount | -64...+63 |
| 75 | 0...127 | Osc2 Lfo1 Amount | -64...+63 |
| 76 | 0...127 | PW Lfo1 Amount | -64...+63 |
| 77 | 0...127 | Reso Lfo1 Amount | -64...+63 |
| 78 | 0...127 | FiltGain Lfo1 Amount | -64...+63 |
| 79 | 0...127 | Lfo2 Rate | 0...127 |
| 80 | 0...5 | Lfo2 Shape | 0: Sine, 1: Tri, 2: Saw, 3: Square, 4: S&H, 5: S&G |
| 81 | 0...1 | Lfo2 Env Mode | 0: Off, 1: On |
| 82 | 0...1 | Lfo2 Mode | 0: Poly, 1: Mono |
| 83 | 0...127 | Lfo2 Symmetry | -64...+63 |
| 85 | 0...127 | Lfo2 Keytrigger | 0: Off, 1..127 Keytrigger Phase |
| 86 | 0...127 | OscShape Lfo2 Amount | -64...+63 |
| 87 | 0...127 | FmAmount Lfo2 Amount | -64...+63 |
| 88 | 0...127 | Cutoff1 Lfo2 Amount | -64...+63 |
| 89 | 0...127 | Cutoff2 Lfo2 Amount | -64...+63 |
| 90 | 0...127 | Panorama Lfo2 Amount | -64...+63 |
| 91 | 0...127 | Patch Volume | 0...127 |
| 93 | 0...127 | Transpose | -64...+63 |
| 94 | 0...4 | Key Mode | 0: Poly, 1..4: Mono 1-4 |
| 97 | 0...1 | Twin Mode | 0: Off, 1: On |
| 98 | 0...127 | Twin Detune | 0...127 |
| 99 | 0...127 | Panorama Spread | 0...127 |
| 100 | 0...127 | Twin Lfo Phase | -64...+63 |
| 101 | 0...2 | Input Mode | 0: Off, 1: Dynamic, 2: Static |
| 102 | 0...8 | Input Select | 0: In1L, 1: In1L+R, 2: In1R, ... (9 sources) |
| 105 | 0...127 | Chorus Mix | -64...+63 |
| 106 | 0...127 | Chorus Rate | 0...127 |
| 107 | 0...127 | Chorus Depth | 0...127 |
| 108 | 0...127 | Chorus Delay | 0...127 |
| 109 | 0...127 | Chorus Feedback | 0...127 |
| 110 | 0...5 | Chorus Lfo Shape | 0: Sine, 1: Tri, 2: Saw, 3: Square, 4: S&H, 5: S&G |
| 113 | 0...127 | Effect Send | 0...127 |
| 114 | 0...127 | Delay Time | 0...127 |
| 115 | 0...127 | Delay Feedback | 0...127 |
| 116 | 0...127 | Delay Rate | 0...127 |
| 117 | 0...127 | Delay Depth | 0...127 |
| 118 | 0...5 | Delay Lfo Shape | 0: Sine, 1: Tri, 2: Saw, 3: Square, 4: S&H, 5: S&G |
| 123 | 0 | All Notes Off | - |

Undefined numbers are simply not implemented; the printed table jumps 37 -> 40, 49 -> 51, 64 -> 67, 72 -> 74,
83 -> 85, 102 -> 105 and 110 -> 113 in exactly that way.

### Page 2 - PolyPressure controller assignments

Sent and received as PolyPressure (per-note pressure) messages, not as CCs, so the numbers in this column *repeat*
the CC numbers above without being the same data type.

| PP | Range | Parameter | Value range / remarks |
| :--- | :--- | :--- | :--- |
| 1 | 0...4 | Arp Mode | 0: Off, 1: Up, 2: Down, 3: Up&Down, 4: AsPlayed |
| 3 | 0...3 | Arp Octave Range | 0...3 |
| 7 | 0...127 | Lfo3 Rate | 0...127 |
| 8 | 0...5 | Lfo3 Shape | 0: Sine, 1: Tri, 2: Saw, 3: Square, 4: S&H, 5: S&G |
| 9 | 0...1 | Lfo3 Mode | 0: Poly, 1: Single |
| 10 | 0...127 | Lfo3 Keyfollow | 0...127 |
| 11 | 0...5 | Lfo3 Destination | 0: Osc1, 1: Osc1+2, 2: Osc2, 3: PW1, 4: PW1+2, 5: PW2 |
| 12 | 0...127 | Osc Lfo3 Amount | 0...127 |
| 13 | 0...127 | Osc ModWhl Amount | 0...127 |
| 16 | 0...127 | Clock Tempo | 62...190 BPM |
| 17 | 0...9 | Arp Clock | 1/32...1/1, 3/32...3/4 |
| 18 | 0...10 | Lfo1 Clock | Off, 1/32...1/1, 3/32...3/4 |
| 19 | 0...10 | Lfo2 Clock | Off, 1/32...1/1, 3/32...3/4 |
| 20 | 0...10 | Delay Clock | Off, 1/32...1/1, 3/32...3/4 |
| 26 | 0...127 | Bender Range Up | -64...+63 |
| 27 | 0...127 | Bender Range Down | -64...+63 |
| 28 | 0...1 | Bender Scale | 0: Linear, 1: Exponential |
| 30 | 0...1 | Filter1 Env Polarity | 0: Negative, 1: Positive |
| 31 | 0...1 | Filter2 Env Polarity | 0: Negative, 1: Positive |
| 32 | 0...1 | Filter2 Cutoff Link | 0: Off, 1: On |
| 33 | 0...127 | Filter Keytrack Base | C-1..G9 |
| 35 | 0...127 | Osc Init Phase | 0: Off, 1..127 |
| 36 | 0...127 | Punch Intensity | 0...127 |
| 47 | 0...127 | Osc1 Shape Velocity | -64...+63 |
| 48 | 0...127 | Osc2 Shape Velocity | -64...+63 |
| 49 | 0...127 | PulseWidth Velocity | -64...+63 |
| 50 | 0...127 | Fm Amount Velocity | -64...+63 |
| 52 | 0...127 | Filter1 EnvAmt Velocity | -64...+63 |
| 53 | 0...127 | Filter1 EnvAmt Velocity | -64...+63 *(printed twice; presumably Filter 2)* |
| 56 | 0...127 | Resonance1 Velocity | -64...+63 |
| 57 | 0...127 | Resonance2 Velocity | -64...+63 |
| 60 | 0...127 | Amp Velocity | -64...+63 |
| 61 | 0...127 | Panorama Velocity | -64...+63 |
| 62 | 0...83 | Definable1 | see the Definable 1/2 Parameter list |
| 63 | 0...83 | Definable2 | see the Definable 1/2 Parameter list |
| 64 | 0...18 | Assign1 Source | see the Assign Sources list |
| 65 | 0...83 | Assign1 Destination | see the Assign Destinations list |
| 66 | 0...127 | Assign1 Amount | -64...+63 |
| 67 | 0...18 | Assign2 Source | see the Assign Sources list |
| 68 | 0...83 | Assign2 Destination1 | see the Assign Destinations list |
| 69 | 0...127 | Assign2 Amount1 | -64...+63 |
| 70 | 0...83 | Assign2 Destination2 | see the Assign Destinations list |
| 71 | 0...127 | Assign2 Amount2 | -64...+63 |
| 72 | 0...18 | Assign3 Source | see the Assign Sources list |
| 73 | 0...83 | Assign3 Destination1 | see the Assign Destinations list |
| 74 | 0...127 | Assign3 Amount1 | -64...+63 |
| 75 | 0...83 | Assign3 Destination2 | see the Assign Destinations list |
| 76 | 0...127 | Assign3 Amount2 | -64...+63 |
| 77 | 0...83 | Assign3 Destination3 | see the Assign Destinations list |
| 78 | 0...127 | Assign3 Amount3 | -64...+63 |

### Page 3 - SysEx only

The MULTI parameters and the global/system parameters are not on either controller page: the manual states the
third page "is addressed via system exclusive MIDI Messages only". Their numbers are in the Definable 1/2 and
Assign parameter lists (§7), not in a controller table.

## 5. MIDI Implementation Matrix

**The implementation chart is missing from this copy of the manual.** The table of contents promises "MIDI
Implementation Chart ... 80", but page 80 of the PDF is blank apart from the owner's-manual footer and the Access
web address. What the *text* of the manual documents is therefore what is recorded here - nothing is inferred from
the missing grid:

| Message class | Documented behaviour |
| :--- | :--- |
| Note on/off + velocity | received and used; velocity depth is a per-program setting (`VELOCITY ...` parameters on page 2) |
| Pitch bend | received; range and curve are per program (`BEND UP`, `BEND DOWN`, `BEND SCALE`) |
| MIDI Controllers | received on page 1 (the full map in §4); CC 7 and CC 64 can be gated per part, CC 7 also globally |
| PolyPressure | received and sent on page 2 (§4); the manual calls this "the first instrument to use this data type as additional Controllers" |
| Program change | received (`PRG CHANGE ENABLE` global and per part); `BANK SELECT` CC 0/32 chooses Bank A or B |
| Bank select | CC 0 and CC 32 |
| All notes off | CC 123 |
| System exclusive | received and sent - dumps of SINGLE/MULTI banks and the third parameter page; `MIDI DEVICE ID` must match |
| MIDI clock | received only (arpeggiator/LFO/delay clock); no clock transmission is documented |
| MIDI Time Code | not implemented - the manual explicitly contrasts MTC with MIDI clock |
| Channel pressure (aftertouch) | received - "Channel Pressure" is one of the 18 ASSIGN sources (§7); beyond the ASSIGNs the manual documents no per-program after-touch routing |
| Active sensing | not documented |

The Virus A also **sends** controller and PolyPressure data for panel movements (that is how a knob move can be
recorded by a sequencer), which the manual describes in its Controller Assignments chapter.

## 6. Global Settings & Key Button Combos

- **Operating modes:** `SINGLE` (one program, all voices), `MULTI` (up to 16 parts sharing 12 voices) and
  **`MULTI SINGLE MODE`** - press `SINGLE` and `MULTI` **together** (both LEDs lit) to edit the SINGLE program of the
  selected part while staying inside the MULTI. The manual calls this "the preferred operating mode for use with a
  sequencer".
- **Menu access:** `EDIT` and `CTRL` menus plus local menus (e.g. `FILT ENV MOD`). `PARAMETER` buttons scroll
  (holding one and pressing the other jumps by functional group); `VALUE +/-` step the value, pressing **both**
  VALUE buttons together sets the parameter to 0, and the `VALUE` knob follows `KNOB MODE`.
- **`KNOB MODE`** (CTRL menu) - `OFF` (knobs dead), `JUMP` (absolute jump), `SNAP` (no change until the knob passes
  the stored value) or `RELATIVE` (relative change, no jumps).
- **`KNOB DISPLAY`** (CTRL menu) - `OFF`, `SHORT`, `LONG` or `ON`: how long a knob's value replaces the display.
- **`STORE`** mirrors the mode structure: in SINGLE mode it stores the SINGLE program, in MULTI mode the MULTI
  program, in MULTI SINGLE MODE the SINGLE program of the current part. The STORE menu edits name, number and bank;
  pressing `STORE` again writes, pressing `SINGLE`/`MULTI` cancels.
- **Global / MIDI / SYSTEM parameters** (all in the CTRL menu, all device-global rather than part settings):

| Parameter | Options / range | What it does |
| :--- | :--- | :--- |
| `GLOBAL CHANNEL` | 1-16 | channel a SINGLE program answers; also the program-change option for whole MULTI programs |
| `MIDI PANEL DESTINATION` | `INTERNAL`, `INT+MIDI`, `MIDI` | panel/controller routing; `MIDI` is the classic Local Off |
| `MIDI SOFT THRU` | `ON`, `OFF` | forwards everything arriving at MIDI IN to MIDI OUT |
| `MIDI VOLUME ENABLE` | `ON`, `OFF` | global gate for CC 7 |
| `PRG CHANGE ENABLE` | `ON`, `OFF` | global gate for program change |
| `MIDI CONTROL LOW PAGE` | `CONTR`, `SYS EX` | whether page-1 parameters travel as CCs or SysEx |
| `MIDI CONTROL HIGH PAGE` | `POLY PRS`, `SYS EX` | whether page-2 parameters travel as PolyPressure or SysEx |
| `MIDI DEVICE ID` | number | SysEx identity; must match on both units to exchange data |
| `SYSTEM MASTER TUNE` | `0` = A 440 Hz | overall tuning |
| `SYSTEM MEMORY PROTECT` | `ON`, `OFF` | locks the program memory against STORE |
| `SYSTEM LCD CONTRAST` | - | display contrast |
| `SYSTEM KNOB MODE` | `OFF`, `JUMP`, `SNAP`, `RELATIVE` | knob behaviour (see above) |
| `KNOB DISPLAY` | `OFF`, `SHORT`, `LONG`, `ON` | knob value display time |
| `SYSTEM LED MODE` | `LFO`, `INPUT` | LFO 1/2 RATE LEDs show LFO speed or the two input levels |
| `CLOCK TEMPO` | 62-190 BPM | the internal clock; per program in SINGLE, per MULTI program in MULTI |
| `INPUT BOOST` | 0-36 dB | digital gain on the two external inputs (global) |
| `INPUT DIRECT THRU` | level | passes the unprocessed input to Output 1 (global) |

- **No factory default for any global parameter is printed in this manual** - unlike a specification page, it never
  lists initial values - so a class must leave them unstated (see `devices/access_virus_a.yaml`).
- **Clock resolutions** are set per function, not globally: `ARPEGGIATOR CLOCK` (1/32 ... 1/1, 3/32 ... 3/4),
  `LFO 1 CLOCK`, `LFO 2 CLOCK` and `DELAY CLOCK` each take `Off` or a note value from the same set. Choosing a
  resolution other than 1/1 is how the manual says you reach tempos outside 62-190 BPM.

## 7. Complete Manual Reference

### 7.1 Per-voice sound parameters (dedicated knobs + local menus)

- **LFO 1 / LFO 2:** `RATE`, `SHAPE` (sine, triangle, saw, square, S&H, S&G), `KEY FOLLOW`, `ENV MODE` (a one-shot
  LFO that behaves like an envelope), `AMOUNT`, and (LFO 2) `KEY TRIGGER` with a variable trigger phase.
- **OSCILLATOR 1 / 2:** `SHAPE` (wave -> saw -> pulse), `WAVE SEL` / `PW`, and for OSC 2 `SEMITONE`, `DETUNE`,
  `SYNC`, `FILT ENV MOD` and `FM AMOUNT`.
- **MIXER:** `OSC BAL` (OSC 1 ... OSC 1+2 ... OSC 2), `SUB OSC` (volume, square or triangle), `OSC VOL` (main
  volume), plus `NOISE` (volume).
- **FILTERS:** `CUTOFF`, `RESONANCE`, `ENV AMOUNT`, `KEY FOLLOW`, `FILTER BALANCE`, `CUTOFF 2` (a relative offset to
  filter 2 that follows the main cutoff), `SATURATION`, `FILT 1 MODE` / `FILT 2 MODE`, `FILTER ROUTING`
  (`Ser 4` / `Ser 6` / `Par 4` / `Split`) and the `FILT 1 SELECT` / `FILT 2 SELECT` buttons that decide which
  filter the shared `RESONANCE`, `ENV AMOUNT` and `KEY FOLLOW` knobs address (both lit = both filters).
- **FILTER ENVELOPE / AMPLIFIER:** `ATTACK`, `DECAY`, `SUSTAIN`, `SUSTAIN TIME` (bipolar: `FALL` ... `INFINITE` ...
  `RISE`) and `RELEASE`.
- **TWIN:** `MODE`, `DETUNE`, `PAN SPREAD`, `LFO PHASE` - two voices per note, so polyphony halves.

### 7.2 EDIT-menu parameters (per program)

- **OUTPUT:** `PATCH VOLUME` (nominal 100, "a reserve of 27 volume increments"), `PANORAMA`, and the per-PART
  `OUTPUT SELECT` (see §2).
- **CHORUS/FLANGER:** `DIR/EFF` (mix), `RATE`, `DEPTH`, `DELAY`, `FEEDBACK`, `SHAPE`. In MULTI mode only the first
  four parts get their own chorus; the rest are ignored.
- **DELAY:** `EFFECT SEND`, `TIME`, `CLOCK` (sync the delay to the clock), `FEEDBACK`, `RATE`, `DEPTH`, `SHAPE`. In
  MULTI mode one delay serves the whole MULTI program and its per-part `EFFECT SEND` is the only per-part value.
- **PUNCH:** `INTENSITY` - a percussive attack shaping (transient) control.
- **INPUT:** `INPUT MODE` (`OFF` / `DYNAMIC` / `STATIC`), `INPUT SELECT` (`IN L`, `IN L+R`, `IN R`, `AUX 1 L/L+R/R`,
  `AUX 2 L/L+R/R`), `INPUT BOOST` (0-36 dB, global) and `INPUT DIRECT THRU` (global). A stereo source forces the
  program into TWIN mode internally.
- **Expert-mode extras (marked `(EX)` in the manual):** `OSCILLATOR 1/2 SEMITONE`, `KEY FOLLOW`, `WAVE`,
  `OSCILLATORS PHASE INIT`, `NOISE WAVE/VOLUME`, `FILTER 1/2 ENV POLARITY`, `FILTER 2 CUTOFF LINK`, `KEYFOLLOW BASE`,
  LFO `CLOCK` / `MODE` / `KEY FOLLOW` / `TRI SYMMETRY` / `KEY TRIG PHASE`, LFO 3 `SHAPE` / `MODE` / `KEY FOLLOW`,
  `PUNCH SHAPE`, `DELAY SHAPE`, `TWIN LFO PHASE`.

### 7.3 CTRL-menu parameters

- **COMMON:** `KEY MODE` (`POLY`, `MONO 1`-`MONO 4`; 1/3 always portamento, 2/4 legato only; 1/2 multi-trigger,
  3/4 single-trigger), `PORTAMENTO`, `BEND UP` (-64...+63 semitones), `BEND DOWN` (-64...+63), `BEND SCALE`
  (`LIN` / `EXP`), `CLOCK TEMPO` (62-190 BPM).
- **ARPEGGIATOR:** `ARPEGGIATOR CLOCK`, `ARPEGGIATOR MODE` (`OFF` / `UP` / `DOWN` / `UP & DOWN` / `AS PLAYED`),
  `ARPEGGIATOR OCTAVES` (1-4). The arpeggiator can be latched with the sustain pedal in `AS PLAYED` mode.
- **VELOCITY:** `OSC 1 SHAPE`, `OSC 2 SHAPE`, `PULSE WIDTH`, `FM AMOUNT`, `FILT 1 ENV AMT`, `FILT 2 ENV AMT`,
  `RESONANCE 1`, `RESONANCE 2`, `VOLUME`, `PANORAMA`.
- **CONTROLLER ASSIGN 1-3:** each has a `SOURCE`; ASSIGN 1 has one destination + amount, ASSIGN 2 and 3 have two, and
  ASSIGN 3 has three. Assigning the same source to all three gives six destinations at once.
  **The 18 sources, verbatim:** `Off`, `Pitch Bend`, `Channel Pressure`, `1 Modulation`, `2 Breath`,
  `3 Controller 3`, `4 Foot Controller`, `6 Data Slider`, `8 Balance`, `9 Controller 9`, `11 Expression`,
  `12`-`16 Controller 12..16`, `64 Hold Pedal`, `65 Portamento Pedal`, `66 Sostenuto Pedal`. The destination list
  (83 entries) names the page-1/page-2 parameters by their `0-xx` / `1-xx` numbers.
- **DEFINABLE 1 / 2:** two knobs whose destination is set per program (`SINGLE`), per device (`GLOBAL`) or over MIDI
  (`MIDI`).

### 7.4 MULTI parameters

- **EDIT menu:** `SINGLE SELECT` (which program a part plays), `PART TRANSPOSE`, `PART DETUNE`, `PART VOLUME`,
  `PANORAMA` (`OFF` or -63...127), `OUTPUT SELECT`, and the delay group (`DELAY MULTI`: `EFFECT SEND`, `TIME`,
  `CLOCK`, `FEEDBACK`, `RATE`, `DEPTH`, `SHAPE`, `OUTPUT SELECT`).
- **CTRL menu:** `PART SELECT 1-16`, `PART ENABLE`, `MIDI CHANNEL`, `LOW KEY`, `HIGH KEY`, `MIDI VOLUME ENABLE`,
  `HOLD PEDAL ENABLE`, `PRG CHG ENABLE`, and the shared `CLOCK TEMPO`, `DEFINABLE 1/2`, `MIDI`, `SYSTEM` groups.
- **Voice allocation is dynamic across all active parts** - there is no per-part voice reservation, only
  `KEY MODE = POLY` versus the monophonic modes and the 12-voice ceiling (halved by TWIN).

### 7.5 Parameter numbering (the manual's appendix)

The appendix lists every parameter with a page-prefixed number: `0-xx` for the page-1 (Controller) parameters and
`1-xx` for the page-2 (PolyPressure) parameters, e.g. `0-7 Channel Volume`, `0-91 Patch Volume`,
`0-113 Effekt Send`, `1-35 Osc Init Phase`, `1-36 Punch Intensity`. Those numbers are what the ASSIGN destinations
and the DEFINABLE knobs select, so a rig that assigns a controller should quote them.
