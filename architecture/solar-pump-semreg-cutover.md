# Solar pump and runtime-counter SemReg cutover

This page states where the solar-loop pump-active, operating-hours and starts
observations are read through the eBUS driver, and why they are not published
into the shared graph. Solar temperatures are on their own page. Nothing here
establishes stability before Helianthus 1.0.

## Evidence

The public native contract comes first:

- [B524 register map, Table Legend and GG=0x04 Solar Circuit](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md)
  records status at RR=0x0008 (`u8`, `0=off 1=on`) and cumulative runtime at
  RR=0x000B (`u32`, `hrs`). Both have the `fm5_config <= 2` condition and the
  dagger annotation: CSV value-matched only, without independent confirmation,
  with false-positive risk. These semantic names are **Hypothesis**, not proof
  of physical pump behavior or runtime qualification. Multi-byte integers are
  little-endian per the Table Legend. No solar starts selector is established.
- The map's Group Topology lists a profile interval II00..01, with presence
  probed separately, while its detailed solar section describes II00. The driver
  reads only II00. II01 is not silently admitted or merged; its applicability
  and ownership remain **Unknown**.
- [B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md),
  the solar section, describes the FM5 non-null empty/retained-object behavior.

## Registers

| Observation | Exact native selector | Driver behavior |
| --- | --- | --- |
| Solar pump-active | PB=0xB5, SB=0x24, OP=0x02, GG=0x04, II=0x00, RR=0x0008 | View attribute `solar_status.pump_active`. `00` is false, `01` true; an empty payload, `FF` or a first byte greater than 1 decodes to no value. The decoder checks the first byte, not exact width. |
| Solar pump operating hours | PB=0xB5, SB=0x24, OP=0x02, GG=0x04, II=0x00, RR=0x000B | View attribute `solar_status.pump_hours`, little-endian u32. Fewer than four bytes or the all-ones sentinel decodes to no value; otherwise the first four bytes are used. Zero is valid. The unit is hours, not energy or a derived rate. |
| Solar pump starts | Unknown: no selector, wire type or native unit established | Not read. Circuit pump starts are a different source, not a solar fallback. No starts value is synthesized. |

The request goes from the bound initiator to the selected controller and the
value returns from target to initiator. Equal register numbers in OP06 are a
separate namespace. Circuit pumps (OP02/GG02) and boiler pump observations have
separate owners and meanings even when the visible value is identical. A
decrease of the hours counter does not prove a reset or rollover, and the
catalog's RR=0x0001 reset-command name does not prove a reset occurred or
authorize one.

## Publication

None of these registers is published. The driver has no feed for GG=0x04, and
the pack defines no element that is fed from them: `thermal.status.operation`
and `thermal.action.state` are system-dimensional, and a generic circuit service
does not establish that a solar loop is a heating circuit. The registry's
`thermal.energy.solar_yield` is not a pump value.

| Observation | Why it stays native | What a graph-only consumer loses |
| --- | --- | --- |
| Pump-active | Native meaning is a candidate; runtime qualification not established | The solar pump Boolean |
| Operating hours | Candidate cumulative hours; runtime qualification not established | A solar runtime counter, delta or rate |
| Starts | Native selector, meaning, unit and qualification are Unknown | Nothing: the value was never available |

A valid `00` or `00 00 00 00` is false or zero hours, not missing. An empty
solar object is not false, zero hours or zero starts.

## Where a client reads it

The values are read from the driver namespace `ebusreg` with
`driver_members_list` and `driver_member_get`, under `query.solar`. The driver
retains the last coherent snapshot while the FM5 acquisition is degraded and
withdraws it on a fresh coherent absence or a known non-interpretable
configuration. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Pump-active and operating hours belong to the solar
  circuit `OP=0x02 GG=0x04`, instance `II=0x00`, of the controller's B524
  namespace. Starts has no native resource, because no selector is
  established. The solar circuit is not a circuit instance of `GG=0x02`, and a
  circuit or boiler pump is a different native resource.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-module-solar-circuit` as `configuration_only`: the solar
  circuit appears only for some installer configuration codes, and no register
  attaches it to a module unit. No row carries a solar pump value to a heating
  circuit, a cylinder or the system group.
- **Element inventory.** No pump-active, operating-hours or starts fact and no
  solar-loop service has an element inventory entry. The common subject of
  these values is not decided; this page proposes none.

No writable support follows from any read or catalog label.

## Open points

- No native starts selector exists in the public sources.
- The physical meaning of RR=0x0008 and RR=0x000B is not confirmed.
