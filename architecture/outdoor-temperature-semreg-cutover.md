# Outdoor temperature SemReg cutover contract

> **License:** AGPL-3.0. Where the two outdoor temperatures of the controller are
> read and published through the eBUS driver.

This page covers the instantaneous `state.outdoor_temperature` and the rolling
`state.outdoor_temperature_avg24h`. They are two values with two elements; one
never stands for the other. The contract is evolving; nothing is stable before
Helianthus 1.0.

## Evidence

Start with the native [B524 wire contract](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524.md)
and [register catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md).
The catalog distinguishes read-only outdoor temperature at `RR=0x0073` from
the rounded average at `RR=0x0095`, updated every three hours. A register name
or implementation label alone does not qualify an installation.

The [semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md)
lists both rows. The [system feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go)
bind them to their elements. The public [GraphQL contract](https://github.com/Project-Helianthus/helianthus-docs/blob/main/api/graphql.md)
separately declares `system_state.outdoor_temperature` and
`system_state.outdoor_temperature_avg24h` as nullable floats.

**Proven — document agreement:** these public contracts distinguish the two
selectors and keep the average out of the instantaneous fact.
**Hypothesis — application to a target:** the read-only rows are declared by the
controller rule for the device-id and product-number pairs whose register matrix
row lists `RR=0x0073` (and `RR=0x0095` for the average), as the
[controller qualification](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/vaillant-controller-qualification-v1.md)
states, with the hardware test level recorded beside it. The
[qualification record](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-controller-qualification-v1.json)
and the [typed Thermal map](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json)
carry that declaration. Proven/Hypothesis/Unknown are evidence conclusions,
separate from acquisition, validity, freshness and admission.

## Registers and publication

| Value | Register and native contract | Feed and element |
| --- | --- | --- |
| Instantaneous `state.outdoor_temperature` | `PB=0xB5`, `SB=0x24`, `OP=0x02`, `GG=0x00`, `II=0x00`, `RR=0x0073`, destination `0x15`; initiator to target request, target to the same initiator value reply; profile-scoped IEEE-754 `f32` little-endian, `degC`. SI unit kelvin, degrees Celsius plus 273.15 | [`system.outdoor_air`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go): `thermal.measurement.outdoor_air_temperature`, `unit.kelvin`, system; grade Hypothesis |
| Rolling average `state.outdoor_temperature_avg24h` | Same service, operation, group, instance, destination and directions, but `RR=0x0095`; `f32` little-endian, `degC`; rounded rolling average. SI unit kelvin, degrees Celsius plus 273.15 | [`system.outdoor_average`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go): `thermal.measurement.outdoor_air_temperature_average`, `unit.kelvin`, system; grade Hypothesis |

The [typed Thermal map](fixtures/vaillant-semreg-thermal-map-v1.json) is bound to
an earlier element inventory. It lists the `RR=0x0095` row as `withheld` with the
loss `rolling_average_window_unrepresentable`, and that disposition describes
projecting the average into the instantaneous element, which stays forbidden.

The initiator address is binding evidence, not a constant selected here.
Destination alone never chooses byte order. Other controller families,
heat-pump codecs, `OP=0x06` namespaces, B509, system-flow, circuit and boiler
temperatures do not substitute for these observations. Neither row is a write
route.

## Value rules

| Value bytes or event | Meaning |
| --- | --- |
| `00 00 C0 3F` and other finite `f32` | Decoded with the codec and unit above |
| `00 00 00 00` | `0 °C`; zero is present, not missing or false |
| `00 00 C0 7F` | One documented NaN/no-data example. A NaN or infinity is not a measurement; this page claims no native meaning for every NaN pattern or infinity |
| Short, mismatched, failed or otherwise invalid reply | No measurement update; failure is not zero |

A retained observation keeps its original receipt; a delayed evaluation, cache
hit or repeated publication is not a new acquisition. No numeric outdoor
freshness or retention duration is established by these anchors.

## Where a client reads it

Both values are read from the shared graph with `semantic_v1_resources_list`,
`semantic_v1_traverse` and `semantic_v1_lens_get`. The native values are read from
the driver namespace `ebusreg` with `driver_members_list` and
`driver_member_get`: `query.system` with `system_state.outdoor_temperature` and
`system_state.outdoor_temperature_daily_average`. The MCP tool
`ebus_v1_semantic_system_get` still returns `state.outdoor_temperature` and
`state.outdoor_temperature_avg24h`; GraphQL declares the two `system_state`
fields named above. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Both values belong to the singleton system group
  `OP=0x02 GG=0x00 II=0x00` of the B524 semantic root, at `RR=0x0073` and
  `RR=0x0095`, exactly as the
  [typed Thermal map](fixtures/vaillant-semreg-thermal-map-v1.json) records
  them. The system group is a native resource of the controller; the outdoor
  sensor's own location is not a native resource of this namespace.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list no attachment that carries these values to another native resource, and
  each row of the typed map states that absence.
- **Element inventory.** The instantaneous target
  `thermal.measurement.outdoor_air_temperature` is a pack fact member on
  plane `control`, with resolved resource dimension `thermal.dimension.system`
  (`resource.thermal_system`) and no catalog reason. That copy is the SemReg
  definition. It does not attach register `RR=0x0073` to the thermal-system
  resource.
- **eBUS mapping.** The typed map records the native relation as unresolved,
  reason `catalog.reason.subject_unresolved`, and withholds the fact projection
  with that reason, no source key and no loss.
