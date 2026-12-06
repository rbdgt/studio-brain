---
device_id: "sherman_filterbank_2"
manufacturer: "Sherman"
model: "Filterbank 2"
manual_version: "Abuser's Manual (English, 60 pp) + the 3-page multilingual front reference sheet"
---

## 1. Architecture & Signal Flow

The Filterbank 2 ("FB") is an **analog dual filter effect box with a tube-sound
overdrive input stage**, not a synthesizer: it has no oscillators and cannot generate
a voice on its own (`multitimbral_parts: 0`).

- **Two independent 24 dB filters** (filter 1 and filter 2), each with its own
  frequency, resonance and Lp/Bp/Hp balance plus a correction knob. The correction knob
  subtracts band-pass from band-pass, which is how the unit reaches a notch setting.
- **PAR <> SER knob**: with it fully anti-clockwise the input feeds both filters in
  parallel and their outputs are mixed into the main out VCA; turned up, filter 1 feeds
  filter 2 in series.
- **OUT 1** carries filter 1 only. Patching it removes filter 1 from the main out, which
  is how the two filters are separated completely (main out = filter 1 + 2 mixed when
  OUT 1 is empty).
- **Harmonic switch**: "free" keeps filter 2 independent; the rotary positions 1-6 lock
  filter 2 to a harmonic interval of filter 1 (sync mode - the blue LED indicates it).
  In sync mode filter 2's frequency and ADSR-amount knobs do nothing.
- **Tracking** is a monophonic pitch follower that tunes filter 2 to the incoming pitch
  and slaves filter 1 to it through the harmonic switch; positions are normal, track low
  and +quint (a white LED shows "locked on").
- **Modulation sources**: LFO (restart/sawtooth, depth, phase/antiphase), AR (attack,
  release) and ADSR (attack, decay, sustain, release) envelope generators, an envelope
  follower, FM and AM/ring modulation. Both envelopes can be triggered from the audio
  input or from their own trigger jacks.
- **BYP <-> EFF knob** sets the balance between the dry input and the processed signal.
- **Link in / link out** chain several Filterbanks so one unit's filter 1 conducts the
  filter 1 of all the slaves (48 dB and 72 dB filters are built this way).

Sound character is deliberately part of the design: filter 2 is noisier than filter 1 at
low frequencies, and the unit produces usable output below 1 Hz.

## 2. Physical I/O & Electrical Specs

Chassis labels are read from the front-panel drawing and figure 24 ("INTERNAL ROUTING OF
THE JACKS"). The manual calls every audio/CV connection a "jack" and never prints a
size; the owner confirmed **1/4-inch TS for all audio, CV, gate and pedal jacks, 5-pin
DIN for the MIDI ports and a barrel inlet for the adaptor (2026-12-06)**.

| Connection | Type | Notes |
| :--- | :--- | :--- |
| INPUT | 1/4" TS, unbalanced | The audio input. A 3-way switch on the input stage selects hi boost / neutral / hi cut; the INPUT level knob sets overdrive. |
| FM IN | 1/4" TS | Frequency-modulation input. Accepts audio **and** DC (external LFO, ADSR, CV). |
| AM IN | 1/4" TS | Amplitude / ring-modulation input. Accepts audio and DC. |
| TRIGGER ADSR | 1/4" TS | Triggers the ADSR from a pulse, sound burst or CV/Gate signal. |
| TRIGGER AR | 1/4" TS | Triggers the AR from a pulse, sound burst or CV/Gate signal. |
| MAIN OUT | 1/4" TS | The VCA'd mix. Loses filter 1 as soon as OUT 1 is patched. |
| OUT 1 | 1/4" TS | Filter 1 only, ahead of the main VCA. |
| ADSR OUT | 1/4" TS | The ADSR envelope as a control voltage; documented use is to drive TRIGGER AR for a delayed AR trigger. |
| PEDAL | 1/4" TS | Foot control of FREQ 1 and Bypass/Effect switching. Sherman sells a dedicated footpedal; any regular footswitch works for Bypass/Effect. |
| LINK IN / LINK OUT | 1/4" TS | Pair used to chain Filterbanks (master filter 1 conducts the slaves). |
| MIDI IN | 5-pin DIN | Receives controllers, trigger notes and the channel-change message. |
| MIDI OUT | 5-pin DIN | Sends trigger notes only (F#4 and A#4, channel 16). |
| MIDI THRU 1-3 | 5-pin DIN | Three thru jacks that act as a normal MIDI thru box with MIDI IN. |
| DC IN (15 V AC) | Barrel | "USE ONLY THE ORIGINAL ADAPTOR (OUTPUT 15V AC, 500mA) SUPPLIED WITH THIS MACHINE." |

**Power is 15 V AC / 500 mA from the supplied adaptor - an AC output, not DC.** The
manual prints no polarity (meaningless for AC), no barrel size, no consumption figure,
no weight and no dimensions. The unit ships with two rack-mount hooks that screw onto the
sides; the manual shows six different ways to mount it and asks for space above the unit
to reach the rear connections.

**A jack in an input disconnects that input's normal internal routing** (figure 24).

## 3. Sync, Clock & MIDI Routing Rules

- **Receive channel**: "The basic power-on channel is always 16." It is changed by
  sending a program change (any number) on the current channel; the channel of the first
  MIDI message that follows becomes the new receive channel.
- **Transmit channel**: "The MIDI out channel always remains 16", whatever the receive
  channel is.
- **Chaining**: with several FBs in one MIDI chain, power on and change the receive
  channel of each unit in turn; the last one can stay on 16.
- **Three MIDI THRU jacks** behave as a normal thru box fed by MIDI IN.
- **No MIDI clock is documented** - the manual never mentions clock, MTC or Song Position,
  and the Filterbank 2's sync mode is *filter* sync, not timecode. (The later 2B adds
  clock features; this manual is not that machine, so the class makes no clock claim.)
- **No MIDI panic is documented**: the index advertises "MIDI panic ..... 51" but the page
  it points at documents none.
- The manual's own advice: avoid MIDI loops, too many devices in one chain and long MIDI
  cables, because "some may give bad MIDI thru".

## 4. MIDI CC & NRPN Reference Table

The manual prints **no CC numbers**. It lists controllers by *name* and numbers only the
five "Unknown Control" slots. The table below is the manual's own table, verbatim:

| MIDI message (as printed) | Filter bank function | Power-up value |
| :--- | :--- | :--- |
| Pitch wheel (fig.25) | Cutoff freq filter 1 (fine resolution) | 4096 (zero) |
| Channel pressure (fig.26) | Resonance filter 1 | 0 |
| Modulation wheel (*) | Cutoff freq filter 2 | 0 |
| Breath control | Resonance filter 2 | 0 |
| Foot control | FM depth | 0 |
| Main volume | VCA bias | 127 |
| Expression | AM/ring depth | 0 |
| Unknown Control 5 (**) | Attack time ADSR | 63 |
| U.C. 16 | Decay time ADSR | 63 |
| U.C. 17 | Release time ADSR | 63 |
| U.C. 18 | Attack time AR | 63 |
| U.C. 19 | Release time AR | 63 |

(*) The modulation wheel is also used for a special function: in sync mode, when set to
127, it pitches the whole machine exactly one octave up. Leave it on 0 if unused; values
between 0 and 127 cause strange things in sync mode.

(**) "Unknown control 5 = porta speed."

What the MIDI value does to the knob depends on the parameter: for some the controller
value is **added** to the knob position, for others it is **multiplied** by it (the front
sheet marks each knob (+) or (*)). The attack/decay/release timings are the product of the
knob setting and the controller value, which is why the "speeded-up" trigger notes below
work by temporarily forcing that value to zero.

## 5. MIDI Implementation Matrix

| Function | Transmitted | Recognised | Notes |
| :--- | :--- | :--- | :--- |
| Basic channel | 16 (fixed) | 16 at power-up, 1-16 after a channel change | Receive channel changes via program change; transmit never moves off 16. |
| Mode | - | - | No OMNI/poly/mono messages are documented. |
| Note on/off | F#4 and A#4 only, channel 16 | Trigger notes (below) | The MIDI OUT carries trigger-light action and nothing else. |
| Velocity | - | - | Not part of any documented function. |
| Pitch bend | - | Yes | Cutoff frequency filter 1, fine resolution; 4096 = zero. |
| Channel pressure | - | Yes | Resonance filter 1. |
| Controllers | - | 12 documented functions | See section 4. Named controllers plus U.C. 5 and U.C. 16-19. |
| Program change | - | Any number | **Not a patch change**: it retunes the receive channel. |
| Clock / MTC / SPP | - | - | Not documented. |
| SysEx | - | - | Not documented; no exclusive-message format in the manual. |

**Trigger notes** (section "TRIGGERING"):

| Note | Action |
| :--- | :--- |
| C4 | Unblock audio trigger ADSR |
| C#4 | Block audio trigger ADSR |
| D4 | Unblock audio trigger AR |
| D#4 | Block audio trigger AR |
| F#4 | Normal trigger ADSR (also the note sent out) |
| A#4 | Normal trigger AR (also the note sent out) |
| G#4 | Trigger both |
| F4 | Trigger ADSR with speeded-up attack |
| G4 | Forced gate-off ADSR with speeded-up release |
| A4 | Trigger AR with speeded-up attack |
| B4 | Forced gate-off AR with speeded-up release |

Power-up unblocks the audio triggers. To trigger from MIDI only, block the audio trigger of
the envelope you drive, or the audio signal keeps re-triggering it.

## 6. Global Settings & Key Button Combos

The Filterbank 2 has **no menus, no presets and no memory**: every "setting" is a knob, a
switch or a MIDI message. Nothing here survives a power cycle except the physical knobs.

- **Knob colour code** (front sheet): blue = filter frequency, yellow = ADSR generator,
  green = volume, orange = resonance/power, white = balance, red = anti-phase correction.
- **Front-panel control map** (37 numbered controls, from the 3-page reference sheet):
  INPUT LEVEL and SENS./LIMIT with the HI BOOST / HI CUT 3-way switch; FREQ 1, RESO 1,
  L-B-H 1, CORR 1; FREQ 2, RESO 2, L-B-H 2, CORR 2; HARMONICS (free / 1-6) with the blue
  sync LED; TRACKING (normal / track low / +quint) with its white lock LED; PAR <> SER;
  BYP <-> EFF with the green EFF-ON LED; LFO SPEED and DEPTH; AR attack/release; ADSR
  attack/decay/sustain/release; FM and AM depth; ADSR DEPTH 1 and 2; the two TRIGGER LEDs
  (one per envelope) and the two trigger-level indicators.
- **Two software toggles** exist and are reachable *only* by MIDI note: block/unblock the
  audio trigger of the ADSR (C4 / C#4) and of the AR (D4 / D#4). Power-up unblocks both.
- **Receive-channel change** = send a program change on the current channel, then send any
  message on the channel you want. There is no menu and no front-panel channel control.
- **PEDAL jack** controls FREQ 1 and Bypass/Effect (a Sherman footpedal, or any footswitch
  for Bypass/Effect switching).
- **Calibration trims** inside the unit (F1 and F2) set each filter's bottom frequency;
  the manual says to touch no other trim hole.

## 7. Complete Manual Reference

Source: `pdfs_to_process/manual2en.pdf` - the English *Abuser's Manual* for
Filterbank version 2 (60 pages, print pagination), plus `manual2front.pdf`, the 3-page
multilingual front-panel reference sheet whose English, French and German knob lists were
merged into section 6. Both are transcribed in `manuals/raw/manual2en.md`.

Structure of the manual, for deeper lookups:

| Part | Pages | Content |
| :--- | :--- | :--- |
| Safety, preface on version 2, introduction | 1-5 | Adaptor warning (15 V AC / 500 mA), noise character of filter 2 |
| Knob colours, rack mounting, six mounting ways | 7 | Two screw-on hooks; space needed above for the rear connections |
| Lessons 1-12 | 6-52 | Filter 1 basics, audio triggering, harmonic switch, OUT 1 routing, filter curves, LFO, AR, ADSR, envelope follower, FM, AM, transpose/tracking, external inputs and pedal, MIDI, linking units |
| History & philosophy | 52-55 | Designer's note (Herman Gillis) |
| Troubleshooting | 56 | "99% of all broken Filterbanks are due to bad potentiometers": 20 k (FM, AM, FREQ 1/2), 1 M (A, D, R, RESO 1/2), 100 k dual with middle click (LFO speed/depth, INPUT level, sustain, PAR/SER, BYP/EFF, L-B-H, CORR, ADSR depth); a 100 k linear pot should read about 50 k in mid position |
| Example settings | 58-59 | Variable band width, phasing 1 and 2, formant vocal, bassdrum/random bass line (main out only) |
| Index | 57 | Includes "MIDI panic ..... 51", which the page itself does not document |

**Not in the manual** (and therefore not claimed anywhere in this class): CC numbers for
the named controllers, a MIDI panic message, MIDI clock, SysEx, dimensions, weight, power
consumption, adaptor polarity or barrel size, and any statement that distinguishes a
Filterbank 2 from a 2B.
