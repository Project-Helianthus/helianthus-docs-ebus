# Boiler temperature SemReg mapping

> **License:** AGPL-3.0. This is a Helianthus mapping page, not a native
> protocol specification.

This page covers the boiler flow and return temperatures: what the native
register is, how the eBUS driver publishes it, and what stays unknown. It adds no
controller profile or boiler qualification rule. Nothing is stable before
Helianthus 1.0.

## Native contract and evidence boundary

Start with the public [B509 wire contract](../protocols/vaillant/ebus-vaillant-b509.md#wire-shape),
its [Device-Type Gate](../protocols/vaillant/ebus-vaillant-b509.md#device-type-gate-register-address-collision),
the [boiler register candidates](../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md#direct-read-candidates),
and the [name correspondence fixture](../protocols/vaillant/fixtures/b509-register-name-correspondence.csv).
The flow row identifies operation `0D`, selector bytes `18 00`, canonical name
`flow_temperature`, and codec `DATA2c`. There is no boiler-return row. Selector
bytes are written in wire order: interpreting those bytes as a numeric
little-endian symbolic address remains **Hypothesis** under the native page.
Do not confuse selector byte order with the documented
[DATA2c value codec](../types/primitives.md#data2c-d2c).

**Hypothesis — native flow meaning:** the public boiler-family correspondence
supports a candidate flow temperature, not target-qualified wire proof. The
[evidence for one product](../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md#product-evidence-for-0x1800)
does not change this grade: its manufacturer source covers the display code, not
the selector or the codec.
**Unknown — native boiler return source:** no accepted selector or codec is
established for this field. Unproven meaning or polarity elsewhere remains
Hypothesis or Unknown; an application label never resolves it.

## Native attachment

- **Native resource.** Boiler flow belongs to the B509 register space of the
  qualified boiler target: `PB=0xB5, SB=0x09, OP=0x0D`, selector `18 00`, at
  the boiler-class bus participant that the product-ID gate identifies. It is
  not a value of the controller's B524 namespace. Boiler return has no native
  resource, because no native source is accepted for it. The B524 system flow
  `(OP=0x02, GG=0x00, II=0x00, RR=0x004B)` belongs to the system group of the
  B524 semantic root, a different native resource.
- **Relation candidates.** None. The
  [structural relation candidates](fixtures/structural-relation-candidates-v1.json)
  list attachments inside the controller's B524 namespace only. Their
  heat-source slot row `SRI-heat-source-slots` (`OP=0x06 GG=0x01/0x02`) leaves
  the correspondence between a slot and a direct bus entry unresolved
  (`two_views_unresolved`), so no candidate joins the boiler's B509 value to a
  controller slot, to the system group or to a circuit.
- **Element inventory.** The flow target
  `thermal.measurement.heat_generator_flow_temperature` is `member`.
  The subject is the boiler. The registry also defines
  `thermal.measurement.heat_generator_return_temperature`; no native source feeds
  it.

## Two-field mapping and qualification

| Existing boiler field | Native source and evidence | Required qualification | Element and disposition |
| --- | --- | --- | --- |
| Flow: `FlowTemperatureC` | B509 `PB=0xB5, SB=0x09, OP=0x0D`, complete selector `18 00`; initiator-to-boiler-target request, target-to-initiator reply; `DATA2c`, °C. Native meaning **Hypothesis**; software source **Proven**. | Declared boiler target: manufacturer `0xB5` and a boiler-class device ID the B509 device-type gate names, at the address it answers on. Hardware test level `declared`. Heat-pump class targets are not boiler targets. | Published element `thermal.measurement.heat_generator_flow_temperature`, `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15), heat generator. A valid routed boiler B509 `0x1800` DATA2c reply publishes this element with no qualified-binding condition. Publisher `ebusreg`. |
| Return: `ReturnTemperatureC` | No accepted native source, selector, codec or source unit; evidence **Unknown**. Legacy C suffix is not source evidence. | No accepted native return selector, response shape, codec or unit is named. The fact stays unknown. | No value is published for `thermal.measurement.heat_generator_return_temperature`, neither as zero nor from the flow value. |

The [controller qualification](vaillant-controller-qualification-v1.md)
declares the boiler target separately from the controller pairs. Heat-pump class
targets stay excluded.

The driver code is in
[`boiler_flow.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/output/boiler_flow.go)
(native view) and
[`thermal_boiler_publication.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/thermal_boiler_publication.go)
(element).

## Value rules

Flow is `DATA2c`: a signed little-endian integer divided by 16, in °C. The
element bounds are inclusive `-100..200 °C` (173.15 to 473.15 kelvin). Bounds
are semantic validation, not a claim about a boiler's physical operating range.

| Value bytes | Meaning |
| --- | --- |
| `20 03` | `50 °C` |
| `00 00` | `0 °C`; a value, never absence |
| `C0 F9` | `-100 °C`, the lower element bound |
| `BF F9` | `-100.0625 °C`, outside the element bounds |
| `80 0C` | `200 °C`, the upper element bound |
| `81 0C` | `200.0625 °C`, outside the element bounds |
| `00 80` | Replacement value; no update |
| fewer than two bytes | No update |

The public native contract describes both `0D 18 00 data...` and `18 00 data...`
response forms. The element publisher takes exactly two value bytes after the
reply envelope of the bound form; the native view takes the first two bytes of a
longer payload.

### Reported three-byte reply data

For one boiler product, the register map records the data bytes `E6 02 00` for
`0D 18 00`. In the candidate layout, `E6 02` is `46.375 °C` and `00` is a sensor
status. The present driver does not read that layout:

- **Element publisher.** It requires an echo of the selector, or of the operation
  and the selector, and then exactly two value bytes. Three bytes after either
  echo, or three bytes without an echo, publish no element.
- **Native view.** It takes the first two bytes of a longer payload and does not
  evaluate the status. A value there does not show that the sensor status is good.

The report does not say which echo, if any, preceded the three bytes. This page
therefore does not say what the driver returns for that product. The third byte
must not be dropped to make the reply fit the two-byte rule. Its meaning and the
products that send it are open in the
[register map](../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md#open-questions).
The report qualifies no boiler, and the declared boiler target stays as it is.

## Published flow receipt lifetime

For the admitted, addressed B509 `0D 18 00` flow observation, the
[thermal pack receipt policy](https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/packs/thermal-hvac-v1.md#observed-boiler-flow-receipt-lifetime)
defines `ebusreg.freshness.heat_generator_flow` version `1.0.0` for
`thermal.measurement.heat_generator_flow_temperature` on the acquired heat
generator. The policy governs software display from the original receipt.
Bus polling and native cache timing are separate. The display lifetime gives
no evidence of a manufacturer lifetime and grants no safety or write authority.

A missed read or invalid reply creates no observation. The retained sample
keeps its original receipt and revision. A valid replacement that passes
admission starts its own lifetime from its own receipt. Explicit source
withdrawal takes effect immediately, even while the sample is fresh. A
withdrawn source cannot contribute a current value. If the kernel cannot
establish elapsed time under the pack's clock rules, freshness is `unknown`
and the display supplies no current value.

For example, with comparable receipt and evaluation times, an available sample
received at `t = 0 s` is fresh. A poll misses at `t = 30 s` and the same sample
becomes `stale` and `degraded`. It can be shown as the last known value, with
its stale state and its original receipt. At `t = 60 s` it is `expired` and
`unavailable` for current display. An admitted replacement at `t = 65 s` is
fresh on its own receipt. If that source is withdrawn at `t = 70 s`, it stops
contributing a current value immediately. The pack's
[acceptance vectors](https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/packs/thermal-hvac-acceptance-vectors.json)
exercise this timeline.

## The other elements

The controller registers, their feeds and their elements are one row each in the
[B524 semantic mapping](b524-semantic-mapping.md#semreg-publication).
Its main temperature, setpoint and mode rows are system outdoor air
`GG=0x00 RR=0x0073` and its average `RR=0x0095`, system flow `RR=0x004B`, system
pressure `RR=0x0039`, hot-water mode, setpoint and temperature `GG=0x01`
`RR=0x0003`, `0x0004`, `0x0005`, circuit flow `GG=0x02 RR=0x0008`, and zone mode,
air temperature, setpoint and humidity `GG=0x03` `RR=0x0006`, `0x000F`, `0x0022`,
`0x0028`. The system switch `GG=0x00 RR=0x0007`, circuit cooling
`GG=0x02 RR=0x0006`, circuit special function `GG=0x02 RR=0x001D` and heating
computed effective `GG=0x03 RR=0x0014` stay native.
The three B509 elements of the boiler are the flow temperature above and the
limits of two more registers:

| SemReg element | Subject | SI conversion | Evidence grade | Publisher | Feed |
| --- | --- | --- | --- | --- | --- |
| `thermal.measurement.heat_generator_flow_temperature` | boiler flow, B509 `OP=0x0D` selector `18 00` (`0x1800`) `DATA2c` | kelvin = degrees Celsius plus 273.15 | Hypothesis | `ebusreg` | no row in `heat/`: [`thermal_boiler_publication.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/owner/thermal_boiler_publication.go) |
| `thermal.limit.heat_generator_heating_flow_temperature_maximum` | heat generator, B509 register `0x0E04` | kelvin = degrees Celsius plus 273.15 | Proven | `ebusreg` | [`boiler_settings.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/boiler_settings.go) |
| `thermal.limit.heat_generator_dhw_charging_flow_temperature_maximum` | heat generator, B509 register `0x0F04` | kelvin = degrees Celsius plus 273.15 | Proven | `ebusreg` | [`boiler_settings.go`](https://github.com/Project-Helianthus/helianthus-ebusreg/blob/main/driver/vaillant/heat/boiler_settings.go) |

## Where a client reads it

Published elements are read from the shared graph with
`semantic_v1_resources_list`, `semantic_v1_traverse` and
`semantic_v1_lens_get`. The native view is read from the driver namespace
`ebusreg` with `driver_members_list` and `driver_member_get`:
`query.boiler_status` with `boiler_state.flow_temperature` and
`boiler_state.return_temperature_c`. GraphQL declares
`boiler_state.flow_temperature_c` / `return_temperature_c`. Circuit
`flow_temperature_c` and solar `return_temperature_c` are separate fields. The
tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Examined, not admitted

- [B524 circuit flow](../protocols/vaillant/ebus-vaillant-b524-register-map.md):
  `(OP=0x02, GG=0x02, II=circuit instance, RR=0x0008)` is circuit flow, explicitly
  **not boiler return**.
- B524 system flow `(OP=0x02, GG=0x00, II=0x00, RR=0x004B)` is a distinct
  controller observation of the B524 semantic root's system group. It is not a
  source of boiler flow. The
  [existing typed map](fixtures/vaillant-semreg-thermal-map-v1.json) explicitly
  forbids substituting B509 for B524 rows; neither direction supplies identity
  equivalence.
- [OP06 controller-mediated selectors](../protocols/vaillant/ebus-vaillant-b524-register-map.md#op0x06--controller-mediated-device-parameters)
  remain a different namespace. Their unproven layouts/meanings do not supply
  either boiler temperature.
- B509 selector `39 00` (`0x3900`) is a setpoint candidate, with flow-versus-return
  regulation meaning unresolved in the boiler register map. It is not a
  measured return value or a replacement for `18 00`.
- Return-bearing fields in [B511](../protocols/vaillant/ebus-vaillant-b511.md),
  [B512](../protocols/vaillant/ebus-vaillant-b512.md),
  [B514](../protocols/vaillant/ebus-vaillant-b514.md),
  [service 05h](../protocols/ebus-services/ebus-service-05h.md), and
  [service 08h](../protocols/ebus-services/ebus-service-08h.md) belong to other
  service/selector or device-family contexts. They are unqualified for boiler
  return. Similar names do not establish an accepted boiler-return source.

## Open points

The driver's element publisher takes a binding qualification from its caller and
publishes nothing without one. The mapping row above and the qualification
fixture declare no qualified-binding condition. Which of the two describes a
given runtime is not established here.
