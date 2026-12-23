# Maintenance and system-off cutover contract

This page states where the controller system switch and the maintenance
indication are read and published through the eBUS driver. Nothing is stable
before Helianthus 1.0. It adds no authentication, authorization, principal,
credential or permission gate.

## Evidence

The public native contract comes first:
[B524 register map](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md),
sections **Table Legend**, **Group Topology**, and **GG=0x00 — System**.
The system table documents the VRC720-family singleton OP=0x02, II=0x00;
this scope does not transfer to the VRC700-family ventilation selectors.
The legend withdraws historical FLAGS-derived access labels as public semantics.
Readable data and printed FLAGS establish no writable support here.

| Native observation | Exact selector and documented representation | Native semantic evidence |
| --- | --- | --- |
| Source-specific system switch | PB=0xB5, SB=0x24, OP=0x02, GG=0x00, II=0x00, RR=0x0007; u8, Boolean-shaped, no physical unit | **Hypothesis** polarity: the observed Vaillant definition ("System mode off") and the candidate write both give 1 = the system is switched off; this is not confirmed on the wire. The catalog name `off_enabled` is final. A universal installation-off meaning is not proven. |
| Source-coded maintenance | PB=0xB5, SB=0x24, OP=0x02, GG=0x00, II=0x00, RR=0x0096; u8, bool, no physical unit | The catalog records `maintenance_active`, ebusd `MaintenanceDue`, one-byte observation and FLAGS=0x01. **Hypothesis** for a family-qualified maintenance interpretation; exact due/active meaning and its relationship to diagnosis remain **Unknown** without correlated public evidence. |

The [system feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go)
read both registers from the controller. The
[read-only mapping fixture](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json)
covers the rows the controller rule declares for the families the register
matrix lists. The rule is stated in the
[controller qualification](vaillant-controller-qualification-v1.md). The
maintenance and system-state registers of this page are declared by that rule for
the families whose register matrix row lists them, with the evidence grade and
the hardware test level recorded beside them. Where no public page states a fact
of a register, such as its unit or reference, that fact is `Unknown` and this
page names it. A display label alone is not a register identity.

## Published

| Register | Feed | Element, subject and value |
| --- | --- | --- |
| `GG=0x00 RR=0x0096` | [`system.maintenance`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_system.go), grade Hypothesis | `thermal.status.maintenance` on the system: raw 1 (or true) is `due`, raw 0 (or false) is `clear`. Another code has no symbol and stays native; a failed or absent reply leaves the value unchanged |

Maintenance is not a fault: `due` does not set `thermal.status.fault` present,
and `clear` does not establish fault clear, an operation state or a system mode.

## Kept native

The system switch `RR=0x0007` stays native: feed `system.switch` states that the
system switch is not a mode fact. Its polarity and installation scope are
unresolved, so false cannot choose auto, heat or cool, and true cannot
establish every service's off mode. It publishes no `thermal.mode.system`,
`thermal.status.operation`, `thermal.action.state` or `thermal.status.fault`.
The separate system overrun `thermal.overrun.hvac_system_off` comes from the
special-function codes of other registers, not from `RR=0x0007`.

The driver view renders both registers as booleans: a decoded zero is false, any
decoded nonzero is true, also for a code whose meaning is unknown, and a failed
read retains the previous boolean without its own age.

`OP=0x06` selectors and other instances never substitute for these rows.

## Where a client reads it

The maintenance status is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The booleans are read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`, under
`query.system` with `system_state.system_off` and
`system_state.maintenance_active`. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md),
including `ebus_v1_semantic_system_get`, which returns the system record.

## Native attachment

- **Native resource.** Both values belong to the singleton system group
  `OP=0x02 GG=0x00 II=0x00` of the B524 semantic root, at `RR=0x0007` and
  `RR=0x0096`. The system group is a native resource of the controller; it is
  not by itself a thermal system of the common model.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list no attachment that carries a system-group register to another native
  resource, so neither value reaches a zone, a circuit, the hot-water group or
  a functional module.
- **Element inventory.** The system switch has no element inventory entry.
  `thermal.mode.system` (`member`, control), `thermal.status.operation` and
  `thermal.status.fault` (`member`, diagnostic) have a thermal system as subject
  kind and are not targets of these values.

## Open points

- The polarity of `RR=0x0007` and the exact due/active meaning of `RR=0x0096`
  are not confirmed on the wire.
