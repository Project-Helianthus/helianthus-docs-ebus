# Circuit pump observations and withheld SemReg projection

This page states where the circuit pump status, operating hours and starts are
read and published through the eBUS driver, for the Vaillant controller and
functional-module families. Nothing here is a stability promise before
Helianthus 1.0.

## Source contract and evidence status

Native interpretation starts with the public
[B524 register map, GG=0x02 — Circuits](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x02--circuits)
and its
[Circuit State Enum evidence discussion](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md#circuit-state-enum).
These sources describe only a zero-valued idle observation for RR=0x001B. There
is no known observed nonzero raw code for that selector. A nonzero cloud state
or RR=0x001E enum candidate is not such an observation.

The catalog labels RR=0x001B `circuit_pump_unknown_8`. **Hypothesis:** this
register reports circuit pump status, and every nonzero value indicates active
operation. That interpretation remains unqualified. The documented zero
observation is consistent with off/idle but does not resolve the competing
state-enumeration interpretation. **Unknown:** nonzero codebook, cross-family
applicability, physical on-state correlation, counter reset and rollover
semantics.

The feeds are
[`feeds_circuit.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go);
the Thermal pack's
[`definitions.go`](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go)
(`fields`, `dimensions`, `services`, `capabilities`, `Metadata`) and the
[boiler pump evidence](https://github.com/Project-Helianthus/helianthus-gateway/blob/main/docs/boiler-pump-provenance.md)
bound the rest.

## Exact native identity

Each row is a controller-side B524 read: `PB=0xB5, SB=0x24, OP=0x02,
OT=0x00, GG=0x02, II=<circuit instance>`. The request selector bytes are
`02 00 02 II RRlo RRhi`. Source is the binding's admitted eBUS initiator,
destination is that binding's controller target; request direction is
initiator to target and the value returns target to initiator.

| Native register / read suffix | Catalog representation | Native value | Published |
| --- | --- | --- | --- |
| RR=0x001B / `1B 00` | `circuit_pump_unknown_8`, u16 raw | Raw status; the driver view `circuit_state.circuit_pump_unknown_8` reads zero as false and every nonzero value as true, which is the Hypothesis above | Not published: feed `circuit.pump_status`, the pack has no element for it |
| RR=0x0024 / `24 00` | `circuit_pump_operating_time_total`, u32, hrs | Total hours; `FF FF FF FF` and fewer than four bytes are rejected | Yes, see below |
| RR=0x0025 / `25 00` | `circuit_pump_start_count_total`, u32, count | Total starts; same rejection rule | Not published |

The u32 value is the first four bytes, little-endian. A valid zero is a value.
The rejected `FF FF FF FF` sentinel is implementation evidence, not an
established universal native rule. RR=0x001E is the separate `circuit_state`
candidate, not RR=0x001B; its standby/heating/cooling/DHW candidate enum cannot
qualify a pump Boolean. OP=0x06 with matching numbers is a separate namespace.

## Published

| Register | Feed | Element, unit and subject | Conversion |
| --- | --- | --- | --- |
| `GG=0x02 RR=0x0024` | [`circuit.pump_hours`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go), grade Unknown | `thermal.measurement.pump_running_time`, `unit.second`, pump | hours times 3600; the value 4294967295 is no value |

The pump is the member of its circuit, joined by `thermal.relation.pump_member`.
Circuit instance zero is no boiler pump, and boiler pump evidence does not
populate a circuit pump.

## Kept native

- Pump status: the pack's `thermal.status.pump` fields are not fed from
  RR=0x001B, because the codebook and the circuit correlation are unqualified.
  `thermal.status.operation` and `thermal.action.state` are system-scoped and
  are not a substitute.
- Starts: no element is fed from RR=0x0025.
- Counter reset and rollover: a decrease does not prove a reset, rollover or
  replacement. Do not derive a negative delta or fabricate a rollover.
- Equal values from different circuits, controllers or a boiler do not prove
  identity.

The driver finds circuit instances through the circuit type register
`GG=0x02 RR=0x0002`.

## Where a client reads it

The running time is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. Status and starts are read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`, under
`query.circuits` with `circuit_state.circuit_pump_unknown_8`,
`circuit_state.circuit_pump_operating_time_total` and
`circuit_state.circuit_pump_start_count_total`. The tools are listed in the
gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Pump status, operating hours and starts belong to the
  circuit instance `OP=0x02 GG=0x02 II=circuit` of the controller's B524
  namespace, whose instance number is local to that controller. They are not
  values of a boiler, of a functional module or of the system group; circuit
  instance zero is no boiler pump.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-circuit` (`relation_candidate`) and
  `SRC-SD09-circuit-managing-module` (`configuration_only`, for one validated
  tuple). Neither attachment carries a pump value to another native resource:
  no row joins a circuit pump to a functional module's own pump or to a boiler.
- **Element inventory.** No pump status, operating-time or starts fact has an
  element inventory entry. `thermal.service.circuit` and
  `thermal.capability.read.circuit` are `unknown` with the reason
  `catalog.reason.no_fact_or_relation` and no plane. The common subject of
  these values is not decided; this page proposes none.

Reading these fields establishes no writable support or operation route.

## Open points

- No public nonzero observation of RR=0x001B exists; the on-state comparison
  with zero and an unknown code is not satisfied by any synthetic value.
- The pump running time feed has grade Unknown.
