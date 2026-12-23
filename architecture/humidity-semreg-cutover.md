# Humidity provenance and SemReg cutover

This AGPL-3.0 page states where controller-zone, remote-room and circuit
relative-humidity observations, and the separate maximum-room-humidity
configuration threshold, are read and published through the eBUS driver.
Nothing here is stable before Helianthus 1.0.

## Evidence and source boundary

The public native contract comes first: the [B524 register catalog][native],
sections **Table Legend**, **Group Topology**, **OP=0x02 — Local Parameter
Registers** (System, Circuits, Zones), **OP=0x06 — Controller-Mediated Device
Parameters** (remote-regulator and remote-thermostat families), and **zmapping —
Zone room temperature sensor mapping**. Its category C means configuration
candidate; FLAGS and historical access labels do not prove writable support.
Family-dependent codecs, presence and mapping remain independently qualified.

The [semantic mapping][mapping] documents the field associations. The
[zone feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go)
and [circuit feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go)
bind the registers to elements. The [Thermal definitions][thermal], tables
`fields`, `services`, `capabilities` and function `Metadata`, establish
available definitions, not a native source binding. The
[existing thermal fixture][fixture], `qualification` and `mappings`, covers the
rows the controller rule declares for the families the register matrix lists,
with the grade and hardware test level recorded beside them; it has no humidity
row.

- **Proven:** the cited public catalog records the selectors, types, units and
  sensor descriptions below. This does not claim newly reproduced native
  observations.
- **Hypothesis:** the sensor behind a native attachment measures the humidity of
  the subject it is published under. Raw zone mapping labels are not independent
  proof of physical sensor identity.
- **Unknown:** collision-free sensor bindings and exact family/profile
  qualification witnesses.

## Registers

All tuples are `(opcode, group, instance, register)` under `PB=0xB5, SB=0x24`.
OP06 is controller-mediated: target identity and remote-slot sensor identity are
both required. `z`, `c` and `r` below denote separately qualified zone, circuit
and remote instances, not interchangeable indices.

| Observation | Exact selector and native interpretation | Feed and published element |
|---|---|---|
| Controller-zone relative humidity | `(0x02,0x03,z,0x0028)`, f32 percent; catalog says from room sensor | [`zone.humidity`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) → `thermal.measurement.humidity` on the zone |
| Remote-room relative humidity | `(0x06,0x09,r,0x0007)` or `(0x06,0x0A,r,0x0007)`, f32 percent; remote-family catalog describes installed humidity sensor and NaN when absent | No feed; kept native on its device slot |
| Circuit room relative humidity | `(0x02,0x02,c,0x0022)`, f32 percent; catalog says from room sensor | [`circuit.humidity`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) → `thermal.measurement.circuit_humidity` on the circuit |
| Maximum-room-humidity configuration threshold | `(0x02,0x00,0x00,0x000E)`, u16 percent, configuration candidate | No feed; kept native. This is not an observed humidity sample. |

A u16 or f32 native value is a percent, and the published ratio is that percent
divided by 100. A percent reading of zero is a value. A decoded f32 uses the
first four value bytes little-endian; NaN, infinities and shorter values are
rejected. The remote section of the catalog describes a response header before
the value; header bytes must never be decoded as the measurement.

## Published values

| Native role | Native resource | Element, unit and conversion |
|---|---|---|
| Controller-zone measurement | Zone instance `OP=0x02 GG=0x03 II=zone` | `thermal.measurement.humidity`, zone subject. Native unit percent (`%`). Semantic target `unit.ratio`. SI unit a ratio, percent divided by 100. |
| Remote-room measurement | Device slot `OP=0x06 GG=0x09/0x0A II=slot` | Not published. A later element would use `thermal.measurement.humidity` only for a qualified zone binding. Native unit percent (`%`). Semantic target `unit.ratio`. SI unit a ratio, percent divided by 100. |
| Circuit measurement | Circuit instance `OP=0x02 GG=0x02 II=circuit` | `thermal.measurement.circuit_humidity`, circuit subject. Native unit percent (`%`). Semantic target `unit.ratio`. SI unit a ratio, percent divided by 100. |
| Configuration threshold | System group `OP=0x02 GG=0x00 II=0x00` | No humidity element; a configuration value is not a measurement and stays native. |

The native unit stays percent (`%`). The semantic target is `unit.ratio`. SI unit a ratio, percent divided by 100.
Never reuse a zone key for a circuit because values match.

## Kept native

The driver's native zone view selects a humidity as follows; these are driver
rules, not native enum qualification:

1. The stored controller-zone humidity wins whenever present, even if a remote
   reading differs or is newer. Zero is present. There is no averaging,
   newest-wins rule or threshold fallback.
2. Only when the zone value is absent, the view takes a remote value through the
   raw zone binding `(0x02,0x03,z,0x0013)`. Only a missing binding invokes
   inference. Explicit zero, `0xFFFF` or `0x00FF` supplies no fallback.
3. Mapping 1 selects the lowest connected instance in OP06 GG09. Other mappings
   up to `0x0100` select GG0A instance `mapping-1`. A decoded integer is not
   evidence that the slot exists or its family supports that bound.
4. Inference requires exactly one connected GG0A device with
   `ZoneAssignment == z+1` and returns `instance+1`, which then passes through
   the same mapping rules, including the special mapping-1 GG09 path. Zero or
   several matches give no fallback.
5. A device is connected only when its connection value is a known true
   (RR0001 raw 1). Missing connection is not false.

The connection `(0x06,GG,r,0x0001)`, the remote address RR0019, the zone
assignment RR0025 and the raw binding RR0013 stay distinct evidence; paired
status RR001E is context, not a selection condition. A remote value presented
for a zone stays a value of its device slot, and the published zone humidity
comes from RR0028 only.

The humidity elements are bounded to the ratio 0 to 1, which is 0..100 percent
on the wire.

## Where a client reads it

Published values are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. Native values are read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.zones` with
`zone_state.zone_room_humidity`, `query.circuits` with
`circuit_state.circuit_room_humidity`, `query.radio_devices` with
`radio_device.room_humidity_pct`, and `query.system` with
`system_config.room_humidity_limit_maximum` (the threshold). The tools are listed
in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Each observation belongs to its own native resource of
  the controller's B524 namespace: controller-zone humidity to the zone
  instance `OP=0x02 GG=0x03 II=zone` (`RR=0x0028`); remote-room humidity to the
  device slot `OP=0x06 GG=0x09/0x0A II=slot` (`RR=0x0007`); circuit humidity to
  the circuit instance `OP=0x02 GG=0x02 II=circuit` (`RR=0x0022`); and the
  maximum-room-humidity threshold to the system group `OP=0x02 GG=0x00 II=0x00`
  of the B524 semantic root (`RR=0x000E`). Equal values never merge them.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-zone` and `SRC-SD15-controller-circuit`
  (`relation_candidate`: each instance exists only inside the controller's
  namespace), `SRC-SD10-connected-device-slot` (`relation_candidate`: the
  controller relays the data of a connected slot) and `SRC-SD05-zone-room-unit`
  (`relation_candidate` whose room-unit end is a gateway-policy resolution of
  the binding `RR=0x0013`). `SRI-room-unit-slots` leaves the slot view and the
  unit's direct bus entry unresolved (`two_views_unresolved`). The zone-to-circuit
  rows `SRC-SD06-zone-to-circuit` (`unresolved`) and
  `SRC-SD07-zone-to-circuit-fallback` (`absent`) join no circuit humidity to a
  zone. The threshold has no relation candidate.
- **Element inventory.** The threshold has no element inventory entry. A remote
  value that a fallback presents for a zone stays a value of its device slot.

## Open points

- The registry's element inventory records `thermal.measurement.humidity` as
  `unknown` with the reason `catalog.reason.subject_unresolved`, while the zone
  feed publishes it on the zone.
- Family-qualified native sensor, mapping and codec evidence is not published,
  and no humidity freshness duration is established.

[native]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md
[mapping]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md
[thermal]: https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go
[fixture]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json
