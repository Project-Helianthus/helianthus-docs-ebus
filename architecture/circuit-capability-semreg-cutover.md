# Circuit topology and cooling capability cutover

This page states where the circuit type, the cooling-enabled setting and the
circuit read service are read and published through the eBUS driver. Nothing
here is stable before Helianthus 1.0.

## Evidence and authority

| Source | Sections or functions used | Authority and limits |
| --- | --- | --- |
| [B524 register catalog](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md) | “GG=0x02 — Circuits”, “mctype — Circuit type”, “Enumerations that differ by family”, unresolved names near the end | Native documentation contract; profile-scoped observations, candidate labels and unresolved evidence retain their stated limits. |
| [Circuit feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) and [relations](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/relations.go) | Feed rows and published relations | **Proven as source behavior**; not proof of installed topology or native semantics. |
| [Thermal definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go) | `fields`, `dimensions`, `services`, `capabilities`, `Metadata` | **Proven as pack vocabulary**: circuit/DHW services and read capabilities exist; circuit type, cooling-enabled and managing-module fields do not. |
| [Existing typed thermal mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json) | `qualification`, `mappings`, `lifecycle`, `nonclaims` | The thermal map covers the rows the controller rule declares for the families the register matrix lists, with the grade and hardware test level recorded beside them. It supplies no topology and no circuit type, cooling-enabled or managing-module fact. |

**Proven**, **Hypothesis** and **Unknown** describe evidence, separately from
qualification, acquisition success, freshness and admission. A successful read
does not qualify a binding. **Unknown:** an installation-qualified presence/role
predicate for the virtual native-water identity.

## Native selectors

Both field selectors are reads with `PB=0xB5, SB=0x24, OP=0x02, OT=0x00,
GG=0x02, II=<native circuit instance>`. Register bytes are little-endian:
RR `0x0002` is `02 00`; RR `0x0006` is `06 00`. Preserve the qualified
initiator QQ and controller destination ZZ, request direction initiator-to-target
and value direction target-to-initiator. Neither address nor instance alone
identifies a physical device. OP=0x06 is a separate namespace and cannot
substitute for these OP=0x02 observations.

| Native information | Public contract | What the driver does with it |
| --- | --- | --- |
| Type: `(0x02,0x02,II,0x0002)` | `u16`, unitless enumeration. VRC720-family profile: 0 inactive, 1 heating, 2 fixed value, 3 DHW, 4 return increase. Raw `01 00` and `00 00` are documented profile observations. Labels remain subject to the catalog's candidate/conflict notes. | Not an element. It stays native and decides whether a circuit is active. |
| Cooling-enabled: `(0x02,0x02,II,0x0006)` | `u8`, unitless Boolean, 0 off / 1 on. This is separate from type and from actual cooling operation. | Feed `circuit.cooling_enabled` keeps it native: circuit cooling enabled has no SemReg element. |
| Service presence / managing role | VRC720-family II00–II08 are ordinary candidates; II09 is virtual native-water, not a physical heating circuit. Other/unknown families require separate qualification. Empty/null is not a valid value and cannot distinguish absence, inactivity and unsupported addressing. | Active circuits become resources of the graph. |

The managing-module rule's native inputs are OP=0x02, GG=0x00, II=0x00,
RR=0x0036 (system scheme) and RR=0x002F (module configuration), plus the
separate FM5 interpretation context. The driver assigns a functional-module
identity only for system scheme 1, module configuration 2 and interpreted FM5
mode; otherwise the role is Unknown. This is a derived topology rule, not an
individual circuit ownership telegram, and it does not qualify other
installations or reassignments.

Type code 2 is fixed-value control, not cooling. The zone-side labels radiator,
underfloor and mixed for codes 0–2 are a different interpretation and do not
name circuit types; neither establishes physical emitter identity. A type is not
the cooling flag, and a false flag is valid evidence, not missing. For II09 the
public native contract supplies **no** temperature or status presence predicate,
and RR0020 is raw status rather than a temperature.

## Published

| Register | Feed | Element | Subject |
| --- | --- | --- | --- |
| `GG=0x02 RR=0x0008` | [`circuit.read_capability`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_circuit.go) | `thermal.capability.read.circuit` | circuit |

The feed table declares that capability row, but the publisher stages no
capability from it, so the driver publishes no circuit read capability today.

The relations are published from
[relations.go](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/relations.go):
`thermal.relation.system_member` from the system to each member,
`thermal.relation.pump_member` from a circuit to its pump, and
`thermal.relation.fluid_supply` from a circuit to a zone according to the
zone's circuit assignment register. The raw assignment `0x00FF`, a value above
`0xFF` or an inactive circuit yields no `fluid_supply` relation.

## Kept native

| Item | Element | Why it stays native |
| --- | --- | --- |
| Native circuit type | None | The pack has no circuit type field. A graph-only consumer cannot reconstruct the type, emitter kind, mixer or physical equipment identity. |
| Native cooling-enabled | None | The pack has no cooling-enabled field. A graph-only consumer cannot safely offer cooling based on type, mode or action. |
| Virtual native-water entry (II09) | None | No native statement joins II09 to the hot-water group, so it binds no hot-water service and is never a physical heating circuit. |
| Managing module | None | The pack has no managing-module field. |

No type, mode or action value substitutes for these: `thermal.action.state`,
`thermal.mode.system` and `thermal.status.operation` do not express them. A
read capability is not writable support, and no operation binding is added.

A full register scan probes circuit instances II00–II0A.

## Where a client reads it

Resources and relations are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. Native values are read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`; the circuit
records are `query.circuits`, with `circuit_status.circuit_type`,
`circuit_config.circuit_cooling_enabled` and
`circuit_status.managing_device`. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Circuit type and cooling-enabled belong to the circuit
  instance `OP=0x02 GG=0x02 II=circuit` of the controller's B524 namespace,
  whose instance number is local to that controller. The virtual native-water
  entry at II09 is an instance position of the same circuit group; it is not
  the native hot-water group `OP=0x02 GG=0x01 II=0x00`, and no native statement
  joins the two. The module rule's inputs belong to the system group
  `OP=0x02 GG=0x00 II=0x00` of the B524 semantic root.
- **Relation candidates.** The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  offer `SRC-SD15-controller-circuit` (`relation_candidate`: the circuit
  instance exists only inside the controller's namespace) and
  `SRC-SD09-circuit-managing-module` (`configuration_only`: ownership comes from
  installer configuration codes for one validated tuple, every other tuple
  stays unknown). The zone-to-circuit rows are `SRC-SD06-zone-to-circuit`
  (`unresolved`) and `SRC-SD07-zone-to-circuit-fallback` (`absent`). No row
  attaches the II09 entry to the hot-water group.
- **Element inventory.** Circuit type, cooling-enabled, presence and managing
  module have no element inventory entry. `thermal.service.circuit`,
  `thermal.capability.read.circuit`, `thermal.service.dhw` and
  `thermal.capability.read.dhw` are `unknown` with the reason
  `catalog.reason.no_fact_or_relation` and no plane. The common subject of
  these values is not decided; this page proposes none.

A display index, zone number, number of circuits or temperature cannot create an
asset, identity or physical device. Neither type 1 nor type 3 supplies physical
identity.

## Open points

- The registry's element inventory states that the circuit read service is
  `unknown`, while the driver feed table names
  `thermal.capability.read.circuit`; the publisher does not stage it.
- A qualified presence predicate for II09 is Unknown.
- Hardware correlation of the managing-module rule beyond the one validated
  tuple is not established.
