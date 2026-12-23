# DHW measured-temperature cutover contract

Status: AGPL-3.0. This page states where the measured domestic hot water
temperature is read and published through the eBUS driver. Nothing here is
stable before Helianthus 1.0.

## Sources and evidence levels

The public native contract comes first:

- [Native B524 register catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md):
  Table Legend, Group Topology and “GG=0x01 — Native Domestic Hot Water”
  establish the documented selector, representation, unit and presence rule.
  Float byte order remains profile-dependent. Historical range hints are not
  qualified validation bounds.
- [Existing semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md):
  the DHW and boiler-status sections inventory consumers; the system section
  distinguishes cylinder-top/bottom readings and bivalence bounds.
- [DHW feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go):
  the row that binds the register to its element.
- [Existing Thermal definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go):
  `fields`, `services`, `dimensions` and `Metadata` establish available pack
  vocabulary, not native DHW identity or qualified publication.

**Proven** here means established by the cited source at its stated layer:
documented native contract, implementation behavior, or pack vocabulary.
**Hypothesis** labels the DHW-to-Thermal binding. **Unknown** covers missing
profile-specific evidence. These labels are independent of device-family
qualification and runtime admission: a documented selector and compatible field
do not admit an observation. No raw capture or device qualification is supplied
by this page.

## Registers

All entries are B5/24 reads. Tuples are `(OP, GG, II, RR)`. Controller-family
applicability must remain attached to the native contract, never inferred from a
destination address. OP02 and OP06 namespaces remain separate.

| Tuple | Documented meaning and representation | Feed and published element |
| --- | --- | --- |
| `(0x02, 0x01, 0x00, 0x0005)` | `dhw_temperature`, f32, °C, community name `HwcStorageTemp`; gated by RR0001 | Feed `dhw.temperature` → `thermal.measurement.dhw_temperature`, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), subject dhw |
| `(0x02, 0x01, 0x00, 0x0001)` | Exact two-byte UIN nonzero establishes family-qualified presence; zero means not present; malformed/unmatched means unknown | Admission evidence only. The candidate circuit-type enum is not established by the presence test. No temperature fact. |
| `(0x02, 0x01, 0x00, 0x0004)` | `dhw_temperature_setpoint`, f32, °C | The [setpoint page](dhw-setpoint-semreg-cutover.md); never a replacement for a missing measured temperature. |
| `(0x02, 0x01, 0x00, 0x0008)` | `dhw_flow_temperature_setpoint`, f32, °C | Kept native; a flow target. |
| `(0x02, 0x01, 0x00, 0x0003)` | Operating mode, u16 | The [mode page](dhw-mode-semreg-cutover.md). |
| `(0x02, 0x01, 0x00, 0x000D)` | Catalog: special-function mode, u8; the driver reads it through its u16 decoder | Kept native; the width discrepancy is unresolved and cannot establish a charging state from temperature. |
| `(0x02, 0x01, 0x00, 0x000F)` | Special-function state, u16; candidate loading interpretation remains unconfirmed | Kept native; no enum meaning is inferred. |
| `(0x02, 0x00, 0x00, 0x0001)` | DHW outdoor bivalence temperature limit | System configuration, not a measured value. |
| `(0x02, 0x00, 0x00, 0x009D/0x009E)` | DHW cylinder top/bottom temperatures | Kept native: the sensors have no cylinder identity. Neither is an alias or fallback for GG01 RR0005. |
| `(0x02, 0x05, II, 0x0004)` | Solar-loaded cylinder temperature in a distinct group | The [cylinder page](cylinder-temperature-cutover.md); instance qualification is not inherited from GG01. |

The driver reads RR0005 with OP02/GG01/II00 and does not fall back to
OP06/GG01. The row is
[`dhw.temperature`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go)
with grade Hypothesis. A finite value, including exact zero, is published; no
value is published for a failed or absent reply.

## Decoding and the pack element

For a little-endian f32 profile the value is exactly the four value bytes after
framing; other byte orders require independent native qualification, and a
reader does not try both and select the plausible number. The reply parser
accepts headers with and without an instance, and accepts the requested instance
plus one in one header form. This is compatibility behavior, not proof that II01
is another DHW instance. The native RR0005 `0..99` entry is a historical
short-probe hint, not a universal physical bound.

| Component | Registry vocabulary |
| --- | --- |
| Field | `thermal.measurement.dhw_temperature` |
| Quantity unit and dimension | `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), `thermal.dimension.dhw` |
| Service and service key dimension | `thermal.service.dhw`, `thermal.dimension.dhw` |
| Read capability | `thermal.capability.read.dhw` exists in the pack; the driver publishes no read capability |

No setpoint field, charging enum or writable capability follows from the
temperature. A measured value is never replaced by the target or by a
cylinder-sensor value.

## Kept native

The cylinder sensors RR0x009D/0x009E, the flow setpoint RR0008 and the
special-function registers RR000D/RR000F stay in the driver namespace for the
reasons in the table above. A boiler view copy of the DHW temperature is a
controller mirror, not an independent boiler sensor.

## Where a client reads it

The published temperature is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native view is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`: `query.dhw` with
the attribute `dhw_state.dhw_temperature`, and `query.boiler_status` with
`boiler_state.dhw_temperature_c` for the controller mirror. The documented
GraphQL face is [`dhw.current_temp_c`](https://github.com/Project-Helianthus/helianthus-docs/blob/main/api/graphql.md)
(queried as `dhw.current_temp_c`). The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- Family and profile-qualified evidence for RR0001 presence and RR0005
  identity, framing and correlation, byte order, unit, invalid or sentinel
  behavior and applicable bounds is not published here.
- The II01 compatibility in the reply parser has no profile correlation proof.

DHW `current_temp_c` remains provisional: which selector-qualified quantity and value role should its name express?
