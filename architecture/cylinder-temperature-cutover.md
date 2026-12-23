# Cylinder temperature identity and cutover loss

> License: AGPL-3.0. Helianthus application page, not a native wire specification.

This page states where the B524 `OP=0x02, GG=0x05` cylinder registers are read
through the eBUS driver, and why none of them is published into the shared
graph. Nothing here is stable before Helianthus 1.0.

## Sources and evidence status

The public native [B524 register catalog][catalog] is the first authority for
native claims. Its GG=0x05 section calls the group solar-loaded cylinders,
records `f32` and candidate units, and marks **all four rows** as value-matched
only, with false-positive risk and no ebusd coverage. Its range column is a
historical hint, not qualified input-validation metadata. Float byte order is
profile-dependent; the catalog characterizes the VRC720 family as little-endian.
Neither that family statement nor a matching address proves a particular
installation's GG=0x05 field, unit, sensor position or physical topology.

The [semantic mapping][mapping] documents the FM5 retention and withdrawal
rules. The [Thermal definitions][thermal] and the
[registry pack metadata][registry] establish available pack vocabulary, not a
qualified cylinder binding.

| Claim | Evidence status | Qualification / runtime admission |
| --- | --- | --- |
| Catalog names, candidate units and ranges below exist | **Proven** as documentation contents | Not native qualification |
| The driver reads GG=0x05 and lists a cylinder only with a decoded temperature | **Proven** as driver behavior | Not proof of physical presence or current freshness |
| RR=0x0004 measures cylinder water temperature in Celsius; catalog name identifies a bottom sensor | **Hypothesis** from value matching | Declared by the controller rule for the families whose register matrix lists this register, with grade Hypothesis and the hardware test level recorded beside it |
| Applicability, field existence, unit, range and physical identity for an unqualified profile or instance | **Unknown** | Fail closed; no inferred Celsius quantity or cylinder |

## Registers

Every row uses `PB=0xB5, SB=0x24, OP=0x02, GG=0x05` and the exact native `II`.
The driver reads `II=0x00` and `II=0x01`; this is an implementation bound, not a
proven device count or a license to admit all instances. Do not substitute
OP=0x06.

| RR | Catalog name / candidate decoding | Driver view attribute | Registry candidate element |
| --- | --- | --- | --- |
| `0x0004` | `solar_cylinder_bottom_temperature`; `f32`, candidate °C, historical hint -10..110 | `cylinder_status.temperature_c` | `thermal.measurement.store_bottom_temperature`, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), subject thermal store; no feed |
| `0x0001` | `solar_cylinder_temperature_limit_maximum`; `f32`, candidate °C, hint 0..99 | `cylinder_status.max_setpoint_c` | None fed; no setpoint or write projection |
| `0x0002` | `solar_cylinder_start_temperature_difference_limit`; `f32`, candidate K, hint 2..25 | `cylinder_status.charge_hysteresis_c` | None fed; unit uncertainty stays, not silently reinterpreted as Celsius |
| `0x0003` | `solar_cylinder_stop_temperature_difference_limit`; `f32`, candidate K, hint 1..20 | `cylinder_status.charge_offset_c` | None fed; the view name differs from the catalog meaning |

The driver's [DHW feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go)
have no row for GG=0x05, so no cylinder temperature is published. The driver's
[resource list](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/resources.go)
states each reported cylinder as a thermal-store resource; presence of a store
is not a generator assignment and carries no temperature fact.

A decoded value uses the first four value bytes little-endian and rejects fewer
than four bytes, NaN and infinities. It accepts exact zero, finite values
outside the catalog hint and extra bytes. A telegram length is not the value
width.

## Kept native

- All four registers, because the field existence, unit, sensor position and
  physical topology of GG=0x05 are unqualified.
- Distinct sources stay distinct: DHW `OP=0x02, GG=0x01, RR=0x0005` is the DHW
  temperature; solar-loop values belong to GG=0x04; system GG=0x00
  RR=0x009D/0x009E are separate top and bottom sensors, which the driver keeps
  native because they have no cylinder identity. None substitutes for GG=0x05,
  establishes a sensor position here or authorizes additional top/bottom
  fields. Never average these sensors.
- A configuration-only reply (RR0001..0003) does not create a cylinder.

The FM5 distinction is preserved: a fresh coherent `ABSENT` or a known
non-interpretable configuration withdraws the set of cylinders; a transient
acquisition degradation retains only the last coherent set with the reason and
revision. An empty array alone does not classify absence.

The store temperature elements carry bounds of their own in the thermal pack.
The earlier candidate domain -100..200 °C is no native sensor range.

## Where a client reads it

The cylinder resources are read from the shared graph with
`semantic_v1_resources_list` and `semantic_v1_traverse`. Temperatures and limits
are read from the driver namespace `ebusreg` with `driver_members_list` and
`driver_member_get`, under `query.cylinders`; the FM5 verdict is under
`query.fm5_interpretation`. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- No feed publishes a cylinder temperature, and the pack has no cylinder
  service that a GG=0x05 instance is bound to by evidence. Choosing
  `thermal.service.dhw` merely from a tank label would collapse a distinct
  GG=0x05 identity into GG=0x01.
- Correlated native request and reply bytes, instance correlation and falsifying
  conditions for field existence, unit, position, encoding and range are not
  published.

[catalog]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md
[mapping]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md
[thermal]: https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go
[registry]: https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/pack-metadata-v1.json
