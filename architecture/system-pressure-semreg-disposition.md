# System pressure ownership and SemReg disposition

> **License:** AGPL-3.0. Helianthus architecture page; it does not change the
> native protocol.

The system water pressure of the controller is published as its own element,
separate from any boiler-pressure value. Nothing here declares a stable contract
before Helianthus 1.0 or adds an authorization gate.

## Public native evidence first

The [B524 register catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md)
is the native starting point: its VRC720-family singleton system group uses
`OP=0x02, GG=0x00, II=0x00`. The `RR=0x0039` row names `water_pressure`,
lists wire type `f32`, unit `bar`, and read-only behavior. Its legend identifies
unannotated rows as corroborated by multiple sources. This page adds no native
capture or target-qualified evidence.

The [B524 wire contract](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524.md)
supplies service `PB=0xB5, SB=0x24`, read operation type `OT=0x00`, and
four-byte IEEE-754 float representation. Float byte order is profile-dependent:
the characterized VRC720 controller uses little-endian; destination alone
never selects a codec. The catalog's separate requester matrix describes
little-endian identity scaling and bar for this register as candidate,
unconfirmed-on-wire interpretation. Do not turn that candidate or the
temperature mapping's applicability into pressure qualification for another
family, firmware, or installation. Unknown profile-specific scaling or byte
order stays **Unknown**.

**Proven — documented correspondence:** the catalog and
[B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md)
associate this system register with `state.water_pressure` (`f32`).
This is a source-document correspondence, not newly proven native sensor
placement.
**Hypothesis — broader physical equivalence:** the system and boiler readings
may agree in an installation; numerical agreement alone cannot establish the
same sensor, hydraulic location, owner, or fallback entitlement.

## Publication

| Register | Feed | Element, unit and subject |
| --- | --- | --- |
| `PB=0xB5, SB=0x24, OP=0x02, GG=0x00, II=0x00, RR=0x0039`, `f32`, bar | [`system.pressure`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go), grade Hypothesis | `thermal.measurement.system_water_pressure`, `unit.pascal` (bar times 100000), system |

The element is a gauge pressure. A valid finite zero is a value; it is neither
missing nor evidence that pressure is physically safe. A missing sample, timeout,
empty or undecodable reply is not a zero.

The registry also defines `thermal.measurement.water_pressure` on a heat
generator and `thermal.measurement.circuit_water_pressure` on a circuit. The
system register feeds neither of them.

The [typed Thermal mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json)
defines two temperature rows and an aggregate withholding row. It has no pressure
row.

`OP=0x06` selectors, other groups, instances and registers are different
sources and do not substitute for this row.

## Native attachment

- **Native resource.** The system value belongs to the singleton system group
  `OP=0x02 GG=0x00 II=0x00` of the B524 semantic root, at `RR=0x0039`. The
  boiler candidate belongs to a different native resource, the B509 register
  space of the qualified boiler target. Neither is the native resource of the
  other, and the B524 register says nothing about where the sensor sits in the
  water circuit.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list no attachment that carries a system-group register to another native
  resource. Their heat-source slot row `SRI-heat-source-slots` leaves the
  correspondence between a controller slot and a direct bus entry unresolved
  (`two_views_unresolved`), so no candidate joins the system value to the
  boiler.
- **Element inventory.** The system pressure element named above has the system
  as its subject. It is not a boiler pressure.

## Kept separate: the boiler candidate

The [B509 boiler catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md)
lists candidate `water_pressure`, selector bytes `02 00` (printed `0x0200`),
`DATA2b`, legacy path `state.waterPressureBar`, under `PB=0xB5, SB=0x09`. Target
qualification remains required. Boiler ownership stays independent: it is not
aliased to or filled from the B524 system pressure, even when both numbers or
units agree.

## Where a client reads it

The system pressure is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native value is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.system` with
`system_state.water_pressure`. The
[GraphQL contract](https://github.com/Project-Helianthus/helianthus-docs/blob/main/api/graphql.md)
also distinguishes `system_state.water_pressure` from
`boiler_state.water_pressure_bar`. Their presence is API correspondence, not
native equivalence. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- Profile-specific scaling and byte order outside the characterized VRC720
  controller are **Unknown**.
- No documented physical range or pressure lifetime is published.
