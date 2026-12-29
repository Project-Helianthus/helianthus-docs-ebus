# B524 MCP Semantic Plane Mapping (Helianthus)

> **License:** AGPL-3.0. This file documents Helianthus-specific semantic mapping, not protocol-level specifications.
>
> For the B524 wire protocol, see [`../protocols/vaillant/ebus-vaillant-b524.md`](../protocols/vaillant/ebus-vaillant-b524.md).
> For the register catalog, see [`../protocols/vaillant/ebus-vaillant-b524-register-map.md`](../protocols/vaillant/ebus-vaillant-b524-register-map.md).

This document maps B524 registers to the fields of the eBUS driver's native records and to the elements the driver publishes into the shared graph. Only registers the eBUS driver (helianthus-ebusreg `driver/vaillant/`) reads are listed. The **S** prefix in the register map's Notes column marks these registers.

Vocabulary: a native record on this page is one data family of the eBUS driver, an attribute of the driver namespace `ebusreg` such as `query.zones`, and a derived projection is driver runtime logic. Neither is a plane, a lens or a target projection of the [common semantic contract](https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/graph.md).

A client reads published elements with `semantic_v1_resources_list`, `semantic_v1_traverse` and `semantic_v1_lens_get`, and native records with `driver_members_list` and `driver_member_get`, as listed in the gateway's [tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

Related architecture:
- Structural decision catalog: [`./b524-structural-decisions.md`](./b524-structural-decisions.md)
- Discovery flow: [`./semantic-structure-discovery.md`](./semantic-structure-discovery.md)
- Operations-first invariants: [`./b524-namespace-invariants.md`](./b524-namespace-invariants.md)

---

## `ebus_v1_semantic_system_get`

Source: the system reader of the eBUS driver, [`semantic_vaillant_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_system.go). The same record is the driver attribute `query.system`.

| Semantic Path | B524 | Type |
|---------------|------|------|
| `state.system_off` | GG=0x00, RR=0x0007 | bool |
| `state.energy_manager_state` | GG=0x00, RR=0x0048 | u16 (enum) |
| `state.water_pressure` | GG=0x00, RR=0x0039 | f32 |
| `state.flow_temperature` | GG=0x00, RR=0x004B | f32 |
| `state.outdoor_temperature` | GG=0x00, RR=0x0073 | f32 |
| `state.outdoor_temperature_avg24h` | GG=0x00, RR=0x0095 | f32 |
| `state.maintenance_due` | GG=0x00, RR=0x0096 | bool |
| `state.hwc_cylinder_temperature_top` | GG=0x00, RR=0x009D | f32 |
| `state.hwc_cylinder_temperature_bottom` | GG=0x00, RR=0x009E | f32 |
| `config.adaptive_heating_curve_enabled` | GG=0x00, RR=0x0014 | bool |
| `config.alternative_point` | GG=0x00, RR=0x0022 | f32 |
| `config.heating_outdoor_bivalence_temperature_limit` | GG=0x00, RR=0x0023 | f32 |
| `config.dhw_bivalence_point` | GG=0x00, RR=0x0001 | f32 |
| `config.dhw_bivalence_point_bound` | derived (controller-profile lookup; no register) | object: `min_c`, `max_c`, `source`, `reason`, `profile`, boolean `narrowed_only` |
| `config.hc_emergency_temperature` | GG=0x00, RR=0x0026 | f32 |
| `config.hwc_max_flow_temp_desired` | GG=0x00, RR=0x0046 | f32 |
| `config.room_humidity_limit_maximum` | GG=0x00, RR=0x000E | u16 |
| `properties.hydraulic_scheme_code` | GG=0x00, RR=0x0036 | u16 |
| `properties.functional_module_configuration_code` | GG=0x00, RR=0x002F | u16 |

`config.dhw_bivalence_point_bound` is the active write bound of
`dhw_bivalence_point`, not a register value. It is resolved from the exact
controller identity (device identifier, raw software, raw hardware, API
version and revision) in registry discovery/import metadata. The API fields
correspond to OP=00h `0006h` `interface_version` and `0007h`
`interface_revision`. Bound resolution performs no bus I/O or on-demand
system-information identifier reads; existing polling does not acquire those
two identifiers. Today even the seeded BASV0 identity resolves to
`unknown_profile`, so every bound is the policy window `-20..50` with
`source: unmatched_policy`. The `controller_profile` source can appear only
after gateway issue
[#1034][gateway-bound-discovery]
acquires both identifiers in discovery. A match identifies an observation
context, not the target installation: the profile bound remains a
**Hypothesis** there. It may narrow but never widen the policy window
`-20..50`, using `min = max(profile min, -20)` and
`max = min(profile max, 50)`. An empty intersection falls back to
`unmatched_policy` with reason `invalid_bound`; otherwise the source remains
`controller_profile` with the matched profile identity.
The empty-intersection fallback bound is the policy window `-20..50`.
The policy window equals the range the gateway accepted before profiles
existed, so v1 clients see no change; narrowing applies only on a qualified
profile match. The required boolean
`narrowed_only` (GraphQL `narrowed_only: Boolean!`) is true for every
profile-sourced bound and false for `unmatched_policy`, including when the
profile equals the window. Widening requires installation-qualified evidence
(for example, a description of the target installation's own selector,
future work); no seeded profile provides it. The sole seeded BASV0 bound
`-20..20` narrows the policy window on a qualified match.

Resolution uses current registry metadata at validation and at publication;
published bounds update on the next system publication. A controller swap at
the same address retains the registry identity until the metadata changes,
so the identity can be stale. Before the first resolution, MCP omits the
bound entirely and GraphQL returns `null`. Empty optional `reason` and
`profile` strings are omitted in MCP and `null` in GraphQL. Registry/invoker
writes through `ebus_v1_rpc_invoke` have no API qualifier and always apply the
unmatched policy. Every numeric configuration write rejects `NaN` and
positive or negative infinity before encoding, with `success: false` and no
bus request. The rules are in [`../api/graphql.md`](https://github.com/Project-Helianthus/helianthus-docs/blob/main/api/graphql.md) under
"System Config Write Bounds".

[gateway-bound-discovery]:
  https://github.com/Project-Helianthus/helianthus-gateway/issues/1034

## SemReg publication

The [feed tables](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds.go) bind each register to one element of the thermal pack; the unit is `unit.kelvin` for a temperature, `unit.ratio` for a ratio, `unit.pascal` for a pressure and `unit.second` for a duration.

| SemReg element | Subject | SI conversion | Evidence grade | Publisher | Feed |
| --- | --- | --- | --- | --- | --- |
| `thermal.measurement.outdoor_air_temperature` | system outdoor air, `GG=0x00 RR=0x0073` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go) |
| `thermal.measurement.outdoor_air_temperature_average` | system outdoor air average, `GG=0x00 RR=0x0095` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go) |
| `thermal.measurement.system_flow_temperature` | system flow `GG=0x00 RR=0x004B` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go) |
| `thermal.measurement.system_water_pressure` | system, gauge pressure, `GG=0x00 RR=0x0039` | pascal = bar times 100000 | Hypothesis | `ebusreg` | [`feeds_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go) |
| `thermal.status.maintenance` | system, `GG=0x00 RR=0x0096` | symbol: 1 or true is due, 0 or false is clear | Hypothesis | `ebusreg` | [`feeds_system.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go) |
| `thermal.measurement.circuit_flow_temperature` | circuit flow `GG=0x02 RR=0x0008` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) |
| `thermal.setpoint.circuit_flow_temperature` | circuit, `GG=0x02 RR=0x0007` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) |
| `thermal.measurement.circuit_humidity` | circuit, `GG=0x02 RR=0x0022` | ratio = percent divided by 100 | Hypothesis | `ebusreg` | [`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) |
| `thermal.measurement.dew_point` | circuit, `GG=0x02 RR=0x0023` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) |
| `thermal.measurement.pump_running_time` | circuit pump, `GG=0x02 RR=0x0024` | second = hour times 3600; 4294967295 is no value | Unknown | `ebusreg` | [`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) |
| `thermal.measurement.air_temperature` | zone room, `GG=0x03 RR=0x000F` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.measurement.humidity` | zone, `GG=0x03 RR=0x0028` | ratio = percent divided by 100 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.setpoint.temperature_setpoint` | zone, `GG=0x03 RR=0x0022` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.setpoint.occupied_cooling` | zone, `GG=0x03 RR=0x0023` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.setpoint.unoccupied_heating` | zone, `GG=0x03 RR=0x0009` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.mode.zone` | zone, `GG=0x03 RR=0x0006` | symbol per family value table | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.measurement.valve_position` | zone terminal unit, `GG=0x03 RR=0x0012` | ratio = status 0 or 1 | Hypothesis | `ebusreg` | [`feeds_zone.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) |
| `thermal.measurement.dhw_temperature` | hot-water measured `GG=0x01 RR=0x0005` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go) |
| `thermal.setpoint.dhw_temperature_setpoint` | hot water, `GG=0x01 II=0x00 RR=0x0004` | kelvin = degrees Celsius plus 273.15 | Proven | `ebusreg` | [`feeds_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go) |
| `thermal.mode.dhw` | hot water, `GG=0x01 II=0x00 RR=0x0003` | symbol per family value table | Hypothesis | `ebusreg` | [`feeds_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go) |
| `thermal.overrun.one_time_ventilation` | system, zone special function `GG=0x03 RR=0x001B` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.overrun.party` | system, `GG=0x03 RR=0x001B`, `GG=0x02 RR=0x001D`, `GG=0x01 RR=0x000F`, `GG=0x00 RR=0x00A4` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.overrun.one_day_away` | system, `GG=0x03 RR=0x001B`, `GG=0x02 RR=0x001D`, `GG=0x01 RR=0x000F` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.overrun.one_day_at_home` | system, `GG=0x03 RR=0x001B`, `GG=0x02 RR=0x001D`, `GG=0x01 RR=0x000F` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.overrun.one_time_dhw` | system, `GG=0x02 RR=0x001D`, `GG=0x01 RR=0x000F` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.overrun.hvac_system_off` | system, `GG=0x03 RR=0x001B`, `GG=0x01 RR=0x000F`, `GG=0x09 RR=0x0004`, `GG=0x00 RR=0x00A4` | symbol `active` per family code | Hypothesis | `ebusreg` | [`feeds_overrun.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) |
| `thermal.measurement.heat_generator_flow_temperature` | boiler flow, B509 `OP=0x0D` selector `18 00` `DATA2c` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | no row in `heat/`: [`thermal_boiler_publication.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/thermal_boiler_publication.go) |
| `thermal.limit.heat_generator_heating_flow_temperature_maximum` | heat generator, B509 register `0x0E04` | kelvin = degrees Celsius plus 273.15 | Proven | `ebusreg` | [`boiler_settings.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/boiler_settings.go) |
| `thermal.limit.heat_generator_dhw_charging_flow_temperature_maximum` | heat generator, B509 register `0x0F04` | kelvin = degrees Celsius plus 273.15 | Proven | `ebusreg` | [`boiler_settings.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/boiler_settings.go) |
| `thermal.measurement.refrigerant_high_side_pressure` | interface unit refrigerant circuit, gauge, B509 `54 02 00 6A 09` | pascal = bar times 100000 | Hypothesis | `ebusreg` | [`feeds_heatpump.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_heatpump.go) |
| `thermal.measurement.refrigerant_evaporating_temperature` | interface unit refrigerant circuit, B509 `54 02 00 A7 0E` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | [`feeds_heatpump.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_heatpump.go) |
| `thermal.measurement.compressor_speed` | interface unit compressor, B509 `54 02 00 0D 0A` | per second = revolutions per second | Hypothesis | `ebusreg` | [`feeds_heatpump.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_heatpump.go) |
| `thermal.measurement.refrigerant_condensing_temperature` | interface unit refrigerant circuit, B509 `54 02 00 A6 0E` | kelvin = degrees Celsius plus 273.15 when released | Unknown, held | `ebusreg` | [`feeds_heatpump.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_heatpump.go) |

The publisher also stages the relations `thermal.relation.system_member`, `thermal.relation.pump_member` and `thermal.relation.fluid_supply` ([`relations.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/relations.go)). A zone assignment of `0x00FF`, a value above `0xFF` or an inactive circuit yields no `fluid_supply`.

Kept native, and why:

- B509 `0D 14 00` and `0D 15 00`: the pressure reference is unresolved.
- B509 `54 02 00 A6 0E`: the condensing-temperature name is provisional,
  so the declared element is held from publication.
- B509 `0D E4 00`: the compressor state table is unresolved, so this value
  supplies no heat-generator operating fact.
- The other scheduled refrigerant and compressor readings have no element
  binding in the heat-pump feed. Heat output and thermal power have no
  documented register bound to their respective elements.

- `GG=0x00 RR=0x0007` system switch: the system switch is not a mode fact.
- `GG=0x00 RR=0x0047` emergency operation: not a documented fault symbol.
- `GG=0x00 RR=0x003E`, `0x003D`, `0x005E` environmental, solar and heat-recovery yield: no pack element.
- `GG=0x00 RR=0x000F` hybrid control mode, `0x00F2` and `0x0071` holiday dates, `GG=0x09 RR=0x0002` and `GG=0x00 RR=0x0016` ventilation mode: no pack element.
- `GG=0x00 RR=0x009F`/`0x00A0` and `GG=0x08 RR=0x0005`/`0x0006`: a store sensor with no cylinder identity.
- `GG=0x01 RR=0x0006` pump active, `0x0008` flow setpoint: no matching element on the hot-water subject. The special function states at `GG=0x01 RR=0x000F`, `GG=0x02 RR=0x001D` and `GG=0x03 RR=0x001B` stay native beside the overrun elements their codes feed.
- `GG=0x02 RR=0x0006` circuit cooling enabled: no element. `0x0004` return setpoint, `0x0019` external demand, `0x001F` outdoor limit, `0x001E` circuit state, `0x001B` pump status, `0x0021` mixer position, `0x0025` pump starts, `0x000F` heating curve: no matching element.
- `GG=0x03 RR=0x0014` heating computed effective: a separate value from the manual setpoint. `0x0015` cooling effective, `0x0002` cooling setpoint, `0x0001` cooling mode, `0x0007` comfort setpoint (its name is not final): native.
- The capability `thermal.capability.read.circuit` has a feed row on `GG=0x02 RR=0x0008`, and the publisher stages no read capability.

## Write route

The B524 register map names no system-mode register. The write route of system mode is an open point: no selector is declared on this page. No documented range is substituted for an unnamed register. No system-mode capability is published while no selector is named, because there is nothing to write to. Once one is named, the B524 access flag forbids no write: bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06), and the regulator's reply and the readback are the result. Acknowledgement, when a selector is named, is the target's response to the initiator-to-target telegram. Readback is not established while the register stays unnamed. The operation is EE04's.

## SemReg thermal v1 read-only Vaillant mapping

**Contract revision:** [`helianthus.docs.ebus.b524-semreg-thermal/v1`](./fixtures/vaillant-semreg-thermal-map-v1.json).

This narrow, read-only mapping documents two B524 controller observations for a
future qualified gateway binding. The linked typed index is the mechanically
checked source for exact selectors, native keys, native resources, relation
candidates, target definitions with their element inventory dispositions,
dispositions, loss, applicability, native distinctions, and non-claims. This
text explains those boundaries without enabling a gateway surface.

Each row uses the complete native selector. `PB=0xB5`, `SB=0x24`, and
`OP=0x02` identify a B524 local-controller read. `II=0x00` is the current
`regulatorInstance` used by the driver poller. A qualified runtime binding
must retain its own asset, service, source, source epoch, driver generation,
evidence reference, qualification, freshness, and semantic revision. Those
identities are separate from the row identity below.

The `f32` little-endian decoding in this contract is limited to a request from
the qualified initiator to controller destination `0x15`, followed by a value
from target to initiator, for the device-id pairs the register matrix lists
for these rows. The initiator QQ
is binding evidence and is not a hard-coded address in this public mapping. It
does not generalize B524 float byte order: HMU destination `0x08` is
big-endian and is not a substitute for these rows.

| Native key | Native wire value / unit | Native resource | Relation candidates | Target definition | Element inventory | Gateway field | Disposition |
| --- | --- | --- | --- | --- | --- | --- | --- |
| `PB=0xB5 SB=0x24 OP=0x02 GG=0x00 II=0x00 RR=0x0073` | IEEE-754 `f32` little-endian / `degC`. SI unit kelvin, degrees Celsius plus 273.15 | `b524_semantic_root`, system group `OP=0x02 GG=0x00 II=0x00` | None; absence stated | `thermal.measurement.outdoor_air_temperature` | `member`; plane `control`; resource dimension `thermal.dimension.system` (`resource.thermal_system`); no catalog reason | `state.outdoor_temperature` | **Declared.** Publisher `ebusreg`. Grade Hypothesis. Hardware test level `declared`. |
| `PB=0xB5 SB=0x24 OP=0x02 GG=0x00 II=0x00 RR=0x004B` | IEEE-754 `f32` little-endian / `degC`. SI unit kelvin, degrees Celsius plus 273.15 | `b524_semantic_root`, system group `OP=0x02 GG=0x00 II=0x00` | None; absence stated | `thermal.measurement.system_flow_temperature` | `member`; planes `energy` and `hydraulic`; resource dimension `thermal.dimension.system` (`resource.thermal_system`); no catalog reason | `state.flow_temperature` | **Declared.** Publisher `ebusreg`. Grade Hypothesis. Hardware test level `declared`. |
| `PB=0xB5 SB=0x24 OP=0x02 GG=0x00 II=0x00 RR=0x0095` | IEEE-754 `f32` little-endian / `degC`; rounded average updated every three hours | `b524_semantic_root`, system group `OP=0x02 GG=0x00 II=0x00` | None; absence stated | — | — | `state.outdoor_temperature_avg24h` | **Withheld.** It is a rolling aggregate, not an instantaneous `thermal.measurement.air_temperature` value. This typed index defines no aggregate/window fact; the driver feed publishes it as `thermal.measurement.outdoor_air_temperature_average` (see [SemReg publication](#semreg-publication)). |

Each row is keyed by the native identity of its value. The gateway field is a
member of the row, never its key. Each row attaches to the native resource
`b524_semantic_root`, the B524 semantic root of the
[structural relation candidates](./fixtures/structural-relation-candidates-v1.json),
through its singleton system group. That fixture lists no attachment that
carries these values to another native resource, so each row states the
absence and its reason. A relation candidate reference names a row of that
fixture; every endpoint it names must be a native resource the index lists,
and one of them must be the row's own.

The outdoor and system-flow rows are declared for the device-id and
product-number pairs whose register matrix lists the register. Publisher
`ebusreg`. Grade Hypothesis. Hardware test level `declared`.
The rolling-average row has no SemReg element in this typed index, which is bound to an earlier element inventory.
The element-inventory column is the SemReg catalog copy. Each of those two
rows also has an eBUS mapping: the native relation stays unresolved, reason
`catalog.reason.subject_unresolved`, and the fact projection is withheld with
that reason, no source key and no loss. The mapping names no relation
instance and no resource. Catalog membership does not attach the controller
register to the thermal-system resource.
This mapping forms no extra FactKey axis, carries no role in dimension text,
and places no thermal quantity on a common resource. The native value keeps
its native unit. The qualified asset and `thermal.service.system` identity are
separate runtime service/binding metadata; neither is inferred from a public
zone, GraphQL, or display ID. The
[controller qualification sidecar](./fixtures/vaillant-controller-qualification-v1.json)
binds to these rows by native key in its `thermal_rows` member.

The typed lifecycle vector preserves `received_at` and `receipt_monotonic` from
the retained native observation. A caller supplies the separate delayed
evaluation context (`evaluated_at` and `evaluate_monotonic`); it cannot replace
receipt fields. Freshness uses elapsed monotonic time on these axes. The checked
vector deliberately has distinct receipt and evaluation values (`R != E`).

### Native boundaries and non-claims

- `OP=0x06, GG=0x01, RR=0x0015` is a separate controller-side primary
  heat-generator status selector. Its value layout and flow-temperature
  interpretation remain unverified; it is not a substitute for
  `OP=0x02, GG=0x00, RR=0x004B`.
- B509 is a different `PB/SB` service family and is not evidence for either
  B524 row. The B509 boiler flow-temperature path remains separately owned.
- The rows do not establish a write route, operation authority, topology,
  multi-zone identity, full `thermal.service.system` capability, full Portal
  descriptor, Prometheus metric, eeBUS output, Matter output, deployment, or
  hardware qualification.
- A malformed, unavailable, stale, conflicting, or unqualified observation is
  not a fallback trigger. A consuming runtime must preserve the native evidence
  and publish an explicit unavailable, withheld, or loss disposition under its
  own accepted lifecycle policy.

The B524 register catalog identifies `0x004B` and `0x0073` as read-only
controller values and `0x0095` as a rounded three-hour-updated average. That
evidence supports only the exact rows above. It does not widen this mapping to
other B524 groups, instances, opcodes, or device families.

## Circuits (`query.circuits`)

Source: the circuit readers of the eBUS driver, [`semantic_vaillant_circuits.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_circuits.go).

Ownership note:
- `circuit_status.managing_device` is a semantic contract, not a direct single-register read.
- The driver emits explicit ownership only for proven topologies.
- For the currently proven live topology (`hydraulic_scheme_code=1`, `functional_module_configuration_code=2`, FM5 interpreted), all discovered circuits are marked as managed by `VR_71` (`FUNCTION_MODULE`, address `0x26`).
- Unproven topologies are emitted as `UNKNOWN`; the driver does not synthesize a replacement threshold heuristic.
- Broader architectural treatment of FM3/FM5/VR66 as functional-module families is documented in [`./functional-modules.md`](./functional-modules.md).

| Semantic Path | B524 | Type | Notes |
|---------------|------|------|-------|
| `circuit_state.circuit_flow_temperature_setpoint` | GG=0x02, RR=0x0007 | f32 | |
| `circuit_state.circuit_flow_temperature` | GG=0x02, RR=0x0008 | f32 | |
| `circuit_state.circuit_state` | GG=0x02, RR=0x001E | enum (u16): STANDBY/HEATING/COOLING/DHW | **Candidate (Hypothesis)**: naming-based, not hardware-correlated; see the selector assignment note |
| `circuit_state.circuit_pump_unknown_8` | GG=0x02, RR=0x001B | u16 (raw) | **Candidate (Hypothesis)**: raw value; Boolean reading (nonzero = active) is the driver's current interpretation, not hardware-correlated. Circuit-level observation only; not a source for any boiler field |
| `circuit_state.calc_flow_temp_c` | GG=0x02, RR=0x0020 | f32 | Raw evidence only, not a temperature; the value stays unavailable |
| `circuit_state.circuit_mixer_position` | GG=0x02, RR=0x0021 | f32 | |
| `circuit_state.circuit_room_humidity` | GG=0x02, RR=0x0022 | f32 | |
| `circuit_state.circuit_dew_point_temperature` | GG=0x02, RR=0x0023 | f32 | |
| `circuit_state.circuit_pump_operating_time_total` | GG=0x02, RR=0x0024 | u32 | |
| `circuit_state.circuit_pump_start_count_total` | GG=0x02, RR=0x0025 | u32 | |
| `circuit_config.circuit_heating_curve_factor` | GG=0x02, RR=0x000F | f32 | |
| `circuit_config.heating_circuit_flow_temperature_setpoint_maximum` | GG=0x02, RR=0x0010 | f32 | |
| `circuit_config.circuit_flow_temperature_setpoint_minimum` | GG=0x02, RR=0x0012 | f32 | |
| `circuit_config.heating_circuit_outdoor_temperature_limit_maximum` | GG=0x02, RR=0x0014 | f32 | |
| `circuit_config.circuit_room_temperature_influence_mode` | GG=0x02, RR=0x0015 | u16 | Register `room_temperature_control_mode` |
| `circuit_status.managing_device` | derived semantic ownership | object | |
| `circuit_config.circuit_cooling_enabled` | GG=0x02, RR=0x0006 | bool (u8) | |
| `circuit_status.circuit_type` | GG=0x02, RR=0x0002 | u16 | |
| `circuit_status.has_mixer` | GG=0x02, RR=0x0002 | u16 | Register reading `mixer_circuit_type_external` |
| `circuit_config.circuit_special_function_mode` | OP=0x02, GG=0x02, II=dynamic, RR=0x001D | u8 enum, no unit | Hypothesis: candidate circuit special function mode and family enumeration. Wire qualification: **Unknown**; no writable behavior established. VRC720 family: 0=no quick mode; 6=one-time cylinder loading; 255=no action needed. VRC700 family: 0=no quick mode; 2=party; 4=one-day holiday; 5=one-day bank holiday; 6=cylinder boost; 255=no action needed. Consumer projection pending coordinated implementation |

**Selector assignment (`circuit_state` / `pump_status`):** the circuit state
enumeration (raw 0 = STANDBY, 1 = HEATING, 2 = COOLING, 3 = DHW) is read from
RR=0x001E (`circuit_state`) and the pump status from RR=0x001B
(`circuit_pump_unknown_8`; the meaning of that register is a **candidate
(Hypothesis)**, see the evidence status below), as assigned in the
[B524 register map](../protocols/vaillant/ebus-vaillant-b524-register-map.md#circuit-state-enum).
Earlier revisions of this table had the two selectors swapped.

Evidence status: the `circuit_state` mapping at RR=0x001E is a **candidate**
(Hypothesis). It derives from observed Vaillant naming (`circuit_status_circuit`,
"Status circuit") and the myVaillant `circuitState` correspondence; naming does
not establish the register's value layout, and no native observation has been
correlated against RR=0x001E. The qualification path is a live correlation of
the four states (standby, heating, cooling, DHW) against the regulator display
on an existing site during the planned gateway smoke session. Until then,
consumers must treat the enumeration as a candidate. A raw state value outside
0–3 is published as `unknown_<raw>`. RR=0x001B is recorded strictly as the
circuit-level `pump_status` observation; it is not a source for any boiler
field. Its value is raw, and only the idle value 0 has been observed; the
Boolean decoding (nonzero = active) is a candidate interpretation, and the
register map does not distinguish a pump status from a competing state
enumeration reading. The qualification path is an on-state correlation against the circuit's own
pump (the functional-module-managed circuit pump) and its native telegram in
the planned smoke session; a boiler pump observation cannot qualify it. The correction is tracked in
[helianthus-gateway#1004](https://github.com/Project-Helianthus/helianthus-gateway/issues/1004)
and the boiler-side follow-up in
[helianthus-gateway#1012](https://github.com/Project-Helianthus/helianthus-gateway/issues/1012).

Consumer note:
- `circuit_config.circuit_cooling_enabled` remains a raw native field derived from `GG=0x02 RR=0x0006`.
- It is **not** yet a validated Home Assistant-facing configuration contract.

## Zones (`query.zones`)

Source: the zone readers of the eBUS driver, [`semantic_vaillant_zones_slow_config.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_zones_slow_config.go) and [`semantic_vaillant_zone_snapshots.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_zone_snapshots.go).

| Semantic Path | B524 | Type |
|---------------|------|------|
| `zone.name` | GG=0x03, RR=0x0016 | string |
| `zone_config.operating_mode` | derived from GG=0x03 RR=0x0006 + 0x000E | — |
| `zone_state.zone_room_temperature` | GG=0x03, RR=0x000F | f32 |
| `zone_config.target_temp_c` | GG=0x03, RR=0x0022 (primary), 0x0014 (fallback) | f32 |
| `zone_state.zone_room_humidity` | GG=0x03, RR=0x0028 | f32 |

### Zone Mode Derivation

The `operating_mode` and `preset` of the zone record are derived from:
- `heating_operation_mode` (0x0006): opmode enum (0=off, 1=auto, 2=manual)
- `current_special_function` (0x000E): sfmode enum (2=quickveto, 3/4=away)
- Associated circuit's `cooling_enabled` (GG=0x02 RR=0x0006): determines heat vs cool capability for the zone

## Hot water (`query.dhw`)

Source: the hot-water readers of the eBUS driver, [`semantic_vaillant_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_dhw.go).

| Semantic Path | B524 | Type |
|---------------|------|------|
| `dhw_config.dhw_operating_mode` | GG=0x01, RR=0x0003 | u16 (derived) |
| `dhw_state.dhw_temperature` | GG=0x01, RR=0x0005 | f32 |
| `dhw_config.dhw_temperature_setpoint` | GG=0x01, RR=0x0004 | f32 |
| `dhw_state.dhw_special_function_mode` | GG=0x01, RR=0x000D | u16 (special function) |

## Boiler status (`query.boiler_status`)

Source: the boiler readers of the eBUS driver, [`semantic_vaillant_boiler.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_boiler.go).

The current PASS-profile boiler status record is no longer a B524-only composite. Helianthus now prefers direct boiler-family B509 reads for the boiler surface and keeps only a small B524 fallback/mirror set in the controller path.

Authoritative direct-boiler mapping:
- see [`../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md`](../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md)

The B524 contribution that still feeds the current boiler record is:

| Semantic Path | B524 | Type | Notes |
|---------------|------|------|-------|
| `boiler_state.flow_temperature` | OP=0x02, GG=0x00, II=0x00, RR=0x004B | f32 | Age-bounded system-flow mirror from the same controller; a successful direct B509 flow read wins within the tick. This is implementation behavior, not native source equivalence. |
| `boiler_state.dhw_temperature_c` | GG=0x01, RR=0x0005 | f32 | Controller mirror from DHW group |
| `boiler_state.dhw_target_temperature_c` | GG=0x01, RR=0x0004 | f32 | Controller mirror from DHW group |
| `boiler_config.dhw_operating_mode` | GG=0x01, RR=0x0003 | u16 | Decoded into the public enum string |

The [boiler temperature SemReg mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/boiler-temperature-semreg-mapping.md)
defines the two boiler fields. The `RR=0x004B` mirror of the native record is
not a source of `thermal.measurement.heat_generator_flow_temperature`: its
native identity remains controller system flow, not qualified B509 boiler
flow or boiler return. No boiler return value is published.

**Proven (implementation behavior):** the driver leaves
`boiler_diagnostics.heating_status_raw` unset when the boiler read is unavailable;
neither circuit 0 nor the semantic cache supplies that diagnostic. Circuit
state (`OP=0x02, GG=0x02, II=<circuit>, RR=0x001E`) and pump observations
(`OP=0x02, GG=0x02, II=<circuit>, RR=0x001B`) are published only on the circuit
surface. These controller observations are distinct from direct B509
boiler-family data; their native meanings and evidence grades remain those of
the [B524 register catalog](../protocols/vaillant/ebus-vaillant-b524-register-map.md#circuit-state-enum).
The circuit-zero mirror removal tracked by
[helianthus-gateway#1012](https://github.com/Project-Helianthus/helianthus-gateway/issues/1012)
was delivered by
[helianthus-gateway#1353](https://github.com/Project-Helianthus/helianthus-gateway/pull/1353).

The controller-mediated candidates `OP=0x06, GG=0x01/0x02, RR=0x0015` and
`RR=0x0012` have unknown native reply layouts. They are **withheld from this
boiler mapping**: the current `refreshBoilerStatus()` does not read
these selectors, and no publishable correlated evidence qualifies either as
the boiler flow temperature or a raw boiler error value. See the
[B524 register map](../protocols/vaillant/ebus-vaillant-b524-register-map.md#op0x06--controller-mediated-device-parameters)
for the evidence boundary.

Fields currently present in the schema but not populated from a validated source:
- `boiler_state.return_temperature_c`
- `boiler_diagnostics.dhw_status_raw`

## Energy totals (`query.energy_totals`)

Source: the energy readers of the eBUS driver, [`semantic_vaillant_energy.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_energy.go).

Semantics:
- After the first valid sample, Helianthus keeps the last known `energy_totals` snapshot across temporary B524 read gaps.
- A refresh cycle with no accepted energy points does **not** clear the semantic snapshot and does **not** reset any series to `0` or `null`.

| Semantic Path | B524 | Type | Period |
|---------------|------|------|--------|
| `gas.climate.yearly[1]` | GG=0x00, RR=0x0056 | u32 (kWh) | all-time |
| `electric.climate.yearly[1]` | GG=0x00, RR=0x0057 | u32 (kWh) | all-time |
| `electric.dhw.yearly[1]` | GG=0x00, RR=0x0058 | u32 (kWh) | all-time |
| `gas.dhw.yearly[1]` | GG=0x00, RR=0x0059 | u32 (kWh) | all-time |
| `gas.climate.monthly[1]` | GG=0x00, RR=0x004E | u32 (kWh) | this month |
| `electric.climate.monthly[1]` | GG=0x00, RR=0x004F | u32 (kWh) | this month |
| `electric.dhw.monthly[1]` | GG=0x00, RR=0x0050 | u32 (kWh) | this month |
| `gas.dhw.monthly[1]` | GG=0x00, RR=0x0051 | u32 (kWh) | this month |
| `gas.climate.monthly[0]` | GG=0x00, RR=0x0052 | u32 (kWh) | last month |
| `electric.climate.monthly[0]` | GG=0x00, RR=0x0053 | u32 (kWh) | last month |
| `electric.dhw.monthly[0]` | GG=0x00, RR=0x0054 | u32 (kWh) | last month |
| `gas.dhw.monthly[0]` | GG=0x00, RR=0x0055 | u32 (kWh) | last month |

## Solar (`query.solar`)

Gated by `fm5_config<=2`. Source registers come from GG=0x04 (solar circuit);
[`semantic_vaillant_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_dhw.go) reads them.
When FM5 evidence exists but the runtime cannot safely interpret FM5-backed
solar semantics, the record remains non-null. If no prior coherent snapshot
exists, it returns an empty typed object. A transient acquisition degradation
retains only the last coherent snapshot and pairs it with the provider-owned
FM5 degraded reason/revision; it is not a new live sample and does not change
the last coherent structural mode. Fresh coherent `ABSENT` or a known
non-interpretable configuration withdraws prior structural data. Consumers
must never treat an empty or retained object as a zero-valued solar measurement.

## Cylinders (`query.cylinders`)

Source: [`semantic_vaillant_dhw.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/semantic_vaillant_dhw.go) reads the cylinder registers.

Publication gate:
- Entire family is gated by `fm5_config<=2`.
- Individual instances are published only when `GG=0x05 RR=0x0004` (`cylinder_temperature`) is live and decodable for that instance.
- Config-only responses from `GG=0x05 RR=0x0001..0x0003` do not imply a real cylinder and must not create `query.cylinders` entries.
- When no prior coherent instance exists, a fresh coherent FM5 absence or
  GPIO-only structural withdrawal returns `[]`. A transient acquisition reason
  retains only the last coherent instance set, paired with the same degraded
  reason/revision, does not change the last coherent structural mode, and does
  not update or zero it. Consumers distinguish retention from current data
  through the mode/reason/revision result.

| Semantic Path | B524 | Type |
|---------------|------|------|
| `cylinder_status.index` | GG=0x05, II=* | derived |
| `cylinder_status.temperature_c` | GG=0x05, RR=0x0004 | f32 |
| `cylinder_status.max_setpoint_c` | GG=0x05, RR=0x0001 | f32 |
| `cylinder_status.charge_hysteresis_c` | GG=0x05, RR=0x0002 | f32 |
| `cylinder_status.charge_offset_c` | GG=0x05, RR=0x0003 | f32 |

---

## Circuit Type Layer B — Derived Projections

Higher-level semantic projections combine the raw circuit type (GG=0x02 RR=0x0002) with other registers:

- **Cooling capability**: derived from `cooling_enabled` (GG=0x02 RR=0x0006), NOT from circuit type. A heating circuit (type=1) with `cooling_enabled=1` supports both heating and cooling modes.
- **Pool heating**: an APPLICATION of `fixed_value` (type=2) when the system topology includes pool hydraulics (sensor, circulation pump). NOT a separate raw enum value on VRC720.
- **Cylinder charging**: `type=3` (DHW) combined with GG=0x05 group presence indicates a cylinder-charging circuit.

These projections are Helianthus runtime logic and are NOT part of the B524 wire protocol. For the raw Layer A register definition, see the register map's circuit type enum.

---

## Discovery & Scan Strategy

### Phase A: system information and group selection

- read bounded, known OP00 system-information identifiers and preserve each raw
  float separately from any profile interpretation
- use only explicit mappings for count-guided presence probing: ID0 can guide
  OP02/GG02 circuits and ID1 can guide OP02/GG03 zones
- retain zero, invalid, conflicting, and sparse results; those observations
  fall back to the configured bounded presence range rather than redefining a
  group or instance identity
- treat `interface_version` and `interface_revision` as profile context only; do not use
  either as an instance count or topology route

### Phase B: profile candidate selection

- derive the same characterized `(OP,GG)` candidates for CLI and interactive UI
- retain explicit custom selectors even if presence discovery fails

### Phase C: instance detection (instanced groups)

- in `full`, evaluate every declared II in the profile interval; in `recommended`,
  a qualified positive count may stop probing after the expected number of successes
- `II_max` and the lower II boundary come from the profile. Custom RR selection
  does not widen an II interval. A count does not identify II indices or redefine
  the slot bound; short OP01 probes supply neither.
- mark present slots based on group-specific heuristics

### Phase D: register scan

- scan selected operation-scoped groups, instances, and ranges from the planner
- retain unsupported/empty/negative outcomes as evidence states; do not probe
  unknown operations or merge OP02 and OP06 by a shared GG value
- apply an optional finite actual-send budget including retries; exhaustion
  produces a partial `incomplete` artifact, never an absence conclusion

### Phase E: targeted parameter descriptions after value reads (`0x01` / `0x07`)

- use complete selectors: `01 GG II RRlo RRhi` for OP02 parameters and
  `07 GG II RRlo RRhi` for OP06 parameters
- accept an optional finite caller budget for deduplicated observed writable
  candidates, selected by the profile-scoped static `FLAGS & 0x02` inference
  including unknown codecs; no default budget exists
- bit 1 has only the [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06)
  Read/Write; the selection is about which descriptions to request and forbids
  no write
- retain raw request/reply and scalar-codec qualification; the inference does
  not prove live writability or authorize a write
- a missing description leaves the range unknown and does not remove the setting
- when a caller supplies a finite budget, schedule OP01/OP02 and OP07/OP06
  families fairly: reserve half for each, borrow unused capacity, then
  round-robin `(GG,II)` candidates
- record `eligible`, `attempted`, `matched`, `unavailable`, `unqualified`, and
  `budget_skipped`; retain unknown-codec replies raw and unqualified
- historical short-probe ranges are unqualified hints and are not persisted as
  input-validation metadata

### Static fallback profile (when dynamic evidence is missing)

```text
GG   Opcode  InstanceMax  RegisterMax
0x02 0x02    0x09         0x0025
0x03 0x02    0x0A         0x002E
0x09 0x06    0x08         0x0035
0x0A 0x06    0x08         0x0035
0x0C 0x06    0x08         0x002F
```

---

## Registry contract: B524 extended register access

Contract of the registry method `get_ext_register` (B5/24, OP=0x02 and
OP=0x06 requests) as changed by
[helianthus-ebusreg#175](https://github.com/Project-Helianthus/helianthus-ebusreg/pull/175).
The historical short-probe catalog it consults is the
[Constraint Catalog](../protocols/vaillant/ebus-vaillant-b524-register-map.md#constraint-catalog).

- **Keying.** Catalog entries are keyed by `(opcode, group, register)`, where
  `register` is the little-endian register number (`RRlo | RRhi<<8`), the same
  value the request builder and the response decoder use. Earlier revisions
  keyed on the byte-swapped value (register `0x0001` stored as `0x0100`) and
  ignored the opcode, so a lookup at the real register number missed and a
  lookup at the swapped number matched a different register.
- **Opcode scope.** Constraint enrichment applies to OP=0x02 selectors only.
  OP=0x06 requests do not inherit the local ranges; no evidence ties them to
  the remote namespace.
- **DHW bivalence bound.** `(OP=0x02, GG=0x00, RR=0x0001)` is not in the static
  catalog, because its maximum differs per controller profile. BASV0 retains
  a description record whose bytes are **Proven**; its EXP decoding to `20`
  is a **Hypothesis** (codec basis, see the profile page). The historical
  observation of `50` attributed to BASV2 (next to the BASV0 value) is a
  **Hypothesis**: it is unqualified, no description record is retained, and the
  API version and revision were not recorded. Unlike BASV0, no BASV2 profile
  is seeded, so that identity yields `unknown_profile` and the gateway
  applies its conservative policy. The bound comes from a lookup by exact
  controller identity (controller identifier, software, hardware, API version,
  revision) that returns one of `unknown_profile`, `unknown_register` or
  `found`. Matching is exact on every one of those fields (controller
  identifier alone never matches). Only `found` carries a bound; the other two
  carry none and there is no default bound on an unknown result. The
  profile lookup selector is opcode, group, instance and register; the
  BASV0 record is `OP02/GG00/II00/RR0001`, and any other instance is
  `unknown_register`.
- **Output.** `get_ext_register` returns the decoded reply fields and, when
  the static catalog has an entry for the resolved selector, the catalog
  bound under `constraints` and the flat `constraint_*` keys together with
  the qualification markers `constraint_qualified` and `constraint_scope`.
  Since that change `constraint_record` and `constraint_record_hex` carry
  the real little-endian register number (register `0x0004` reports
  `0x0004`, not `0x0400`).
- **Qualification marker.** The static catalog is not scoped to a controller
  identity. Whenever `constraints` is emitted, the reply also carries
  `constraint_qualified` (boolean) and `constraint_scope` (string). For
  catalog entries they are always `false` and `"unscoped_catalog"`: the
  bound is a historical observation from one controller family, not a
  profile-scoped or universal bound, and not authority for validating
  writes. Both keys are absent exactly when `constraints` is absent. The
  keys are additive; existing keys are unchanged. Profile-scoped bounds come
  from the controller-profile lookup, never from the catalog.

**Migration note.** A consumer that matched `constraint_record` against swapped
values (`0x0100`..`0x0600`, `0x8000`) must compare against the register
number instead. A consumer that read the DHW bivalence range from the catalog
or from `constraints` must use the profile lookup and treat `unknown_profile`
and `unknown_register` as "no bound known", not as a default.

---

## Sources & FLAGS Verification

- **Historical VRC720 short-probe catalog** (`b524_constraints.go`) —
  range-shaped samples from incomplete OP01 requests. It is unqualified
  historical evidence only, not authority for register mapping, value
  validation, or scalar-codec selection.
- **ebusd community TSP** (`15.ctlv2.tsp`) — Community register definitions. Highest authority for name mapping.
- **myVaillant register map CSV** (`myvaillant_register_map.csv`) — Helianthus-curated mapping by value-matching live B524 reads against myPyllant API fields. NOT a Vaillant-published source.
- **eBUS driver code** (helianthus-ebusreg `driver/vaillant/`) — Authoritative for which registers are actively polled.
- **Live B524 scan** (2026-03-04) — MCP RPC reads from VRC720 via Helianthus gateway.
- **VRC Explorer full group scan** — Raw register data, FLAGS byte verification.

### FLAGS Corrections

Category corrections applied from VRC Explorer FLAGS analysis and MCP validation.
The `FLAGS` bits have [candidate meanings](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06)
only, and no value or category in this table forbids a write:

| Group | RR | Name | Old Cat | New Cat | FLAGS | Rationale |
|-------|-----|------|---------|---------|-------|-----------|
| 0x02 | 0x0017 | screed_drying_circuit_temperature_setpoint | C | S | 0x01 | Computed setpoint |
| 0x02 | 0x0018 | dhw_circuit_circulation_pump_active | C | S | 0x00 | Status register, not config |
| 0x02 | 0x0019 | circuit_external_demand_input | C | S | 0x00 | External demand status |
| 0x02 | 0x001D | circuit_special_function_mode | P | C | 0x02 | Catalog classification only; writable behavior unconfirmed |
| 0x03 | 0x000E | zone_special_function_mode | S | C | 0x03 | Written to set quickveto/away |
| 0x03 | 0x0014 | heating_zone_room_effective_temperature_setpoint | C | S | 0x01 | Computed output |
| 0x03 | 0x0015 | cooling_zone_room_effective_temperature_setpoint | C | S | 0x01 | Computed output |
| 0x03 | 0x001E | zone_quick_veto_end_clock_time | S | C | 0x03 | Written to extend or set a veto |
| 0x03 | 0x0024 | zone_quick_veto_end_date | S | C | 0x03 | Written to extend or set a veto |
| 0x00 | 0x0007 | off_enabled | S | C | 0x03 | On/off switch set by the user |

Wire type corrections from MCP validation (2026-03-05):

| Group | RR | Name | Old Wire | New Wire | Evidence |
|-------|-----|------|----------|----------|----------|
| 0x00 | 0x0007 | off_enabled | u16 | u8 | 1-byte response, FLAGS=0x03 |
| 0x00 | 0x0014 | adaptive_heating_curve_enabled | u16 | u8 | 1-byte response, FLAGS=0x03 |
| 0x00 | 0x0096 | maintenance_active | u16 | u8 | 1-byte response, FLAGS=0x01 |
| 0x01 | 0x000D | dhw_special_function_mode | u16 | u8 | 1-byte response, FLAGS=0x03 |
| 0x03 | 0x000E | zone_special_function_mode | u16 | u8 | 1-byte response, FLAGS=0x03 |

### Related Files

- [VRC720 bounded survey profile](../protocols/vaillant/fixtures/b524-bounded-survey-vrc720-v1.json) — Sanitized selector-correlated observations; coverage and qualification remain family-specific.
- `helianthus-ebusreg/vaillant/system/b524_profile.go` — Discovery profiles
- `helianthus-ebus-vaillant-productids/repos/john30-ebusd-configuration/src/vaillant/15.ctlv2.tsp` — ebusd TSP source
