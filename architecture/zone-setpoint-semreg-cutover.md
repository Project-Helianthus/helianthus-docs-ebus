# Zone setpoint role preservation before SemReg cutover

This page states where the zone manual, computed effective, setback, quick-veto
override and holiday temperatures are read and published through the eBUS
driver, and where a write of the manual setpoint goes. Nothing here establishes
stability before Helianthus 1.0, a universal setpoint definition, or a new
namespace.

## Evidence

The following public sources are the claim anchors. Links use public
`blob/main` paths, which may move after review.

- [Native B524 catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md):
  “GG=0x03 — Zones”, “Zone Mode Derivation” and “Open questions”. This is the
  native documentation contract first; naming and catalog constraints do not
  constitute installation qualification or prove a write route.
- [B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md):
  the zone section and “SemReg thermal v1 read-only Vaillant mapping”.
- [Existing typed thermal mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json):
  `qualification`, `mappings`, `lifecycle`, `nonclaims`. The thermal map covers
  the rows the controller rule declares for the device-id and product-number
  pairs whose register matrix lists the register. This page's `RR=0x0022` row
  is declared for those pairs, grade Hypothesis, hardware test level `declared`.
- [Zone feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go)
  and [zone settings](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/zone_settings.go).
- [Thermal pack definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go):
  `fields`, `services`, `capabilities`, `operations`, `Metadata`.

**Proven (source inspection only):** the driver reads `zone_target_temp` at
RR=0x0022 and `zone_fallback_manual_temp` at RR=0x0014; its native view
`zone_config.target_temp_c` takes RR=0x0014 only if RR=0x0022 gives no value.
The fallback constant's “manual” name conflicts with the native catalog's
computed effective role. Neither a successful decode nor equal numbers proves
these roles equivalent. A valid zero is a value and prevents the fallback.

**Hypothesis / Unknown (native evidence):** the catalog identifies manual and
effective roles below. Correlated behavior for a target family/installation is
still required. The catalog's Open questions explicitly leave quick-veto and
holiday units and date codecs unestablished, despite °C/time labels in rows.
Family mode-code conflicts and special-function interpretation remain open. The
attribute byte of a B524 reply does not decide about a write: bit 1 has only the
[candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06)
Read/Write.

## Registers and publication

Every row uses `PB=0xB5, SB=0x24, OP=0x02, GG=0x03, II=<native zone instance>`
and the RR shown. II is retained without display-ID renumbering. Requests run
from the binding's initiator to its controller destination; replies run from
target to initiator. OP=0x06 and other groups/instances never substitute
implicitly.

| Role | RR and catalog interpretation | Feed | Published element or disposition |
| --- | --- | --- | --- |
| Heating manual | 0x0022, f32, °C catalog label, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15); catalog gives 15..30 step 0.5 per ebusd | [`zone.manual_setpoint`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) | `thermal.setpoint.temperature_setpoint` on the zone; written by `thermal.operation.set_temperature` |
| Heating setback | 0x0009, f32, °C (`heating_zone_room_setback_temperature_setpoint`, night setpoint), `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15) | [`zone.unoccupied_heating`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) | `thermal.setpoint.unoccupied_heating` on the zone |
| Cooling manual | 0x0023, f32, °C, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15); cooling applicability | [`zone.occupied_cooling_manual`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go) | `thermal.setpoint.occupied_cooling` on the zone; 0x0002 cooling setpoint is another selector, not an alias |
| Heating computed effective | 0x0014, f32, °C, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), the B524 access flag reported for RR=0x0014 is information and forbids no write | `zone.effective_setpoint` keeps it native | Separate value; never relabel the manual role. The RR=0x0022 route does not advertise `set_temperature` for this selector. This selector has its own write operation, and the regulator decides about each write. |
| Cooling computed effective | 0x0015, f32, °C; cooling applicability | `zone.occupied_cooling_effective` keeps it native | Computed effective cooling is distinct from the occupied manual setpoint |
| Quick-veto override | 0x0008, f32; unit unresolved | None | Kept native with duration 0x0026 and end time/date 0x001E/0x0024 |
| Holiday target | 0x0005, f32; °C candidate, unresolved | None | Kept native; dates 0x0003/0x0004 and times 0x0021/0x0020 |

Comfort (`0x0007`) and the cooling setpoint (`0x0002`) stay native: the comfort
setpoint name is not final, so occupied heating stays unfed, and `0x0002` states
no unoccupied role. Zone modes at 0x0006/0x000E, special-function state at
0x001B, and heating/cooling schedule flags at 0x0019/0x001A are separate
contextual observations. The zone catalog's raw assignment at 0x001C remains
separate evidence. System holiday GG=0x00 selectors and other families' comfort
selectors cannot replace the zone holiday/manual rows.

The element bounds of the zone setpoints are inclusive 223.15 to 423.15 kelvin
(-50..150 °C). They are not the native write range.

## Where a client reads it

Published setpoints are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. Native values are read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.zones` with
`zone_config.target_temp_c`,
`zone_config.zone_room_temperature_setpoint_at_quick_veto`,
`zone_config.zone_quick_veto_time`, `zone_config.quick_veto_expiry`,
`zone_config.zone_room_temperature_setpoint_at_holiday` and the holiday date and
time attributes. The quick-veto Boolean is derived from preset `quickveto`;
expiry is assembled only when that preset and both end components are present,
and this assembly does not perform an expiry check. The tools are listed in the
gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Every role in the table belongs to the zone instance
  `OP=0x02 GG=0x03 II=zone` of the controller's B524 namespace, at its own
  register: heating manual `RR=0x0022`, heating effective `RR=0x0014`, cooling
  manual `RR=0x0023`, cooling effective `RR=0x0015`, quick-veto `RR=0x0008` and
  holiday `RR=0x0005`. Heating and cooling stay distinct roles of that one
  native resource. System holiday selectors belong to the system group of the
  B524 semantic root, a different native resource.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-zone` (`relation_candidate`). The zone-to-circuit
  attachment is `SRC-SD06-zone-to-circuit` (`unresolved`) and
  `SRC-SD07-zone-to-circuit-fallback` (`absent`), so no candidate joins a zone
  setpoint to a circuit instance, and the raw assignment `RR=0x001C` stays
  native evidence.
- **Element inventory.** `thermal.setpoint.temperature_setpoint`,
  `thermal.operation.set_temperature` and its effect rule are `member`.
  The field's subject dimension is `thermal.dimension.zone` (kind
  `resource.zone`). The fact-key dimension is that of `thermal.service.zone`.

## Write route of the zone temperature operation

`thermal.operation.set_temperature` on a zone resource writes `RR=0x0022` (heating manual) of group `0x03`, `PB=0xB5 SB=0x24 OP=0x02`, at the instance that is the zone's native position under the controller.

The argument is kelvin. The native value is f32 little-endian degrees Celsius, equal to kelvin minus 273.15.

The admitted range is the MIN and MAX the device reports for that register in its B524 description record where that query exists and the device answers it. The range the B524 register-map page documents for that row applies only where no query exists for the register. Where the query exists but the device returns no reply or no result, the limits stay unknown and the documented range is not substituted. No range comes from anywhere else. A value outside the published range is refused and nothing is sent on the bus. Unknown limits do not remove the operation and refuse no value for its range: the write is allowed.

One write per operation. The route adds no retry of its own. eBUS link-layer behaviour is unchanged.

The regulator decides about the write: its reply and the readback are the result. Acknowledgement is the target's response to the initiator-to-target telegram (eBUS data link layer V1.3.1). Readback is one read of `RR=0x0022` in the same lifecycle generation after the response, published as the zone's `thermal.setpoint.temperature_setpoint`. It confirms or contradicts the expected effect.

`thermal.capability.set_temperature` is published on the service of every zone for which the controller rule declares `RR=0x0022`. The B524 access flag of a reply and the description record do not add or remove the capability: both are information, and bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06). A zone without a declared `RR=0x0022` has no such setting to write, so it has no `set_temperature` capability and its service states that it has none. The write goes to the owner of the setting, the heating-manual selector. The effect key is the zone resource.

`RR=0x0014` (heating computed effective) is a separate value with its own write operation: the write of `RR=0x0014` that the existing zone write path in `development/ha-integration.md` performs keeps an operation in the driver. The regulator decides about that write too.

This section is the contract of the write route of `thermal.operation.set_temperature`.

## Acceptance boundary

A write goes to the regulator, whose reply and the readback are the result. The
attribute byte and the description record are information and forbid no write.
`RR=0x0022` is written by the route above and `RR=0x0014` by its separate
operation. The `RR=0x0022` route alone carries `set_temperature`. Hardware
acceptance remains separate.

The emitted `target_temp_c` is provisional and non-compliant with the value grammar: which manual or effective heating or cooling role does the selected value represent?
