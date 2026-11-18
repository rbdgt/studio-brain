# Rig description - fill-in template

_Copy this file, fill what you know, leave blanks where you are unsure. I transcribe it into `setups/<setup_id>.yaml`,
run `validation.py`, and report every contradiction instead of smoothing it over. No guessing on either side._

Numbers in brackets are what already exists in `inventory.yaml` - tick or correct them rather than retyping.

## 0. Rig basics

```yaml
setup_id: ""          # short snake_case, e.g. fsh_live
name: ""             # human name
mode: ""             # dawless | hybrid | daw_centric | leave blank if unstated
require_owned: true  # false = a planning rig that may list acquisitions
```

## 1. Units in the rig

| unit_id | what it is | role in this rig |
| :-- | :-- | :-- |
| [cycles_1] | Model:Cycles | e.g. drums |
| [samples_1] | Model:Samples | e.g. percussion |
| [octatrack_1] | Octatrack MKII | e.g. master sequencer / live sampler |
| [nord_modular_rack_1] | Nord Modular (rack) | e.g. pads |
| [l6max_1] | ZOOM L6max | e.g. mixer / recorder |
| [h4midi_1] | CME H4MIDI WC | e.g. MIDI router |
| [drehbank_1] | Drehbank | e.g. knob controller, or "not in this rig" |

## 2. Clock and transport

- Master: `unit_id` (or `external`)
- BPM, if fixed
- Transport start/stop from the master?
- Who follows clock, and along which cable
- Any unit set to **not** transmit clock (important: the validator flags two masters)

## 3. MIDI cables

One line per cable. Port ids are the ones in the device classes (`devices/*.yaml`).

```
from                              ->  to                                  | cable / adapter
nord_modular_rack_1.midi_out      ->  h4midi_1.din_in_1                   | 5-pin DIN
h4midi_1.din_out_1                ->  samples_1.midi_in                    | DIN -> 3.5 mm TRS Type A adapter
h4midi_1.din_out_2                ->  octatrack_1.midi_in                  | 5-pin DIN
```

Note: for the Elektrons `midi_out_thru` is a **shared** socket - say whether it is set to OUT or THRU on the unit.

## 4. Audio cables

```
from                          ->  to                       | cable        | gain notes
cycles_1.main_out_l           ->  l6max_1.input_5          | TRS 1/4      | PAD -20 on
```

Also worth stating: which inputs are unused, whether phantom/Hi-Z/PAD are engaged per L6max channel, and whether MONO
is on for INPUT 5/6.

## 5. Channel plan

Fill the ones you know; blanks are fine.

```
cycles_1        t1..t6:  1 2 3 4 5 6        auto channel: __
samples_1       t1..t6:  _ _ _ _ _ _        auto channel: __
octatrack_1     audio t1..t8:  _ _ _ _ _ _ _ _
                midi  m1..m8:  _ _ _ _ _ _ _ _
                auto channel: __
nord_modular_rack_1  slot_a..slot_d: _ _ _ _
l6max_1         global MIDI channel: __
h4midi_1        port labels + preset (see section 6)
drehbank_1      CC numbers / channel: __  (or "not in this rig")
```

## 6. H4MIDI specifics

```yaml
routing_preset: _        # which of the four presets is the live one
port_labels:             # names shown on the unit
  din_in_1: ""
  din_in_2: ""
  din_out_1: ""
  din_out_2: ""
routing:                 # internal links (ports only; channels go under filters)
  - { from: "", to: "" }
filters:                 # per port; empty messages = inactive
  - { port: "", channels: [], messages: [] }
```

The preset I already decoded from `FSHLiveConfig.hxp` is: In 1 -> Out 1, In 2 -> Out 1, In 2 -> Out 2, labels
Octatrack / Drehbank / Samples-Modular / Octatrack, plus inactive channel selections on both outputs. Confirm or correct.

## 7. Menu states that differ from defaults

Only the deltas - anything not listed inherits the class default.

```
unit_id.setting_id: value
octatrack_1.prog_ch_receive: "off"
l6max_1.midi_channel: 16
nord_modular_rack_1.slot_a.channel: 2
```

## 8. Deliberately unused

Anything physically present but not patched (e.g. Drehbank CV inputs, L6max AUX sends, Octatrack CUE out). Say why if
it matters.

## 9. Uncertainties

List anything you would want checked on the hardware - I will keep it out of the YAML rather than guess. Examples:
"not sure whether the Samples THRU feeds the Nord or the other way round", "think the Octatrack auto channel is 16".

## What I do with it

1. Write `setups/<setup_id>.yaml` (participants, settings, connections, timebase).
2. Run `python validation.py --setup <setup_id>` and report errors/warnings/infos verbatim.
3. Fix or ask; repeat until clean, then generate the build sheet with `runbook.py`.
