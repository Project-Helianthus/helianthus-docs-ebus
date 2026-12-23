# Zone mode and preset: bounded SemReg cutover contract

> AGPL-3.0. Where the zone operating mode, preset and associated-circuit context
> are read and published through the eBUS driver, and where the write of the
> mode goes.

Temperature fields, schedules and operation commands are on their own pages.
Nothing here declares an API stable before Helianthus 1.0.

## Sources and evidence status

- [Native register catalog][native]: `GG=0x03 — Zones`, `opmode — Operation
  mode`, `sfmode — Special function`, `mctype — Circuit type`, `zmapping —
  Zone room temperature sensor mapping`, and `Enumerations that differ by family`.
- [Public semantic mapping][mapping]: `Zone Mode Derivation`, `Circuit Type
  Layer B — Derived Projections`, `Sources & FLAGS Verification`, and
  `SemReg thermal v1 read-only Vaillant mapping`.
- [Zone feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go)
  and [overrun feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go):
  the rows that bind the registers to elements.
- [Existing typed thermal mapping][thermal-map]: it covers two system
  temperatures and withholds an average; it contains no accepted zone-mode row.
- [Thermal pack definitions][pack]: `fields`, `dimensions`, `services`,
  `capabilities` and `operations`.

**Proven (source inspection only):** the behavior reported below exists in the
driver. This is implementation evidence, not proof of a native enum or
installation behavior. **Hypothesis:** source-specific native interpretations.
**Unknown:** disputed family labels, override precedence and a qualified
zone-to-circuit binding.

## Registers

Every row uses `PB=0xB5, SB=0x24, OP=0x02`, request initiator to qualified
controller target, response target to initiator. `z` is the native zone instance;
`c` is an independently qualified associated circuit instance. Neither is a
display ordinal.

| Input | Exact remaining selector | Catalog representation; interpretation limit |
| --- | --- | --- |
| Heating operating mode O | `GG=0x03, II=z, RR=0x0006` | u16 enum, no unit; common 0 off, 1 auto, 2 manual. Family candidate labels and value 3 conflict; retain raw bytes. |
| Special function S | `GG=0x03, II=z, RR=0x000E` | u8 enum, no unit; the driver decodes it as u16. Catalog Zones usage and family candidate quick-veto labels disagree. |
| Room sensor binding R | `GG=0x03, II=z, RR=0x0013` | u16 enum, no unit; room sensor assignment, not proven circuit identity. |
| Zone circuit assignment A | `GG=0x03, II=z, RR=0x001C` | raw bytes; profile-scoped native zero-based values, no +1 remapping. Signed/not-bound interpretation remains unconfirmed. |
| Circuit type T | `GG=0x02, II=c, RR=0x0002` | u16 enum; type 2 is fixed-value, not native cooling mode. |
| Circuit cooling-enabled C | `GG=0x02, II=c, RR=0x0006` | catalog/public mapping Boolean u8; a qualified false is evidence, not absence. |
| Quick-veto context | `GG=0x03, II=z, RR=0x0008/0x0026/0x001E/0x0024` | Catalog setpoint f32 °C, duration f32 hours, end time/date; family candidate units/encodings remain disputed. |
| Holiday context | `GG=0x03, II=z, RR=0x0003/0x0004/0x0005/0x0020/0x0021` | Catalog start/end date, setpoint f32 °C, end/start time; configuration alone does not establish an active holiday. |

The catalog separately names cooling operating mode at `GG=0x03, II=z,
RR=0x0001`, special-function state at `RR=0x001B` and zone cooling-enabled at
`RR=0x0029`. None is a substitute for the rows above. OP=0x06, another zone,
another circuit or a UI label never substitutes. FLAGS, readable values and
candidate write encodings establish no writable support.

## Published

| Register | Feed | Element, subject and value |
| --- | --- | --- |
| `GG=0x03 RR=0x0006` | [`zone.heating_mode`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go), grade Hypothesis | `thermal.mode.zone` on the zone. VRC700 family: 0 `off`, 1 `auto`; 2 (day) and 3 (setback) have no symbol. VRC720 family: 0 `off`, 1 (time controlled) `auto`; 2 (manual) has no symbol |
| `GG=0x03 RR=0x001B` (and circuit `RR=0x001D`) | [overrun rows](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) | Overrun facts on the system. VRC700 family zone codes: 1 `thermal.overrun.one_time_ventilation`, 3 `thermal.overrun.party`, 5 `thermal.overrun.one_day_away`, 6 `thermal.overrun.one_day_at_home`, 10 `thermal.overrun.hvac_system_off`; 4, 7 and 8 name no overrun. VRC720 family: 1 and 10 as above |

The pack's `comfort` and `eco` zone symbols have no justified source equivalence
here; there is no default-to-comfort or away-to-eco mapping. A code without a
symbol stays native.

## Kept native

A published `auto` or `off` is the heating mode of `RR=0x0006`; it does not
assert system shutdown, zero heat flow, disabled frost protection or a schedule.
Manual heating, manual cooling, presets, allowed modes, quick-veto activity and
its expiry have no element in this mapping.

The driver's native zone view renders O and S with the circuit context:

- O=0 is `off`, O=1 is `auto`; with O=2, T=2 gives `cool` and any other or
  missing T gives `heat`. A nil or unknown O gives `auto`.
- S=2 gives preset `quickveto`, S=3 or 4 gives `away`; otherwise `schedule` for
  `auto` and `manual` for the rest. S=1, 5, 6 and other values are not
  recognized; the catalog names ventilation/home/load for some of them, so
  unrecognized does not mean inactive.
- Allowed modes are `[off]` for T=0, `[off,auto,cool]` for T=2 and
  `[off,auto,heat]` for all other or missing T. Cooling-enabled C is not an
  input.
- The circuit T comes from the room-sensor binding R: nil, 0, 0xFF, 0xFFFF and
  out-of-range values fall back to the zone instance; values 1..0x20 become value
  minus one. The catalog calls R a room sensor binding and A the zone circuit
  assignment, so neither this subtraction nor an equal instance number
  establishes native association.

These rules conflict with the catalog's fixed-value meaning of type 2 and are
not proofs. They do not combine into an admitted fact.

An operating mode O outside 0..2 gives the default `auto` with preset
`schedule`, unless a recognized special function S overrides the preset.

## Where a client reads it

The published mode and overruns are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native view is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.zones` with
`zone_config.operating_mode`, `zone_config.preset`,
`zone_config.allowed_modes`, `zone_config.quick_veto`,
`zone_config.quick_veto_expiry` and `zone_state.zone_special_function_mode`. The
tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Operating mode O, special function S, room sensor
  binding R, zone circuit assignment A and the quick-veto and holiday context
  belong to the zone instance `OP=0x02 GG=0x03 II=zone` of the controller's
  B524 namespace, whose instance number is local to that controller. Circuit
  type T and cooling-enabled C belong to a circuit instance
  `OP=0x02 GG=0x02 II=circuit`, a different native resource.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-zone` (`relation_candidate`: the zone instance
  exists only inside the controller's namespace) and
  `SRC-SD05-zone-room-unit` (`relation_candidate` for R, whose room-unit end is
  a gateway-policy resolution). The zone-to-circuit attachment that T and C
  need is `SRC-SD06-zone-to-circuit` (`unresolved`: the native statements name
  different registers) and `SRC-SD07-zone-to-circuit-fallback` (`absent`:
  equal instance numbers are never a relation basis). No candidate therefore
  joins T or C to a zone.
- **Element inventory.** The target `thermal.mode.zone` is `member` in the
  control plane, and its subject kind is a zone. Preset, allowed modes and
  quick-veto activity have no element inventory entry.

## Write route

The zone mode write uses `GG=0x03` `RR=0x0006`, `PB=0xB5 SB=0x24 OP=0x02`, at the instance that is the zone's native position, the selector `development/ha-integration.md` documents for the existing write.

The native value is the register's documented enumeration. No temperature conversion applies.

The admitted range is the enumeration the device reports for that register in its B524 description record where that query exists and the device answers it. The register-map values apply only where no query exists. Where the query exists but the device returns no reply or no result, the limits stay unknown and the documented values are not substituted. Unknown limits do not remove the setting and refuse no value for its range: the write is allowed.

The regulator decides about the write: its reply and the readback are the result. Acknowledgement is the target's response to the initiator-to-target telegram (eBUS data link layer V1.3.1). Readback is one read of `RR=0x0006` in the same lifecycle generation after the response.

The capability is published where the controller rule declares `RR=0x0006` for the zone. The B524 access flag of a reply and the description record do not add or remove it: both are information, and bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06). A zone without a declared `RR=0x0006` has no capability for this key, and its service states that it has none. The operation is EE04's inventory entry for this selector.

The driver publishes no zone mode capability today. The setting is written with
the driver method `set_zone_config`, field `heating_zone_operating_mode`, through
`driver_method_call`.

## Open points

- Family-specific enum reconciliation, scalar width qualification, actual
  circuit association, override precedence and the heating-versus-whole-zone
  equivalence are not established.
- The route above states the capability; the driver publishes none for the zone
  mode.

[native]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md
[mapping]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md
[thermal-map]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json
[pack]: https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go
