# Solar-loop temperature identity and cutover loss

This page states where the measured solar temperatures of the native catalog are
read through the eBUS driver, and why they are not published into the shared
graph. Collector and putative return observations are separate. Cylinder
observations are described solely to prevent substitution across groups. Nothing
here is stable before the Helianthus 1.0 release.

## Sources and authority

- **N — native contract first:** [B524 register map](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/protocols/vaillant/ebus-vaillant-b524-register-map.md),
  table legend, Group Topology, GG=0x04 Solar Circuit and GG=0x05 Solar Loaded
  Cylinder. Its `†` rows are CSV value matches with false-positive risk, not
  independently confirmed semantics. Catalog ranges are historical probe hints.
- **L — semantic mapping:** [B524 semantic mapping](https://github.com/Project-Helianthus/helianthus-docs-ebus/blob/main/architecture/b524-semantic-mapping.md),
  the solar and cylinder sections.
- **T — vocabulary only:** [existing Thermal definitions](https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go),
  `fields`, `services`, `dimensions` and `Metadata`, and the
  [registry pack metadata](https://github.com/Project-Helianthus/helianthus-docs-semantic/blob/main/api/v1/pack-metadata-v1.json).

**Proven** below means a directly inspectable documentation or code fact, with
that evidence scope stated. **Hypothesis** means a candidate physical meaning;
**Unknown** means the sources do not settle it. These labels are separate from
device/profile qualification and runtime admission. An implementation label, a
decoded number or a matching Thermal field cannot prove sensor location, medium,
unit or topology.

## Registers

All rows use PB/SB `B5/24`, read opcode `0x02`; OP=0x06 is a different namespace.
The measured GG=0x04 set is exactly RR=0x0003 and RR=0x0007 at II=0x00, the only
instance the driver reads. N's group topology lists a profile interval
II=0x00..0x01, while its GG=0x04 detail says II=0x00. This discrepancy does not
qualify II=0x01.

| Observation | Native selector (OP/GG/II/RR) | N row / interpretation status | Driver view attribute | Publication |
|---|---|---|---|---|
| Collector candidate | `02/04/00/0003` | `solar_collector_temperature`, f32, °C, hint -40..155; **Hypothesis** (`†`) | `solar_status.collector_temperature_c` | No feed; not published |
| Return candidate | `02/04/00/0007` | `solar_yield_temperature`, f32, °C; no range hint; **Hypothesis** (`†`); physical return location **Unknown** | `solar_status.return_temperature_c` | No feed; not published |
| Separate cylinder boundary, not a GG=0x04 field | `02/05/00/0004` and `02/05/01/0004` | `solar_cylinder_bottom_temperature`, f32, °C, hint -10..110; **Hypothesis** (`†`) | `cylinder_status.temperature_c` | See the [cylinder page](cylinder-temperature-cutover.md); never fills collector or return |

The yield and return names of `RR=0x0007` differ between the catalog and the
driver view; that is a source difference, not proof of sensor placement. The
driver decodes little-endian IEEE f32, rejects fewer than four bytes and
non-finite values, accepts a longer value's first four bytes, applies no
temperature range and preserves exact zero. N makes f32 byte order
profile-dependent; the characterized controller-family byte order must not be
generalized to an unknown family.

GG=0x04 RR=0x0004 (a candidate K limit, not cylinder or measured temperature),
RR=0x0005/0x0006 protection limits, pump flags and hours, RR=0x0009 (current
yield in the driver view, raw flow-rate candidate in N) and solar energy
counters are not temperatures of this page.

## Registry elements and why nothing is published

The registry defines `thermal.measurement.collector_temperature` in `unit.kelvin` (SI unit kelvin, degrees Celsius plus 273.15) on a solar collector, and `thermal.measurement.solar_return_temperature` in the same unit on a solar circuit.

The driver has no feed for GG=0x04, so no fact of either element is published.
Collector fluid identity, sensor location and the yield/return location are
**Unknown**. Collector and return are distinct elements on distinct subjects and
never share a key. Do not substitute air temperature, a DHW setpoint or an energy
field, and do not equate yield and return. Cylinder-to-DHW assignment also
requires independent topology evidence.

## Kept native

Both temperatures, the pump state, the pump hours, the current yield and the
solar configuration stay in the driver view. The driver retains the last
coherent solar snapshot while the FM5 acquisition is degraded, and withdraws the
structural data on a fresh coherent absence or a known non-interpretable
configuration. An empty solar object is not zero. A retained value does not
carry a per-field receipt time.

The driver reads solar instance II00 only; II01 is not qualified. The element
bounds are representation limits, and the earlier candidate domain -100..200 °C
is no native sensor range.

## Where a client reads it

The values are read from the driver namespace `ebusreg` with
`driver_members_list` and `driver_member_get`, under `query.solar`; the FM5
verdict is under `query.fm5_interpretation`. A client of the shared graph reads
no solar temperature from the driver. The tools are listed in the gateway's
[tool inventory](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/mcp-tool-inventory.md).

## Open points

- Public, correlated native replies for each family/profile and selector,
  byte order, unit, invalid-sentinel evidence, collector/return location and
  medium evidence, and qualified bounds are not published.
