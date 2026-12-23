# Zone room-temperature cutover contract

> **License:** AGPL-3.0. Helianthus application page. Nothing here is stable
> before Helianthus 1.0.

This page states where B524 `OP=0x02, GG=0x03` room temperature and its sensor
binding are read and published through the eBUS driver. Setpoints, humidity and
control operations are on other pages.

## Evidence

The public native contract comes first:

- [B524 register catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md):
  Table Legend, GG=0x03 Zones, and `zmapping` distinguish observed values,
  candidate widths and family-dependent labels. Historic FLAGS access labels
  do not establish writability.
- [B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md):
  the zone section and the SemReg publication table.
- [Zone feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go):
  the row that binds the register to its element.
- [Thermal pack definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go):
  `fields`, `services` and `Metadata` establish existing definitions and
  dimensions, not a device binding.

**Proven** here means supported within the cited public evidence's stated scope,
or directly visible implementation behavior when explicitly labeled.
**Hypothesis** denotes a candidate interpretation. **Unknown** denotes missing
evidence. These labels are independent of device qualification and runtime
admission.

## Registers

Every read uses `PB=0xB5, SB=0x24`, local read operation `OP=0x02` (read
`OT=0x00`), and `GG=0x03`, with its own concrete instance `II`; there is no
wildcard observation or cross-instance join.

| Field or association | Native selector | Native evidence and decoding | Publication |
| --- | --- | --- | --- |
| Current room temperature | `(0x02, 0x03, II, 0x000F)` | Catalog: `zone_room_temperature`, `f32`, °C, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), `Zone{z}RoomTemp`, from room sensor. **Proven** catalog correspondence; little-endian only within characterized VRC720-family context. No catalog numeric range. Other profile byte order **Unknown** until qualified. | Feed [`zone.air_temperature`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go), grade Hypothesis |
| Sensor-binding observation, separate from temperature | `(0x02, 0x03, II, 0x0013)` | Catalog: `zone_room_sensor_binding_mode`, raw integer authoritative; `u16` enum catalog entry, exact two-byte little-endian reply is a **Hypothesis** explicitly unconfirmed on wire. Family labels conflict/extend beyond the alias table. Preserve bytes and raw value; no new enum meaning or physical identity. | Kept native; no measurement, mode or remote-control identity |
| Zone/circuit association context only | `(0x02, 0x03, II, 0x001C)` | Catalog: `zone_circuit_assignment`, raw bytes. Profile-scoped VRC720-family observations II00=`00`, II01=`01`, II02+=`FF`; no +1 remap. Signed interpretation and universal topology **Unknown**. | Not a temperature or a sensor binding; it drives the `thermal.relation.fluid_supply` relation |

## Published

| Element | Unit and subject |
| --- | --- |
| `helianthus.pack.thermal` / `thermal.measurement.air_temperature` / `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15) | zone, from RR0x000F only |
| `thermal.relation.fluid_supply` | circuit to zone, from the zone's circuit assignment; raw `0x00FF`, a value above `0xFF` or an inactive circuit yields none |

The catalog lists zone instances II00..0A. Exact zero is a valid value; NaN,
infinity and short replies are no value. There is no finite range check in the
decoder, and the pack's representation limits are not a native sensor range.

Zone discovery in the driver probes instances II00..0A through the zone index
`RR=0x001C`; an earlier requester range was II00..08.

The element bounds of `thermal.measurement.air_temperature` are inclusive
173.15 to 473.15 kelvin (-100..200 °C).

## Kept native

The sensor binding RR0x0013 is evidence, not proof of a remote-control endpoint
or a circuit. The driver's native zone view falls back to a mapped radio
temperature when the zone value is absent, and can infer the mapping from a
uniquely matching radio zone assignment (the rules are on the
[humidity page](humidity-semreg-cutover.md)). That fallback does not feed the
published element. Display IDs such as `zone-1`, equal numeric values and common
source labels cannot merge zones.

## Where a client reads it

The published temperature is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native view is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.zones` with
`zone_state.zone_room_temperature` and
`zone_config.room_temperature_zone_mapping`. The legacy view name of the value
is `current_temp_c`. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- The exact two-byte width of RR0x0013 is unconfirmed on the wire.
- A qualified sensor identity and the byte order for other profiles are not
  published.
- DHW and zone `current_temp_c` names remain provisional: which quantity and
  value role should the name express?
