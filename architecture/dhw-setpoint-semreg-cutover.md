# DHW target and limit role preservation

> AGPL-3.0. Where the requested domestic hot water temperature and its limits
> are read and published through the eBUS driver. It is not a universal device
> definition. Nothing here establishes stability before Helianthus 1.0.

Observed DHW temperature and operating mode are on their own pages.

## Evidence and authority

The following public sources identify the reviewed sections. Code establishes
implementation behavior, never native source equivalence by itself.

- [Native B524 catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md):
  “Table Legend”, “Group Topology”, “GG=0x01 — Native Domestic Hot Water”,
  “GG=0x00 — System” rows RR=0x0046 and RR=0x00FC, and
  “GG=0x05 — Solar Loaded Cylinder”. This is the native contract prerequisite.
  Its constraint column is a historical short-probe hint, not a universal
  operating domain; matching complete OP01/OP07 descriptions are required
  before using such hints to validate edits. Byte order is profile-qualified.
- [Semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md):
  the DHW, boiler-status, cylinder and system sections.
- [DHW feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go):
  the row that binds the register to its element.
- [Existing thermal mapping fixture](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json):
  it maps system temperature fields and contains no DHW target row.
- [Thermal pack](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go):
  `fields`, `services`, `capabilities`, `operations`, and `Metadata`.
- [SemReg types](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/types.go):
  `FactKey`, `Dimension`, `Times`, `Quality`;
  [projection types](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/projection/types.go):
  `RequestedItem`, `ProjectionDisposition`, `LossDetail`, `ProjectionReport`.

**Proven** below means supported within the stated public source scope, not
qualified on every controller. **Hypothesis** marks a candidate interpretation.
**Unknown** marks absent native evidence or an unresolved binding. These labels
remain separate from SemReg `qualification`, acquisition success, validity,
freshness, promotion and admission. A readable float or matching name does not
qualify a source.

## Registers and roles

| Role | Native identity and unit | What the driver does with it |
|---|---|---|
| Controller requested DHW target | PB/SB B5/24; `(OP=0x02, GG=0x01, II=0x00, RR=0x0004)`; catalog `dhw_temperature_setpoint`, f32 °C, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15) | Feed `dhw.setpoint` publishes `thermal.setpoint.dhw_temperature_setpoint` on the dhw subject, grade Proven. The read role is a requested target, not an observed temperature. |
| Target range context | Same target selector; historical hint 35..70 °C | Not two sampled facts. No separate native minimum/maximum target selector or complete description is established by the DHW row. Actual per-source limits remain Unknown until qualified. Do not install 35/70 as global defaults. |
| Boiler target mirror | Same controller selector and original acquisition; no new wire source | Kept native in the boiler view. Code behavior, not proof of a boiler-owned requested target. |
| Boiler-direct desired temperature candidate | B509 register `0xEA03`, boiler target; decoder DATA2c in code | Kept native. Requested-versus-effective role, unit semantics, domain and equivalence to controller RR=0x0004 remain Unknown. |
| DHW flow ceiling | B524 `(0x02, 0x00, 0x00, 0x0046)`, f32 °C | Catalog names a DHW **flow** maximum. Its TSP note 15..80 is not a tank-target minimum/maximum. Kept native as context. |
| Other apparent maximums | B524 `(0x02, 0x00, 0x00, 0x00FC)` f32 °C; `(0x02, 0x05, cylinder instance, 0x0001)` f32 °C | RR=0x00FC is described as likely maximum heat-pump flow temperature. GG=0x05 has CSV-only naming with false-positive risk. Context only; no substitution. |
| Boiler configuration ceiling | B509 boiler setter key `maximum_dhw_flow_temperature_setpoint` (register `0x0F04`) | Published as `thermal.limit.heat_generator_dhw_charging_flow_temperature_maximum` on the heat generator; it is a boiler limit, not a bound of the controller target. Applying this ceiling to a controller target requires qualified native evidence of that relationship. |

For controller reads, requests go initiator-to-controller and values return
controller-to-initiator. Keep family and firmware qualification context when
known. No fixed destination address establishes byte order. OP=0x06/GG=0x01 is
a distinct namespace and is never a fallback for OP=0x02/GG=0x01. The catalog's
singleton II=0x00 does not authorize II=0x01.

The controller value decodes the first four bytes little-endian, rejects NaN and
infinity and does not enforce the catalog hint. Exact zero is a value where the
native domain permits it; the catalog hint does not prove that it does. A
missing target is not zero, and a limit is not a target.

## Published

The row is
[`dhw.setpoint`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go).
The published fact carries:

- `FactKey.PackID = helianthus.pack.thermal`, `PackVersion = 1.0.0`,
  `FactID = thermal.setpoint.dhw_temperature_setpoint`.
- Resource dimension `thermal.dimension.dhw` for the hot-water resource.
- Value in `unit.kelvin`: SI unit kelvin, degrees Celsius plus 273.15.

The pack also defines `thermal.service.dhw` and
`thermal.capability.read.dhw`; the driver publishes no read capability. The
pack has no separate DHW minimum or maximum field, so bounds stay context.

For canonical projection requests, emit exactly one disposition per requested `(kind,item_id)`
using the existing projection envelope. Aggregate per-source decisions before
constructing this disposition; per-source absence must not overwrite an already projected shared definition.
Bounds with no canonical definition are described as contextual losses, not fabricated requested items.
Preserve deterministic ordering, and a projection evaluation never changes receipt time.
No consumer silently converts a missing target to zero or a limit to a target.
No eeBUS output binding is defined here; that binding remains driver-owned.

The [synthetic binding fixture](fixtures/dhw-setpoint-semreg-cutover-v1.json) is
checked by `tests/test_dhw_setpoint_semreg_cutover.py` for binding and shared
definition projection invariants. Alpha/beta identify synthetic services;
values carry no capture metadata.

## Kept native

The boiler mirror, the B509 candidate, the flow ceiling and the cylinder maximum
stay in the driver namespace for the reasons in the table: none of them is shown
to be the controller's requested target. Equal numbers from distinct sources do
not prove equivalence.

The element bounds of `thermal.setpoint.dhw_temperature_setpoint` are inclusive
223.15 to 423.15 kelvin (-50..150 °C). They are not the native write range.

## Where a client reads it

The published target is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native view is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.dhw` with
`dhw_config.dhw_temperature_setpoint`, and `query.boiler_status` with
`boiler_state.dhw_target_temperature_c` (the controller mirror) and
`boiler_state.dhw_temperature_setpoint` (the boiler-direct candidate). The
tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** The requested target belongs to the controller's native
  hot-water group `OP=0x02 GG=0x01 II=0x00` (kind `dhw_instance` in the
  [hot-water fixture](fixtures/dhw-setpoint-semreg-cutover-v1.json)), keyed by
  `PB=0xB5 SB=0x24 OP=0x02 GG=0x01 II=0x00 RR=0x0004`. The flow ceilings
  `RR=0x0046` and `RR=0x00FC` belong to the system group of the B524 semantic
  root, the cylinder maximum to a cylinder instance of `OP=0x02 GG=0x05`, and
  the B509 candidates to the boiler's register space. None of them is the
  hot-water group.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list no attachment of the native hot-water group, and the fixture row states
  that absence. `SRC-SD15-module-cylinder` attaches a cylinder instance to a
  functional module by configuration only and does not reach the hot-water
  group.
- **Element inventory.** The target `thermal.setpoint.dhw_temperature_setpoint`
  is a pack fact member on plane `control`, with resolved resource dimension
  `thermal.dimension.dhw` (`resource.domestic_hot_water`) and no catalog
  reason. That copy is the SemReg definition. It does not attach register
  `RR=0x0004` to a domestic-hot-water resource.
- **eBUS mapping.** The native relation stays unresolved, reason
  `catalog.reason.subject_unresolved`. The fact projection is withheld with
  that reason, no source key and no loss. It names no relation instance and
  no resource. The service-identity gap of the two synthetic sources alpha and
  beta remains an unresolved subject on the row, not a projection loss and
  not the catalog subject.

## Write route

The hot-water setpoint write uses `GG=0x01` `II=0x00` `RR=0x0004`, `PB=0xB5 SB=0x24 OP=0x02`, the selector `development/ha-integration.md` documents for the existing write.

The argument is kelvin. The native value is the register's documented degrees Celsius encoding, equal to kelvin minus 273.15.

The admitted range is the MIN and MAX the device reports for that register in its B524 description record where that query exists and the device answers it. The range the B524 register-map page documents for that row applies only where no query exists. Where the query exists but the device returns no reply or no result, the limits stay unknown and the documented range is not substituted. Unknown limits do not remove the setting and refuse no value for its range: the write is allowed.

The regulator decides about the write: its reply and the readback are the result. Acknowledgement is the target's response to the initiator-to-target telegram (eBUS data link layer V1.3.1). Readback is one read of `RR=0x0004` in the same lifecycle generation after the response, published as `thermal.setpoint.dhw_temperature_setpoint`.

The capability is published where the controller rule declares `RR=0x0004` for the device. The B524 access flag of a reply and the description record do not add or remove it: both are information, and bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06). A device without a declared `RR=0x0004` has no capability for this key, and its service states that it has none. The operation is EE04's inventory entry for this selector.

The driver publishes no DHW temperature capability today. The
[setter surface](config-setter-mutation-surface.md) names the operation of the
write inventory for this selector, `thermal.operation.set_dhw_temperature`.

## Open points

- Native limit qualification, boiler-direct equivalence and owner-specific
  freshness evidence are missing; those mappings are not published.
- The route above states the capability; the driver publishes none for the DHW
  temperature.
