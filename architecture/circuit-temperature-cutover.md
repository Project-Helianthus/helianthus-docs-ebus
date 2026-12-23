# Heating-circuit temperature cutover contract

> License: AGPL-3.0. Where each heating-circuit temperature register is read and
> published through the eBUS driver.

The driver of
[helianthus-ebusreg](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go)
reads the registers and publishes the elements into the shared graph. The gateway
serves the result. Nothing described here is stable before the Helianthus 1.0
release.

## Sources and authority

- **N:** [B524 register catalog, circuit selectors](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x02--heating-circuits-multi-instance).
  Its Wire legend makes float byte order profile-dependent. Its circuit section
  supplies the selector scope, units and the one-byte RR0020 correction.
- **F:** [circuit feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go),
  the rows that bind a register to an element.
- **T:** [existing Thermal pack definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go),
  specifically `fields`, `services`, `capabilities`, and `Metadata`, and the
  [registry pack metadata](https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/pack-metadata-v1.json).
  Definitions establish available semantic vocabulary, not native equivalence.

**Proven** means supported within the cited source's stated context: source
inspection can prove a code path, but cannot prove a wire meaning. **Hypothesis**
identifies an interpretation awaiting evidence. **Unknown** identifies
unresolved native meaning, applicability or binding. These labels are
independent of qualification and runtime admission. No row qualifies an
installation.

## Registers and published elements

All rows use `PB=0xB5, SB=0x24, OP=0x02, OT=0x00, GG=0x02` (reads), a circuit
instance `II`, and register `RR` as shown. OP=0x06 is a different namespace and
cannot substitute. N scopes ordinary heating-circuit candidates to II00..II08
for the VRC720 family; candidates are not presence proof. Other families require
their own qualification. II09 is virtual native-water identity with no public
presence predicate and is excluded from this heating-circuit binding. RR0008 or
RR0020 must not be used as a virtual-circuit presence test. II0A observations do
not extend the documented scope. No public zone ID establishes circuit identity.

| RR | Native contract (N) | Feed (F) | Published element, unit and subject |
| --- | --- | --- | --- |
| `0x0008` | `circuit_flow_temperature`; read-only VF[x] circuit flow sensor; `f32`, °C; byte order qualified by profile. Catalog-supported measured quantity; broader applicability Unknown. | [`circuit.flow_temperature`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go), grade Hypothesis | `thermal.measurement.circuit_flow_temperature`, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), subject circuit |
| `0x0007` | `circuit_flow_temperature_setpoint`; `f32`, °C; installer-field candidate; physical menu correspondence requires corroboration. Requested and measured flow are distinct. | [`circuit.flow_setpoint`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go), grade Hypothesis | `thermal.setpoint.circuit_flow_temperature`, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), subject circuit |
| `0x0020` | `circuit_unknown_10`; observed UCH one-byte raw `00`. N explicitly says it is not a temperature; enum/status meaning Unknown. | No feed; the driver does not send this read | Not published; no matching computed-flow definition exists |

The driver publishes the two rows for the device families of its feed table
while the controller reports the circuit active. A deactivated circuit withdraws
the facts of every circuit row. Publication of a setpoint value is not a write
capability, and no operation follows from RR0007. Measured flow is never a
substitute for requested flow, and neither is a system-flow or boiler-flow
value. Circuit instances are never matched to a zone by number.

A float register holds four value bytes; frame and envelope bytes are not value
bytes. The catalog supports little-endian for the characterized VRC720 family,
not all controllers. An exact zero is a value. Readability of a register and a
matching name do not qualify a sensor, a circuit or an installation.

## Kept native

- RR0020 is not a temperature. The driver view still lists the attribute
  `circuit_state.calc_flow_temp_c` in celsius, which conflicts with N; the
  driver does not send the read, so no new value arrives there. Names such as
  `Hc{hc}FlowTempCalc` corroborate naming only and cannot overrule N.
- Raw register values, request and reply bytes and decode outcomes are native
  evidence. They are not graph facts.

The element bounds of `thermal.measurement.circuit_flow_temperature` are
inclusive 173.15 to 473.15 kelvin (-100..200 °C). They validate the element; they
are not a native sensor range.

These are `OT=0x00` read observations; an `OT=0x01` write attempt is not one.

## Where a client reads it

A published value is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. A native value is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`; the circuit
records are `query.circuits`, with the attributes
`circuit_state.circuit_flow_temperature` and
`circuit_state.circuit_flow_temperature_setpoint`. The tools are listed in the
gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- The family, profile and revision scope of the physical circuit correspondence,
  and correlated native evidence of measured and requested values, are not
  published here.
- The width and meaning of RR0020 are Unknown.
- Hardware qualification requires separately authorized observations; this page
  performs none and authorizes no live writes.
