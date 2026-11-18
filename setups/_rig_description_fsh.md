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
| [samples_1] | Model:Samples | sampler, mostly rythm & percussion, some additional melodic parts in some patterns |
| [octatrack_1] | Octatrack MKII | master sequencer / live sampler |
| [nord_modular_rack_1] | Nord Modular (rack) | mostly baselines, some synth stabs |
| [l6max_1] | ZOOM L6max | mixer / recorder |
| [h4midi_1] | CME H4MIDI WC | MIDI router |
| [drehbank_1] | Drehbank | knob controller, layer one has custom controller setup and controlls for the most part the Model:Samples, some controls are directed to the Octatrack|

## 2. Clock and transport

- Master: [octatrack_1] 
- 145 BPM
- Transport start/stop from the master
- [samples_1] follows clock, [nord_modular_rack_1] follows clock
- Any unit set to **not** transmit clock (important: the validator flags two masters)

## 3. MIDI cables

One line per cable. Port ids are the ones in the device classes (`devices/*.yaml`).

```
from                              ->  to                                  | cable / adapter
octatrack_1.midi_out              ->  h4midi_1.din_in_1                   | 5-pin DIN
drehbank_1.midi_out_thru_merge    ->  h4midi_1.din_in_2                   | 5-pin DIN
h4midi_1.din_out_1                ->  samples_1.midi_in                   | 5-pin -> 3.5 mm TRS Type A adapter
h4midi_1.din_out_2                ->  octatrack_1.midi_in                 | 5-pin DIN
samples_1.midi_out_thru (THRU)    ->  nord_modular_rack_1.midi_in         | 3.5 mm TRS Type A adapter -> 5-pin DIN
```

Note: for the Elektrons `midi_out_thru` is a **shared** socket - say whether it is set to OUT or THRU on the unit.

## 4. Audio cables

```
from                          ->  to                       | cable        | gain notes
octatrack_1.main_out_l        ->  l6max_1.input_8_l        | TS 1/4       | 
octatrack_1.main_out_r        ->  l6max_1.input_8_r        | TS 1/4       | 
samples_1.main_out_l          ->  octatrack_1.input_c      | TRS 1/4      | 
samples_1.main_out_r          ->  octatrack_1.input_d      | TRS 1/4      | 
nord_modular_rack_1.out_1      ->  l6max_1.input_1         | TRS 1/4      | 
nord_modular_rack_1.out_2      ->  l6max_1.input_2         | TRS 1/4      | 
nord_modular_rack_1.out_3      ->  l6max_1.input_3         | TS 1/4       | 
nord_modular_rack_1.out_4      ->  l6max_1.input_4         | TS 1/4       |
l6max_1.aux_send_1            ->  octatrack_1.input_a      | TS 1/4       |
l6max_1.aux_send_2            ->  octatrack_1.input_b      | TS 1/4       |
l6max_1.master_out_l          ->  samson_r6a_monitor_1     | TRS 1/4      |
l6max_1.master_out_r          ->  samson_r6a_monitor_2     | TRS 1/4      |

```

Also worth stating: which inputs are unused, whether phantom/Hi-Z/PAD are engaged per L6max channel, and whether MONO
is on for INPUT 5/6.

## 5. Channel plan

Fill the ones you know; blanks are fine.

```
samples_1       t1..t6:  1 2 3 4 5 6    FX channel: 7    auto channel: 16
octatrack_1     audio t1..t8:  1 2 3 4 5 6 7 8
                midi  m1..m8:  9 10 11 12 9 10 x x
                auto channel: 15
nord_modular_rack_1  slot_a..slot_d: 9 10 11 12
l6max_1         global MIDI channel: "no midi connected"
h4midi_1        port labels + preset (see section 6)
drehbank_1      CC numbers / channel: "too extensive to report on now, could add a config file"
```

## 6. H4MIDI specifics

```yaml
routing_preset: 1        # which of the four presets is the live one
port_labels:             # names shown on the unit
  din_in_1: "Octatrack"
  din_in_2: "Drehbank"
  din_out_1: "Model:Samples"
  din_out_2: "Octatrack"
routing:                 # internal links (ports only; channels go under filters)
  - { from: "din_in_1", to: "din_out_1" }
  - { from: "din_in_2", to: "din_out_1" }
  - { from: "din_in_2", to: "din_out_2" }
filters:                 # per port; empty messages = inactive
  - { port: "din_out_1", channels: [7,8,13,14,15], messages: [] }
  - { port: "din_out_1", channels: [16], messages: [] }
```
## 7. Menu states that differ from defaults

Will go over specifics after validation of the physical stuff.

## 8. Deliberately unused

Anything physically present but not patched (e.g. Drehbank CV inputs, L6max AUX sends, Octatrack CUE out). Say why if it matters.

## 9. Uncertainties



## What I do with it

1. Write `setups/<setup_id>.yaml` (participants, settings, connections, timebase).
2. Run `python validation.py --setup <setup_id>` and report errors/warnings/infos verbatim.
3. Fix or ask; repeat until clean, then generate the build sheet with `runbook.py`.
