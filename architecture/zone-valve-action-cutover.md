# Zone valve and derived-action cutover

> License: AGPL-3.0. Where the raw zone valve status and the derived zone action
> are read and published through the eBUS driver.

Nothing here is stable before Helianthus 1.0.

## Evidence and source boundary

**Proven (source inspection only):** the behavior below is present in the
driver. This is code evidence, not independent proof of valve movement or
delivered heat.

The public native contract comes first: the [B524 framing reference][wire],
[zone register catalog][zones] and [circuit type catalog][circuit-type].
The zone catalog describes `RR=0x0012` as a read-only u16 status with
`0=closed, 1=open`. That catalog claim does not establish measured percentage
travel or heat delivery. **Unknown:** hardware correlation, family/firmware
applicability and representability of an observed zone heat-delivery action.
**Hypothesis:** valve-open plus circuit context could support a source-specific
activity indication after independent qualification; it is not an admitted
measured-action mapping.

The [semantic mapping, zones section][semantic] establishes the zones surface,
but its Zone Mode Derivation discussion is about mode and preset, not proof of
the action derivation. The [thermal mapping fixture][fixture] covers the rows the
controller rule declares for the families the register matrix lists, with the
grade and hardware test level recorded beside them. It has no valve or action
row.

## Registers

For a local zone instance `II=z`, the complete native selector is:

| Role | PB/SB; opcode, operation, group, instance, register | Read payload |
| --- | --- | --- |
| Valve status | B5/24; 02, 00, 03, z, 0012 | `02 00 03 z 12 00` |
| Native zone/circuit association evidence | B5/24; 02, 00, 03, z, 001C | `02 00 03 z 1C 00` |
| Room-sensor mapping input | B5/24; 02, 00, 03, z, 0013 | `02 00 03 z 13 00` |
| Circuit type context | B5/24; 02, 00, 02, c, 0002 | `02 00 02 c 02 00` |

Here `z` and `c` are native instance bytes, not display numbering. Requests are
initiator-to-target and values target-to-initiator. Do not substitute OP=0x06 for
OP=0x02 or merge their identities. The catalog's valve representation is u16;
the driver decoder accepts a single byte, otherwise reads the first two bytes
little-endian and does not itself reject trailing bytes. Decoder permissiveness
is not native width qualification.

## Published

| Register | Feed | Element, unit and subject |
| --- | --- | --- |
| `GG=0x03 RR=0x0012` | [`zone.valve_position`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_zone.go), grade Hypothesis | `thermal.measurement.valve_position`, `unit.ratio`, terminal unit: status 0 is 0 and status 1 is 1; any other value is not published |

The ratio is the closed/open status, not a measured travel. A closed valve does
not prove zero residual heat delivery or an idle system, and an open valve does
not prove heat delivery or demand. It is not put into a demand element.

## Kept native

The zone action is not published: the pack's `thermal.action.state` is
system-scoped (`thermal.action.zone_state` exists in the registry but no feed
writes it), and no native statement establishes delivery. No per-zone operation
is established for valve or action writes.

The driver's native zone view derives:

- action: empty for a missing or unknown status; status 0 gives `idle`; status
  1 gives `cooling` only when the circuit type is 2, otherwise `heating`,
  including when the circuit context is missing;
- the circuit type from the zone's cached type, otherwise from the associated
  circuit, which comes from the room-sensor mapping RR0013 (nil, 0, FF, FFFF and
  out-of-range values fall back to the zone instance; 1..20 hexadecimal map to
  value minus one). Neither that mapping nor equal instance numbers proves
  hydraulic association, and RR001C is raw association evidence whose signed
  interpretation is unconfirmed;
- a percentage of raw / 655.35: raw 0 is 0%, raw 1 about 0.0015259% and raw
  65535 is 100%. This conversion is legacy behavior, not a qualified travel
  scale.

The public circuit catalog calls type 2 fixed-value control, not cooling; type 1
is heating, and cooling capability is separate. Neither cooling capability nor a
configured circuit type proves present cooling delivery. Demand, valve opening,
circuit configuration and actual delivery remain separate.

## Where a client reads it

The valve position is read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The action, percentage and circuit context are read from
the driver namespace `ebusreg` with `driver_members_list` and
`driver_member_get`: `query.zones` with `zone_state.hvac_action`,
`zone_state.zone_valve_position`, `zone_config.circuit_type` and
`zone_config.associated_circuit`. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- Hardware correlation, qualified association and native delivery evidence are
  not published.
- `deriveZoneHvacAction` with circuit type 2 gives `cooling`, which conflicts
  with the catalog's fixed-value meaning of type 2.

[wire]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524.md
[zones]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md#gg0x03--zones-multi-instance
[circuit-type]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md#mctype--circuit-type
[semantic]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md
[fixture]: https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json
