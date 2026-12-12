# Studio-Brain Architecture

_Status: binding contract, written 2026-11-17. Every future session follows this file. If a fact does not fit a layer below, the model is wrong — not the fact._

## 1. Why three layers

Studio-Brain answers two questions from **one** dataset:

- a human on a canvas: "put this machine here, wire it to that one, save the rig";
- an agent: "build me a rig that reaches this goal" — possibly using gear that is **not owned**.

Both need the same facts, separated by **scope**: what a *model* can do, which *machines* exist, and how one *rig* is configured and wired. Collapsing them is what produced statements like "OUT/THRU = OUT" inside a device definition.

**The scope test:** every fact has exactly one scope — class / unit / setup / connection — and a provenance — manual / owner / derived / unverified. If a fact seems to need two scopes ("this Cycles outputs STD *in this rig*"), it is **setup-level**, not a property of the device.

## 2. The three layers

| Layer | File | Answers | Holds | Never holds |
| :--- | :--- | :--- | :--- | :--- |
| **1. Class** | `devices/<device_id>.yaml` | What can this model do? | ports, signal types, levels, power, CC/NRPN map, `configurable_settings`, `parts`, `economics` | any current value, any wiring |
| **2. Inventory** | `inventory.yaml` | Which machines exist? | `units[]` (`unit_id` → `device_id`, `owned`, label, firmware, availability, `price_paid_eur`), `cables[]` (owned cable units: `cable_id` → a cablebox class, `length_cm`, `qty`, `condition`), `active_setup` | settings, wiring, roles, estimates |
| **3. Setup** | `setups/<setup_id>.yaml` | How does *this rig* work? | participants + per-participant `settings`, `connections`, `timebase`, `mode`, `summary`, `costs` | device specs, patch/project content, device prices |

```
manuals/*.md  ──►  devices/<id>.yaml  ──►  inventory.yaml  ──►  setups/<id>.yaml
   source of        class: capabilities      units: existence      rig: configuration
   truth            + option sets            + ownership           + wiring
```

Data flows one way. A setup never redefines a port; a class never knows a unit exists.

**A catalogue, not a layer:** `cablebox.yaml` is a repository of cable *classes* and the lengths each is sold in, with a sourced price per length (`cablebox.py`). It is not an inventory - it never says which cables exist in the room. A setup names a class in `connections[].cable` and a length in `connections[].length_cm`; the build sheet prices that line from the catalogue (`price_eur / pack_size`), and a rig's own `costs.cables` override still wins. An unknown class or a missing length is reported as **info** (`CABLE_NOT_IN_CABLEBOX`, `CABLE_LENGTH_MISSING`), never as an error, because a price never blocks a rig.

**Owned cables are units.** `inventory.yaml` → `cables[]` records what actually exists (`cable_id`, `length_cm`, `qty`, `condition`); a row is not a price. The sheet compares need against owned and splits each BOM line into **pull** (what to take off the shelf) and **buy** (what to purchase, priced in whole packs). A shortage is `CABLE_SHORTAGE` **info**; a `cable_id` the catalogue does not define is an **error**, because that is a broken reference, not a purchase.

## 3. Layer 1 — Device classes

`devices/<device_id>.yaml` describes the **model**, derived strictly from `manuals/<device_id>.md`. Every file is **canonical**: it is exactly what `builder.render_device_yaml` produces (`WIDTH = 1000`, block style), so line 1 is its only comment, and `python devicefile.py --canonicalise devices` is the remedy when a test says otherwise. That is what lets a form rewrite a class without a formatting argument - `devicefile.render()`/`rewrite()` (item 108). `devices/_example.yaml` is the one exemption: it is the hand-authored template.

- **Fixed facts:** typed ports with unique ids, direction, signal, connector, level, power, physical quirks, MIDI CC/NRPN table, implementation matrix facts, economics.
- **`notes`** — the class in words, in three slots a sheet can print: `summary` (what the class covers and which manual it came from), `cautions` (what bites: an adapter, a polarity, a menu state that silences something) and `limitations` (what the class deliberately does not claim). `extra="forbid"` *inside* the block, alone among the sections: a misspelled slot would otherwise swallow an owner's warning without a word. `quirks_and_gotchas` is **retired and refused by name** - it held 291 entries that reached no reader, because `runbook.py`, `graph.py` and `validation.py` never read it; every entry is now a caution or a limitation. Rendered by `runbook.py` on the machine card (summary under the heading, **Cautions** / **Not claimed** at the end) and by `--device` on the class card. Appendix D stays the **validator's** findings: a machine's own hazard is not a finding about how this rig is wired, so the two are never mixed.
- **`routing`:** how the internal paths are configured - `fixed`, `normalled` or **`programmable`** - plus the ports that act as endpoints, the layers the vendor app exposes (router / mapper / filter), and how many presets exist. It describes *what can be programmed*, never a program. Routing and filtering are separate layers on such a device: a link says *where*, a filter says *which channels/messages*.
- **`configurable_settings`:** every switchable hardware/menu option (output polarity, TRS MIDI `STD`/`INV`, clock source, soft-thru, filters, phantom…) as a *schema*: `id`, optional `label` (the text printed on the panel, e.g. `48V`, `AB` - used instead of the id in a sheet), `menu_path`, `kind` (`enum`/`bool`/`int`/`channel`), `options` or `minimum`/`maximum`, factory `default`, `grade` (`rig_critical`/`safety`/`setting`; omitted = `setting`, §5), `affects`, `source`. A **paired range** (e.g. velocity min/max) puts `less_than: <other id>` on the lower bound: the schema rejects an unknown or non-`int` target, ranges that admit no legal combination, and defaults that violate the order; the validator reports a rig whose resolved values cross as `SETTING_RELATION_INVALID`.
- **Never** an active menu state. Never ask the owner how a setting is currently configured while onboarding a class; record its options and documented default instead. `default` stays `null` when the manual does not state one — never invent it.
- **`economics`** — estimates for gear you do **not** own: `market_status`, `msrp_eur` (new price, meaningful only while in production), `typical_used_range_eur`, `price_tier`. **Every number carries provenance:** `price_source` (which providers), `price_checked` (`YYYY-MM-DD`), `price_basis` (`retail_current`, `msrp_historical`, `used_sold`, `used_asking`, `local_asking`, `open_box`, `mixed`) and `price_sample` (how many observations). The validator reports a priced class with no source/date as **info** `PRICE_UNSOURCED`, and one older than 180 days as **info** `PRICE_STALE` — neither ever blocks a rig. What a machine actually cost belongs to the inventory unit (`price_paid_eur`), and cable/accessory prices belong to the setup (`costs`, with per-cable `cable_quotes` provenance), so an estimate is never printed as a fact.
- **`channel_model`** — how the device addresses MIDI: `per_part`, `auto_plus_per_part`, `single_part`, `key_split`.
- **`parts[]`** — the independently addressable lanes (`id`, `label`, `kind`). Tracks, slots, timbres and mixer channels are the same abstraction with different kinds: `midi_part`, `audio_track`, `midi_track`, `fx_part`, `mixer_channel`.
- **`part_settings[]`** — the setting schema *instantiated per part* (`in_channel`, `out_channel`, and `output` **only** where the hardware really has per-part output routing, e.g. Octatrack main/cue). Do not invent a generic "output" for devices that sum everything to one bus. A `kind: channel` setting may declare `direction: "out"` when the lane **sends** on that channel instead of answering it (the Octatrack's MIDI tracks); the build sheet's channel plan is a *receive* map, so a send is never listed as "who answers channel 9" - it stays on that machine's card.
- **`port_settings[]`** — the setting schema *instantiated per port*, for options the hardware chooses per jack rather than globally. The case that forced it: TRS MIDI Type A/B is selected **per MIDI OUT** on the CME H12MIDI PRO, so the lane is the port and the option is declared once (`ports: [trs_out_1 … trs_out_6]`, `kind: enum`, `options: [A, B]`, documented `default: A`). `ports` is an applicability filter exactly like `parts`: empty = every declared port, otherwise only the listed jacks have that setting. **Never** write `trs_out_1_type` … `trs_out_6_type` - the lane is declared once. A port id may not equal a part id, and a `port_settings` id may not equal a `part_settings` id, because `<lane>.<setting>` in a setup must resolve to exactly one kind of lane.

```yaml
# devices/elektron_model_cycles.yaml (class, excerpt)
configurable_settings:
  - { id: "out_pol", kind: "enum", options: ["STD", "INV"], affects: ["midi_out_thru"] }
  - { id: "encs",    kind: "enum", options: ["INT", "I+E"],   affects: ["cc_transmission"] }
channel_model: "auto_plus_per_part"
parts:
  - { id: "t1", label: "Track 1", kind: "midi_part" }
  - { id: "fx", label: "Delay / Reverb", kind: "fx_part" }
part_settings:
  - { id: "in_channel",  kind: "channel", off_allowed: true }
  - { id: "out_channel", kind: "channel", off_allowed: true }
```

## 4. Layer 2 — Inventory (the gear pool)

`inventory.yaml` lists the **units that exist for this studio**. It is a catalog of machines, not of configurations.

```yaml
# inventory.yaml
schema_version: "1.0"
active_setup: "current_studio"        # which setup the hardware currently carries
units:
  - unit_id: "cycles_1"
    device_id: "elektron_model_cycles"
    owned: true
    label: "Cycles A"
    firmware: "1.13"
    availability: "present"           # present | loaned | broken | other_location
    price_paid_eur: 195               # purchase price (owner's collection sheet)
    price_extra_eur: 20               # repairs/upgrades, added to the rig total
    price_paid_date: "2026-06-30"     # YYYY-MM-DD, or YYYY when only a year is known
  - unit_id: "octatrack_mk2_1"
    device_id: "elektron_octatrack_mk2"
    owned: false                      # acquisition candidate
```

Rules:

- **`owned` is the acquisition axis.** `true` = physically yours; `false` = planned/wishlist. Both are fully usable in setups — an unowned unit validates, wires and appears in the acquisitions list.
- **Multiple units of one class are normal** (`cycles_1`, `cycles_2`) and may hold *different* settings in the same setup. Unit ids are opaque, stable and human-readable; they must never be reused for different hardware.
- **`active_setup` is the only "current state".** Because units carry no configuration, "what is my gear set to right now?" is answered by the active setup's participant settings. One pointer, one source of truth.
- **Curated pool.** Only units listed here may participate in a setup. A participant referencing an unknown `unit_id` is an **error**, even when a matching device class exists — classes are definitions, not machines. Validation is **read-only** and never creates units.
- **No wiring, no roles, no settings** here. Those live in the setup.
- **Money facts are unit facts.** `price_paid_eur` is what was paid, `price_extra_eur` is money spent on repairs/upgrades, `price_paid_date` is when it was bought. They come from the owner's collection sheet and are imported only by `collection.py` (proposal + explicit apply); a class estimate never overwrites them. A rig total uses paid **+ extra**.
- **`catalog.yaml` is the reviewed index** from the collection sheet's `<brand>|<model>` to a `device_id`. It is not a layer and holds no specs; `coverage.py` derives each item's status (unit / class / normalized manual / raw / PDF) from the files. A supplement marked `needs_manual: true` is never treated as a full owner's manual.
- **The sheet is a source, not a layer.** It may list gear with no device class; that is an onboarding backlog, reported and never turned into a unit by guesswork.
- **Unlimited pool = unlimited units over a bounded catalog.** A setup can only contain gear whose *class* exists, so the practical limit is `devices/`, not `inventory.yaml`.
- Later, `--allow-new-gear` may let the validator *propose* units (`suggested_inventory_entries`) for the human to accept. Even then it must not write the inventory itself, and the flag lives on the invocation — never inside a setup file.

## 5. Layer 3 — Setups

`setups/<setup_id>.yaml` is one concrete rig: who is in it, how each participant is configured **for this rig**, and how they are cabled.

```yaml
# setups/current_studio.yaml
schema_version: "1.0"
setup_id: "current_studio"
name: "Desk rig"
mode: "dawless"                       # dawless | hybrid | daw_centric
timebase:
  master: "cycles_1"                  # or null = external / free
  bpm: 120
participants:
  - unit_id: "cycles_1"
    role: "drums"
    settings:                          # dotted keys; only what this rig needs
      out_pol: "STD"
      t2.in_channel: 3
  - unit_id: "cycles_2"
    role: "bass"
    settings:
      out_pol: "INV"
      t2.in_channel: 3                 # same channel as cycles_1: allowed, reported as info
connections:
  - id: "c1"
    from: "cycles_1.midi_out_thru"
    to: "l6max_1.midi_in"
    signal: "midi"
    cable: "3.5 mm TRS (Type A) -> 5-pin DIN adapter"
```

Rules:

- **Configuration belongs here, per participant.** Two units of the same class can differ; the same unit can differ between setups.
- **A rig may be empty, and only when it is new.** A fresh `setups/<id>.yaml` with no participants is what *New rig* creates - a canvas to build in (ROADMAP phase 4). A **write** may never empty a rig that had machines: removing the last one is a delete, so `setupfile.write` refuses it and a bug cannot silently wipe a rig. The guard lives on the write path, not in the schema, because an empty *file* is legitimate and an empty *edit* is not.
- **Every declared value carries a grade, and "must" means grade × relevance.** A setting's grade is a fact about the **device**, declared once in the class (§3): `rig_critical` - the rig only works if this is this value (clock send/receive, thru/out mode, TRS/DIN polarity, a lane's channel, an input source that decides whether audio flows); `safety` - a wrong value damages gear or the signal (phantom, HI-Z, pad); `setting` - dialled for the show, the rig works either way. Two more grades are not settings at all: a **`note`** is a rig-level fact recorded for the reader (`timebase.bpm`, `summary`, `notes`, `role`, `port_labels`) - stored and printed as context, never required; **`content`** never enters the model at all (§11).
- **Relevance is the other half of "must", and it is computed, never declared.** A `rig_critical` or `safety` value must be stated only when *this* rig uses the thing it governs: a MIDI cable arrives for a channel/receive setting (and for CC, some `controls[]` entry addresses a channel the unit answers); a cable arrives *and* one leaves for a thru/out setting; the unit sources a MIDI connection for clock transmission; a cable arrives for clock reception; a CV/gate jack is patched; the port is cabled for a safety switch. A graded-and-relevant value the rig does not state is reported as **info** (`SETTING_UNDECLARED`, §8) - it names the gap, never guesses the value, and never blocks the rig.
- **Controller maps live here too:** `participants[].controls` records a physical control mapped to a MIDI message for this rig - `bank`, `knob`, `channel`, `cc`, optional `range` and `label`. A knob box's custom preset is rig configuration, not a device capability, so the class only keeps its editor-side thrus and the setup keeps the map (validated: one knob per bank, MIDI-legal channel and CC).
- **A programmable router is configured here too:** `participants[].routing` lists the internal links the rig needs (`from`, `to` - ports only), `filters` lists the per-port channel/message filters (`port`, `channels`, `messages`, `enabled`), `routing_preset` names the preset, and `port_labels` records the labels shown on the unit (e.g. `din_in_1: "Octatrack"`). Channels are a filter, never a link. Physical cables never imply an internal path on such a device - an unprogrammed, cabled endpoint is a warning, not a pass-through.
- **Only deltas are stored.** Never copy a class default into a setup — a corrected default would otherwise go stale in every rig.
- **No patches, projects, samples or plugin state.** A setup describes the rig, not its content. Loading a project is an operational step, not part of this model.
- **`connections` are port-to-port and cable-aware.** Endpoints are `<unit_id>.<port_id>`; the cable/adapter records TRS-MIDI polarity, DIN adapters and TS/TRS, because a port pair alone cannot express whether the link physically works.
- **A rig is either possible or theoretical, and that is computed, never declared.** If every participant is owned and present the rig is possible; otherwise it is **theoretical** - reported as `info` (`UNIT_UNOWNED` / `UNIT_UNAVAILABLE`), priced into an acquisitions list, and still rendered as a sheet. Absence is a fact about the room, not a fault in the file, so it never blocks a run and never reddens `--strict`.
`mode` records whether a computer is part of the signal path (`dawless` / `hybrid` / `daw_centric`). Leave it out when that has not been established: the field is nullable and `null` means "not stated", never "no computer".
- **Presentation lives beside the rig, not in it.** `setups/<setup_id>.layout.yaml` holds only presentation: where the canvas draws each machine (`unit_id` → `x`/`y`) and the optional colour tokens for machines and cables (`device_colors`, `cable_colors`), validated by `schemas/setup_layout.schema.json`. `graph.py` is its only reader; `validation.py`, `runbook.py` and the MCP tools never open it, so a position or a colour can never become a fact. A colour is a **token** (`slate`, `teal`, `amber`, `violet`, `rose`, `green`), never a hex - the CSS theme maps it, and a finding's severity still wins on an error cable. It is optional - without it the canvas derives the layout from the connection graph - and an entry for a unit or cable the rig does not have is ignored.

## 6. Resolution precedence

For any setting on a participant, the first match wins:

1. `setups/<setup_id>.yaml` → `participants[unit_id].settings.<key>`
2. `devices/<device_id>.yaml` → `configurable_settings[id].default`
3. **Floating / unset** — relevant to the rig but not constrained by it; the validator reports it rather than guessing. Only a `rig_critical` or `safety` value that this rig actually uses is reported (`SETTING_UNDECLARED`, info, §8); everything else stays silently at its documented default or unstated, which is why a membership-only rig with no cables reports nothing.

There is deliberately no unit-level configuration layer. If a value must persist across rigs, it belongs in the class default (the hardware's own default) or in each setup.

## 7. Parts, channels and multitimbrality

A Cycles **track**, a Nord **slot**, an Octatrack **track** and a synth's **part/timbre** are one concept: an independently addressable lane. It is modelled once, in the class, as `parts[]` + `part_settings[]`, never as per-device settings like `t1_in`, `t2_in`, `t3_in`…

- `channel_model` states how MIDI is addressed: one channel per part, per-part plus an AUTO channel, a single channel, or key splits.
- `part_settings[].parts` is an **applicability filter**, never a declaration of parts: omitted or empty means the setting exists on *every* declared part; a non-empty list restricts it to those `Part.id`s (phantom on `ch1`-`ch4` only, MONO on `ch5`/`ch6`). A setup value for a part outside the filter is an error (`SETTING_NOT_APPLICABLE`), and factory `defaults` may not target a part outside the filter. Lanes with no MIDI channel of their own (mixer channels) may declare `parts` while `channel_model` stays unset.
- Setup keys are dotted: `t2.in_channel`, `t2.out_channel`, `t2.output`.
- `kind` prevents category errors: an Octatrack **audio track** is not a **MIDI track**, and L6max **mixer channels** have audio routing but no MIDI channel at all.
- Per-part **output assignment** exists only where the hardware has it (e.g. Octatrack main/cue). Where routing happens inside a patch (Nord buses) or everything sums to one output (Cycles), the class has no such setting.

**Channel sharing is never an error.** Multiple parts or units may share a MIDI channel — that is how layering works. The Nord Modular documents it as *the* way to layer slots from an external keyboard; Elektron documents a priority rule ("lowest-numbered track wins" on parameter conflicts) rather than a prohibition. Sharing is always reported at **info** severity, and every validation report ends with a channel map:

```
channel map: cycles_1 t1=1 t2=3 t3=OFF | cycles_2 t2=3 | shared ch 3: cycles_1.t2, cycles_2.t2 (layering)
```

## 8. Validation model

`validate_setup(setup_id)` (CLI and MCP) is **read-only** and returns `errors`, `warnings`, `info`, `channel_map`, `acquisitions`, and — only with `--allow-new-gear` — `suggested_inventory_entries`.

**Two entry points, one rule set.** `validate_setup()` loads the three layers and delegates to `validate_configuration(setup, devices, units)`; a canvas or an agent can hand in an unsaved `SetupConfiguration` and get the identical report, findings still addressed by `unit_id`, `connection_id` and `setting`. `port_link_ok(device_a, port_a, device_b, port_b)` answers "may this cable go here?" for one edge - port ids or `Port` objects, optional `cable` and resolved settings - by reusing the same signal, direction, connector and polarity checks, and returns a `LinkVerdict` (`ok`, `codes`, `error_codes`). Asking about a cable therefore never has to build a rig.

| Severity | Meaning | Examples |
| :--- | :--- | :--- |
| **error** | impossible or silently broken; blocks the setup | unknown `unit_id`; `device_id` without a class file; undeclared setting key; a value on a lane outside its `parts:` filter; a paired range crossing its `less_than` bound; a routing link on a device that is not programmable, or one that references an unknown port or the wrong direction; value outside `options`/range; dangling `<unit>.<port>`; `out`→`out`; audio↔MIDI; TRS Type A↔B on one cable; a MIDI cycle with a hop that would forward data (a real loop) |
| **warning** | legal but almost certainly unintended *here* | two clock masters; an inert MIDI cycle that nothing in the setup explains (no thru, no declared route); a cabled programmable router with no route declared |
| **info** | legal, documented, often deliberate | all channel sharing; a part set to `OFF`; an output feeding several inputs through a real thru; an inert cycle that the rig's own `routing` declaration closes; a participant that is not owned or not present, which makes the rig **theoretical**; a graded setting this rig depends on but does not state (`SETTING_UNDECLARED`) |

**A missing value is a question, not a fault.** `SETTING_UNDECLARED` is **info** for the same reason `UNIT_UNOWNED` is: the rig file is not wrong, the owner has not answered yet, and silence would be worse than the note. It fires only on the conjunction §5 defines - the setting is graded `rig_critical` or `safety` **and** the relevance predicate holds for this rig - so a participant with no cables reports nothing, and capturing the value clears it.

A two-jack loop is the normal shape of a router rig - Octatrack OUT -> router IN 1, router OUT 2 -> Octatrack IN - so a cable cycle alone says nothing about faults. What matters is whether data can travel round it: if any hop forwards (a hardware THRU, a soft-thru/thru setting, a declared route) it is an `error`; if nothing forwards, it is `info` when the setup's own `routing` list is what closes the cycle (the preset is recorded, so the closure is documented) and a `warning` when nothing explains it. The rule is conservative on purpose: over-reporting a loop is cheaper than a flooded MIDI bus.

Checks in order: (1) references — participant → unit → class, and endpoint → port; (2) settings — key exists on the class, value legal for its `kind`, lane applicable when the key is per part **or per port**, precedence resolved; (3) connections — direction and signal compatibility, connector/adapter reality, TRS-MIDI polarity; (4) clock/timebase — one master, no unclocked slave, no feedback loop; (5) presence — every participant owned and available (otherwise the rig is theoretical, `info`), plus acquisitions priced from `economics` (estimate, never invented).

`--strict` may promote **warnings** for CI. It must never promote channel sharing.

## 9. Conventions

- **snake_case** for every id: `device_id`, `unit_id`, `setup_id`, `port_id`, `connection.id`, setting ids.
- **Unit ids** read as `<device-short>_<n>`: `cycles_1`, `l6max_1`, `nord_modular_rack_1`.
- **Files:** `devices/<device_id>.yaml`, `setups/<setup_id>.yaml`, `inventory.yaml`. Templates start with `_` and are never real gear.
- **Line 1 of every YAML:** `# yaml-language-server: $schema=...` pointing at the matching generated JSON schema.
- **Generated schemas** (`schemas/device.schema.json`, `schemas/inventory.schema.json`, `schemas/setup.schema.json`, `schemas/setup_layout.schema.json`, `schemas/cablebox.schema.json` — exactly what `schema.py::export_schemas()` writes) come from `schema.py`; never hand-edit them, and every YAML points at one on line 1.
- **One fact, one place.** Duplicated facts drift; derived facts (channel map, acquisitions, theoretical rigs) are computed, never stored.

## 10. Workflows

**A. Onboard a device class** — `manuals/raw/*.md` → normalized manual → `devices/<device_id>.yaml`.
Read §1–§6, write the class from documented facts, model every menu switch in `configurable_settings` with options and documented defaults, **grade every setting that decides whether the rig can work (`grade: rig_critical`) or guards the gear (`grade: safety`) and leave the rest ungarded (omitted = `setting`)**, add `parts` where the hardware has lanes, validate. Ask only about **immutable physical facts** the manual omits (jack types, revisions, captive leads). Never ask how an option is currently set.
A class can also be **created** without an agent, from what a person knows about the machine: `devicefile.new_device()` behind `POST /api/devices` takes identity + ports (+ `power` when it is stated), assembles the document through `builder` (so the merge keeps every block the form cannot edit), validates it through `schema.DeviceDefinition` and writes `devices/<id>.yaml` on the shared atomic path. The canvas reaches it from the palette (*Not in the list? Add a machine…*), where every option list is `GET /api/vocabulary` - read from `schema.py`, never copied into JavaScript. Its refusals are the rules: a manufacturer and a model, **at least one port**, an id that can be a file name, and an id that is not already taken — never a `_2`. Everything it was not told stays **absent**: no CC map, no parts, no per-port settings, no guessed default.
An existing class is **edited** the same way: `devicefile.patch_device()` behind `GET`/`PATCH /api/devices/{id}` takes **identity, ports and `notes`** and re-reads every other block from the file, because a browser form has no business rewriting a CC map or a part layout it never showed. The body is a *section*, never a document, and it carries the **fingerprint** the form was loaded with - so a class edited in the meantime is a **409** instead of a silently undone edit, and a class id is never renamed (the inventory points at it). A section the form does not edit cannot change: the writer refuses the write if it would.

**B. Add a unit to the inventory** — one entry: `unit_id`, `device_id`, `owned`, optional label/firmware/availability. No settings. This is the only way a machine becomes usable.
The entry is written by `inventoryfile.add_unit()` (`POST /api/units`): the class must exist (a missing one is a **404**), the id is derived as `<device_id>_<n>` unless one is given, and a duplicate is refused rather than suffixed. The file is the owner's — comments, serials and paid prices live in it — so the writer inserts one block inside `units:` and then proves that only that block changed before it replaces anything. Two operations, not one, because a second machine of a class that already exists needs a unit, not another class.

**C. Propose a setup (human or agent)** — choose participants from the pool, set only the deltas the rig needs, cable them, declare the timebase. An agent proposal may include unowned units; it must say so through the acquisitions list, never by inventing specs or ownership.
The canvas's palette is **class-first** (item 110): `graph._classes()` hands out every class in `devices/` with the units that exist for it, so a class nobody owns yet is still browsable and can get its first unit, and a unit already in this rig is listed with `in_rig` instead of vanishing. The grouping is derived in the model - the browser draws it and joins nothing, which is what keeps a class (a spec) from being read as a unit (a machine).

**D. Apply a setup** — a human changes hardware menus and cables. The runbook resolves each participant's effective settings (precedence §6) and groups the work: patching & adapters, gain staging, menu/clock config, computer routing. Once confirmed, `active_setup` in the inventory points at it. Because nothing else stores state, this pointer *is* the sync.

**E. Acquire / retire** — flip `owned` when gear arrives or leaves; adjust `availability` for loans and faults. Setups that reference the unit keep working: a rig containing an unowned or unavailable unit reports as **theoretical** (`info`) and is possible again the moment the inventory is right.

**F. Print the setup guide** - `runbook.py --setup <id> [--format html] [--no-appendices]` derives a field guide from the same layers: what you need (machines with roles and prices, then cable quantities with unit and line totals), the patch list in human names with the clock chain master-first, one configuration card per device (the router included, its preset and routes treated as that machine's settings), then appendices for power, channel plan, controller maps, troubleshooting and provenance. Prices are two-tier - a paid price from the inventory unit, an MSRP/used estimate from the class, cable prices from the rig's `costs` - and the total names how many lines are still unpriced instead of guessing. It never invents a cable or a value, it prints only what the rig sets, and it never repeats a class fact per rig: section 3 names a declared value as a step, a **graded setting this rig depends on but does not state** as `Not recorded - this rig depends on it: <panel labels>`, and folds the rest into one factory-default line. The exhaustive "no documented default" list is a class fact, so it lives in the class and in `runbook.py --device <device_id>` (a machine card, no rig involved), never in the rig sheet; `note` values such as the tempo print once in appendix E. It writes exactly one file, `runbooks/<setup_id>.<md|html>` - `--out` names a directory, `--stdout` prints instead. The canvas asks for the same sheet over `GET /api/setups/{id}/runbook.{html,md}`: both formats are rendered **in memory** from this generator and streamed, so the endpoint writes nothing and the HTML is the A4 page a browser prints to PDF. A sheet can also be generated with **a chosen subset of its parts**: the ids live in one vocabulary, `runbook.SECTIONS` (`need`, `patch`, `set`, `power`, `channels`, `controls`, `trouble`, `notes`), and the CLI (`--sections`), the endpoint (`?sections=`) and the canvas (**Rig › Build sheet…**) all send that same list. An unknown id is refused rather than dropped, and the numbering and lettering never shift around a missing part, because a sheet that prints only Appendix C must still be recognisable as Appendix C.

**G. Hand a session over** - `handoff.py` derives a resume brief (and, with `--format md`, a checkpoint) from section 7 status items, section 9, git and the same three layers. It is derived data: the source is `PROJECT_STATE.md`, so edit that first and regenerate. The ladder - 50% check fit, 70% write the checkpoint, 85% stop coding - lives in `.clinerules` rule 8, and it never writes studio data.

**H. See a rig** - `graph.py --setup <id>` renders one rig as a view model: a node per participant with every class port as a socket, an edge per connection, and each validator finding attached to the connection or unit it names (rig-level findings stay in a panel). The model is pure and derived - it writes nothing and judges nothing (validation is the arbiter). Layout is computed from the connection graph (sources left, sinks right) with a per-column pitch that reserves each card's sockets, **unless** `setups/<setup_id>.layout.yaml` supplies positions: that file is read here and nowhere else, a stored position beats the derived one, and an id or a file that does not fit is ignored rather than fatal. `--check` prints one line, `--json` prints the whole model.

The canvas is `viewer.py` (Starlette: the model over `/api/setups/<id>/graph`, one verdict over `/api/link-ok`, which is `port_link_ok()` at the rig's resolved settings) plus `web/` (React Flow), which draws what the model says and nothing else. Every read is a passthrough; the canvas's writes are **operations** (below), and the one write that never touches the rig is presentation: dragging a machine or picking a colour sends positions and/or tokens to `PUT /api/setups/<id>/layout`, which reads the stored layout, merges under a lock, builds `SetupLayout` through `schema.py` and writes the sibling file - so a colour click cannot erase a position, and the rig YAML is not opened by that path. A stored entry for a machine or cable the rig no longer has is dropped by the next save, because presentation follows the rig. An id the rig does not have is refused and an unknown tone is refused by the schema. `web/dist` is derived and gitignored, so `viewer.py` serves it when present and names the npm command that builds it when it is missing or older than `web/src`.

**Edits.** The canvas may create, duplicate, rename or delete a rig, add or remove a machine, draw or remove a cable, set one machine setting, and tint a machine or a cable; nothing else. A rig's own lifecycle is the one operation that does not open the rig's contents: a **duplicate** copies the rig and its layout under a new id (and changes nothing in the original), a **rename** moves the rig file, `setups/<id>.layout.yaml` and - when it named this rig - `inventory.active_setup` (one rewritten line in the owner's file, re-parsed through `Inventory` before it is written), and a **delete** removes the rig, its layout and its derived sheets and **clears** `active_setup` rather than leaving an active id that points at nothing. A target id that already exists is refused, never suffixed, and prose is never rewritten: setup ids are quoted by hand in `PROJECT_STATE`, the handoff and past sheets, so correcting those references stays the owner's edit. The browser sends an **operation** (`from`/`to`/`cable`, a `unit_id`, a `cascade` flag, a setting `key` + `value`, or a colour token) and never a rig document: the server loads the rig from disk, applies the operation to that model, and writes through `setupfile.write`, which refuses a result that would **introduce an error** (`new_errors` compares findings by code and the object they name, so a pre-existing error never blocks an unrelated edit), refuses to overwrite a file that moved since it was read, and replaces the file atomically. A setting is read from `graph.setting_form()` (the class's declared options and lanes, the rig's resolved value, and whether the rig set it), and written by `setupfile.set_setting()`, which refuses an undeclared key, a lane the setting does not apply to, or an illegal value, stores only a delta (a value equal to the documented default is removed), and passes through the same guard. A cable is gated by `port_link_ok` at the rig's resolved settings, its id is generated (`<signal>_<n>`) and its `signal` comes from the source port - never from the client. Removing a machine that still has cables requires `cascade`, and removing the clock master leaves `timebase.master` unset rather than dangling. Every write answers with the rebuilt graph plus `revision`/`can_undo`/`can_redo`; undo/redo is an in-memory per-rig stack that dies with the process, because the file is the truth and git is the durable record. A **removal is never blocked** - fewer cables cannot make a rig physically impossible, so deleting a cable or a machine writes without the guard (still atomically, still refusing a stale overwrite) and the canvas paints whatever the smaller rig now shows. A refusal may carry a **`hint`** - a permission such as `{"cascade": true}`, `{"as_planning": true}` or `{"reload": true}` - so the UI can offer the retry (or reload a stale canvas) while still naming no finding code.

## 11. Deliberately out of scope

Documented here so nobody re-adds them by accident:

- **Content:** patches, patterns, projects, samples, plugin state. A setup is a rig, not a session.
- **A per-rig grade.** A setting's grade is a fact about the device (§5). A rig may declare any legal setting and is never required to declare one this rig does not use; a rig never re-grades, and `content` is not a grade a value can hold - it is the absence of a field.
- **Room geometry and outlet counts** — useful later, but not modelled. Cable *lengths* are modelled as a plain `length_cm` on a connection (the cablebox prices them); where a cable physically runs, and how it is routed through the room, is not.
- **Exact pricing / appraisals:** only **sourced, dated estimates** (MSRP, used range, cable price), never a performance claim. A number without `price_source` + `price_checked` is reported as unsourced, and anything older than 180 days as stale. Collecting them is `pricing.py`'s job; a proposal only becomes data after an explicit `apply`.
- **Revision history / diffing of setups** — desirable, not designed.
- **Auto-generated gear:** no invented classes, no invented units, no invented defaults or specs.

## 12. Enforcement

- `.clinerules` Rule 0 points here and forbids mixing layers; Rule 1 requires inspecting inventory, setups and classes before answering routing questions; Rule 4 forbids asking for current menu states during onboarding; Rule 6 requires runbooks to resolve per-participant settings and sync via `active_setup`.
- `PROJECT_STATE.md` is the session handoff (what is done, what is next, open issues). This file is the contract.
- If a new requirement cannot be expressed without breaking a rule above, change **this file first**, then the schema, then the data — in that order.
