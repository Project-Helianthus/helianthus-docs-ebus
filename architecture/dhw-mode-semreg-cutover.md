# DHW mode and special-function SemReg cutover

This page states where the domestic hot water operating mode and special
function are read and published through the eBUS driver, and where the write of
the mode goes. Nothing is stable before Helianthus 1.0.

## Evidence and source authority

- [Native register map](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md): sections “GG=0x01 — Native Domestic Hot Water”, “opmode — Operation mode”, and “sfmode — Special function”. These are the public native contract first; candidate descriptions remain candidates.
- [Semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md): the DHW and boiler-status sections.
- [DHW feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go) and [overrun feeds](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go): the rows that bind the registers to elements.
- [Thermal definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go): `fields`, `dimensions`, `services`, `capabilities`, `operations`, and `Metadata`.
- [Existing thermal mapping index](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/fixtures/vaillant-semreg-thermal-map-v1.json): it covers temperatures, not these DHW inputs, and its unknown qualification does not authorize a DHW binding.

**Proven (source inspection):** the driver behavior and pack inventory below are
directly present in these sources. That label does not prove a native wire
interpretation or qualify an installation. **Hypothesis:** candidate
special-function/load interpretations pending native correlation. **Unknown:**
unsupported layouts, applicability, or absent evidence. Qualification,
acquisition success, freshness and admission are separate axes.

## Registers

The DHW read namespace is `PB=0xB5, SB=0x24, OP=0x02, GG=0x01, II=0x00`.
`OP=0x06, GG=0x01` means primary heat sources and is never a DHW replacement.
The native register map only establishes this local instance.

| Input | Register, native type and evidence | What the driver does with it |
| --- | --- | --- |
| Native configured mode | `RR=0x0003`, `u16`; the catalog's historical short-probe range hint is 0..2 (**Hypothesis** until a matching complete OP01/OP07 description qualifies it). The opmode DHW labels are 0 off, 1 auto, 2 heat; the enum also lists 3 night. Per-family support for code 3 is **Unknown**; the hint alone cannot exclude it. | Published as `thermal.mode.dhw`, see below |
| Special-function mode input | `RR=0x000D`, `u8`, observed one-byte reply width; normal code 0, DHW load code 6 in `sfmode`. The write/reaction descriptions for this register are candidate evidence only. | Kept native. The driver decodes it through its u16 decoder; the one-byte width is the native evidence. Its generic labels read 2 as quickveto and 3/4 as away, and do not recognize 6 as load; those labels do not establish DHW semantics. |
| Special-function state | `RR=0x000F`, `u16` state, not gated by circuit type. Code 9 as one-time tank loading is explicitly candidate evidence. | Feeds the overrun elements, see below. It is not the value of `0x000D`. |
| Time-program membership | No exact membership selector or Boolean derivation is established. | Not published |
| Boost | Candidate load code 6 at `0x000D` and candidate state 9 at `0x000F` are different inputs. | Neither is a qualified Boolean boost observation |
| Pump-active status | `RR=0x0002` (circulation pump) and `RR=0x0006` (DHW pump) in this DHW namespace | Kept native; no qualified equivalence to operation state, which stays a Hypothesis |

For gated rows the native discovery predicate is `RR=0x0001`, exact two-byte
UIN, nonzero for presence; zero is `not_present`, and empty/wrong-width/NACK/
decode failure/unmatched is `unknown`. That presence zero is distinct from mode
zero, which is valid off. Ungated `0x000F` does not establish a DHW service by
itself. Applicability remains family- and binding-specific.

## Published

| Register | Feed | Element, subject and value |
| --- | --- | --- |
| `GG=0x01 RR=0x0003` | [`dhw.mode`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_dhw.go) | `thermal.mode.dhw`, subject dhw. VRC700 family: 0 `off`, 1 `auto`, 2 (day) `manual`. VRC720 family: 0 `off`, 1 (time controlled) `auto`, 2 `manual`. The driver also publishes `thermal.mode.dhw_supported` with `auto`, `manual`, `off` |
| `GG=0x01 RR=0x000F` | [`dhw.special_function`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/feeds_overrun.go) rows | Overrun facts on the system: code 3 `thermal.overrun.party`, 5 `thermal.overrun.one_day_away`, 6 `thermal.overrun.one_day_at_home`, 9 `thermal.overrun.one_time_dhw`, 10 `thermal.overrun.hvac_system_off`; codes 7 and 8 name no overrun. The raw value stays native |

The pack declares the capability `thermal.capability.set_dhw_mode` with the
operation `thermal.operation.set_dhw_mode`; the driver publishes it where the
owner supplies an executor.

## Kept native

A published mode symbol is not the raw code. The raw `0x0003` value and the
special-function mode stay readable in the driver namespace:

- The DHW view renders 0 as `off`, 1 as `auto`, 2 as `heat` and any other or
  missing value as `auto`, with a preset from the special function.
- The boiler view mirrors the configured mode and renders 0 → `OFF`, 1 → `ON`,
  2 → `AUTO`, other → `UNKNOWN(raw)`. These differ from the DHW view. Neither
  decoder proves native semantics, and a boiler mirror is not an independent
  boiler-source fact.
- Preset `schedule` is selected from mode 1; it is not a read of current slot
  membership, and no membership fact may be reconstructed from that label.

No system mode, system action or system active/idle fact follows from a DHW
value: `thermal.mode.system`, `thermal.action.state` and
`thermal.status.operation` are system-scoped. Missing, malformed or unknown
input is never mode off, auto, normal special function or Boolean false; valid
mode 0 and special function 0 retain their value.

## Where a client reads it

The published mode and overruns are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The raw values and legacy renderings are read from the
driver namespace `ebusreg` with `driver_members_list` and `driver_member_get`:
`query.dhw` with `dhw_config.dhw_operating_mode`, `dhw_config.preset` and
`dhw_state.dhw_special_function_mode`, and `query.boiler_status` with
`boiler_config.dhw_operating_mode`. The mode is set with the shared operation
`thermal.operation.set_dhw_mode` through `driver_method_call`. The tools are
listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Native attachment

- **Native resource.** Configured mode, special-function mode and state, and
  the pump-active registers belong to the controller's native hot-water group
  `OP=0x02 GG=0x01 II=0x00`, the singleton instance the register map
  establishes. `OP=0x06 GG=0x01` is a different native resource (primary heat
  sources) and the circuit group's virtual native-water entry at II09 is a
  third; neither is this group.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list no attachment of the native hot-water group. `SRC-SD15-module-cylinder`
  attaches a cylinder instance of `OP=0x02 GG=0x05` to a functional module by
  configuration only; it does not reach this group.
- **Element inventory.** No special-function, time-program membership or boost
  fact has an element inventory entry. `thermal.service.dhw` and
  `thermal.capability.read.dhw` are `unknown` with the reason
  `catalog.reason.no_fact_or_relation` and no plane. `thermal.mode.system`,
  `thermal.action.state` and `thermal.status.operation` are `member` facts whose
  subject is a thermal system; none of them is a target of these values.

A second DHW instance is an identity-isolation requirement, not a claim of
native support; `II=0x00` of two different sources is two identities.

## Write route

The hot-water mode write uses `GG=0x01` `II=0x00` `RR=0x0003`, `PB=0xB5 SB=0x24 OP=0x02`, the selector `development/ha-integration.md` documents for the existing write.

The native value is the register's documented enumeration. No temperature conversion applies.

The admitted range is the enumeration the device reports for that register in its B524 description record where that query exists and the device answers it. The register-map values apply only where no query exists. Where the query exists but the device returns no reply or no result, the limits stay unknown and the documented values are not substituted. Unknown limits do not remove the setting and refuse no value for its range: the write is allowed.

The regulator decides about the write: its reply and the readback are the result. Acknowledgement is the target's response to the initiator-to-target telegram (eBUS data link layer V1.3.1). Readback is one read of `RR=0x0003` in the same lifecycle generation after the response.

The capability is published where the controller rule declares `RR=0x0003` for the device. The B524 access flag of a reply and the description record do not add or remove it: both are information, and bit 1 of the attribute byte has only a [candidate meaning](../protocols/vaillant/ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06). A device without a declared `RR=0x0003` has no capability for this key, and its service states that it has none. The operation is EE04's inventory entry for this selector.

## Open points

- Qualified per-family decoding and reply widths, special-function mode and
  state correlation, membership and boost derivation and a second DHW identity
  are not established.
- Code 3 (night) of `RR=0x0003` has no published mapping; its per-family support
  is Unknown.
- No command or writable capability follows from read metadata, raw zero,
  register flag values or candidate write descriptions.
