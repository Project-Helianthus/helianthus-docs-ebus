# Vaillant B51A Heat-Pump Statistics and Live-Monitor Values

`PB=0xB5`, `SB=0x1A`.

## Status

`B51A` is a selector-heavy heat-pump family in john30 HMU TypeSpec files. It
contains energy/yield/COP statistics, live-monitor values, compressor runtime
statistics, and installer-level test-menu statistics. Response prefix bytes are
not fully explained.

> **Enrichment (2026-04-14):** This protocol was enriched from 11 known selectors
> (across 2 sub-groups, most with no register detail) to a comprehensive map of
> ~40 new registers across 4 sub-groups. Four critical corrections applied (pressure
> divisor, COP encoding, D1B type, IDX column). Sources: P4 (issue #335 live scan),
> P5 (OpenHAB eBUS IDX-aware live session), D3 (all-source merge), D11 (7-fork
> cross-validation).

Evidence labels:

- `PUBLIC_CONFIG`: public john30 `ebusd-configuration` repository.
- `INFERENCE`: falsifiable interpretation from the evidence above.
- `P4`: Live session, issue #335 author, IDX=0xFF scan (partial coverage).
- `P5`: Live session, IDX-aware scan, COP correction, 05FF34 lifecycle counters.
- `D3`: B51A Deep All-Source Merge (P1+P2+P4+P5).
- `D11`: Fork cross-validation (7 forks: burmistrzak, jonesPD, koen-lee, kolibrie-eric, djwmarcx, bumaas, xerion3800).

## Wire Shape

**Proven — configured register-table payload shape:** The two register-table
forms below use a four-byte request payload. `SUBGROUP` is one byte: `32` or
`34`, respectively. The `B5 1A` service bytes are outside this payload.

```text
Request payload (4 bytes):
  05 [IDX] [SUBGROUP] [REG]
```

Synthetic byte-expansion examples (shape only, not supported register mappings):

| IDX | SUBGROUP | REG | Request payload | Payload bytes |
|---|---|---|---|---|
| `4D` | `32` | `01` | `05 4D 32 01` | 4 |
| `15` | `34` | `02` | `05 15 34 02` | 4 |

No zero byte precedes the subgroup in either example. These expansions establish
no value codec or native device support; those remain **Unknown** for these
synthetic tuples. Per-register IDX choices, including contested choices, remain
as listed below. Partial forms, backup-heater forms, and candidate mirror and
diagnosis layouts remain separate; this four-byte shape does not normalize them.

> **CORRECTION (2026-04-14) — IDX byte is per-register, not fixed per sub-group.**
> The existing documentation presented sub-group requests as `05 FF 32 [REG]` with
> 0xFF implied universally. The IDX byte (second payload byte, immediately after `05`) varies by register.
> Using the wrong IDX returns no valid response. See Section "IDX Byte Pattern" below.

Known configured `@base(MF, 0x1a, ...)` forms include:

| Static suffix after `1a` | IDX | Context | Evidence | Falsification test |
|---|---|---|---|---|
| `05 [IDX] 32` | varies (0xFF, 0x4D, 0x15) | heat-pump daily/month/year yield/COP/consumption statistics + live data | + P4 + P5 | Query HMU devices and show selectors under `[IDX] 32` do not return energy/COP-style payloads. |
| `05 [IDX] 34` | varies (contested — see Q2) | compressor runtime/statistics group (lifecycle counters) | + P5 + D11/forks | Query HMU devices and show selectors under `[IDX] 34` are unsupported or map to unrelated fields. |
| `05 e5 34` | 0xE5 | passive alternate for compressor runtime/statistics group | | Capture matching firmware and show `e5 34` traffic is unrelated to the `ff 34` group. |
| `05 00 32` | 0x00 | live-monitor desired/current supply, current power, compressor utilization, air intake temp | | Enable live monitor and show selectors under `00 32` do not track live values. |
| `05 FF 33` | 0xFF | backup heater config (VWZIO) | P1 | Query VWZIO and show `FF 33` does not return backup heater data. |
| `04 05` | -- | compressor modulation live monitor | P1 | Query HMU and show `04 05` does not return compressor modulation data. |
| `05` | -- | installer statistics with selector-defined subgroups | | Query installer-level stats on isolated hardware and show selector identity is not prefix-tuple dependent. |

## Observed replies

Observed on HMU.

### Value replies and class bytes

A register read `05 [IDX] [SUBGROUP] [REG]` is answered with
`[IDX] 08 [class] [value]`. A value that is not available is answered with
`[IDX] 01` (`NN=2`).

| Class byte | Kind of value |
|---|---|
| `27` | hours |
| `28` | counts |
| `19` | COP |
| `26` | kWh |
| `35` | kW |
| `3E` | temperature |
| `2C` | pressure |
| `38` | utilization |
| `0E` | flow |

The divisors 64 for pressure, 10 for COP and 16 for utilization are confirmed.
Both IDX sets of the [page `34` counters](#sub-group-05xx34--lifecycle-counters)
are answered.

### Operation `04`: available registers

The request is `04 [sequence] [page]`. The reply has `NN=14`: the sequence byte
and 13 bytes. This is the candidate
[diagnostic-level configuration query](#candidate-mirror-and-diagnosis-layouts).
Bit n, counted from the lowest bit of the first byte, says whether register n
of that page is available. These bytes are a table of available registers, not
commissioned parameters.

| Page | 13 reply bytes after the sequence byte |
|---|---|
| `32` | `07 C0 CF C0 7B 3C 00 B0 1B 20 00 00 00` |
| `33` | `00 00 C0 8B 02 00 00 00 00 00 00 00 00` |
| `34` | `CF 20 00 C0 02 21 01 00 18 00 06 18 00` |
| `35` | `00 00 00 00 00 01 00 90 01 00 00 10 00` |
| `36` and all other pages | all `00` |

Check against the register tables: page `32` has 31 bits set, and 30 of them
are registers documented on this page; the other is `3F`. `27` and `3E` are not
set and were answered "not available". `22` is documented and not set; no reply
to it is stated here. Page `34` does not set `5E` and `5F`, which were also
answered "not available".

The community spellings `04` and `04 05` name this operation; in `04 05` the
byte `05` is in the sequence position and a page byte follows. The table does
not depend on the operating state, which explains a constant reply.

## IDX Byte Pattern (CRITICAL for Implementation)

The IDX byte is the second byte in the B51A request frame (`05 [IDX] [SUBGROUP] [REG]`).
It is **per-register, not fixed per sub-group**. Using IDX=0xFF for registers that
require a different IDX value will return no valid response or an error.

Known IDX values for sub-group 05xx32:

| IDX | Scope | Registers |
|-----|-------|-----------|
| 0xFF | Most live data + hour counters | 0x00, 0x20, 0x22, 0x23, 0x24, 0x27, 0x3C, 0x3D, 0x3E, 0x40, 0x41, 0x43, 0x44 |
| 0x4D | Energy/COP statistics | 0x0E, 0x0F, 0x10, 0x11, 0x12, 0x13, 0x16, 0x17, 0x21, 0x2A, 0x2B, 0x2C, 0x2D, 0x4D |
| 0x15 | Compressor utilization | 0x25 |
| 0x00 | Live-monitor group (existing doc) | 0x1F, 0x20, 0x26 |

Evidence: P4's IDX=0xFF-only scan missed all 0x4D-IDX and 0x15-IDX registers. P5
confirmed correct IDX values by iteration.

Falsifiable: Query `B51A 05 FF 32 0F` (IDX=0xFF for CopHcMonth). HMU returns no
valid response. Then query `B51A 05 4D 32 0F` (IDX=0x4D). HMU must return a valid
word decodable as COP 1.0-6.0 (raw / 10).

## Corrections Log (2026-04-14 Enrichment)

### Correction 1 — Pressure divisor = 64, not 16 (registers 0x3D, 0x3E)

**Was:** D2C inherent divisor of 16 implied (raw / 16 = bar).
**Now:** Effective divisor = **64** (D2C inherent /16 x additional CSV field /4 = `D2C,4`).
Formula: `raw_wire_value / 64 = physical bar`.
**Affected:** `B51A 05 FF 32 3D` (FlowPressure), `B51A 05 FF 32 3E` (SourcePressure).
**Evidence:** D3 Correction 1. P4 (issue #335); ebusd CSV definition `D2C,4`.
**Falsifiable:** Query 0x3D during pump operation. Divide raw D2C by 64; result must
be 1.5-3.5 bar. Dividing by 16 yields 4x too high.

### Correction 2 — COP encoding: raw / 10 = physical COP (registers 0x0F, 0x11, 0x13, 0x17)

**Was:** COP treated as dimensionless factor 1.0 (raw = COP value).
**Now:** `raw_wire_value / 10 = physical COP`. Example: raw=35 means COP 3.5.
**Affected (HIGH — live-validated):** 0x0F `CopHcMonth`, 0x11 `CopHc`, 0x13
`CopHwcMonth`, 0x17 `CopHwc`.
**Affected (MEDIUM — analogy, not independently confirmed):** 0x2B `CopCoolingMonth`,
0x2D `CopCooling` — /10 assumed by analogy with heating COP.
**Evidence:** D3 Correction 2. P5 live-corrected after COP=32 observed where 3.2
expected. Cross-confirmed by P4.
**Falsifiable:** Query `B51A 05 4D 32 11` (CopHc). Raw word must be 20-60 (i.e.,
COP 2.0-6.0). Raw > 99 without /10 is definitive bug indicator.

### Correction 3 — CurrentYieldPower / CurrentConsumedPower type = D1B (registers 0x23, 0x24)

**Was:** Type `UIN` (unsigned 16-bit integer) with /10 scale.
**Now:** Type `D1B` (signed 8-bit, also `data1b`) with /10 scale (kW). During defrost
cycles, compressor reversal causes negative yield power — appears correctly as small
negative with D1B, but as large positive spike (~25 kW) if misread as UIN.
**Affected:** 0x23 `CurrentYieldPower`, 0x24 `CurrentConsumedPower`.
**Evidence:** D3 Correction 3. P4+P5 use `data1b`. P4 notes defrost-cycle sign
artifacts vanish once corrected.
**Falsifiable:** During defrost, query 0x23. D1B: value <= 0. UIN: same byte decodes > 200.

**Secondary IDX note:** Existing doc places these at `00 32 23`/`00 32 24` (IDX=0x00).
Enrichment places them at IDX=0xFF. Both may work (firmware-variant) or one may be
wrong. Live probe of both `05 00 32 23` and `05 FF 32 23` is required.

### Correction 4 — IDX column missing from all register tables

**Was:** No IDX column; `05 FF 32 [REG]` with 0xFF implied universally.
**Now:** IDX is per-register. See "IDX Byte Pattern" section above.
**Impact:** Using IDX=0xFF for registers requiring 0x4D or 0x15 returns no valid
response. This caused P4's scan to miss all energy/COP registers entirely.

## Known Selectors

### Sub-Group 05xx32 — Live Data + Energy Statistics

Request payload (4 bytes): `05 [IDX] 32 [REG]`

> **Naming note:** Canonical naming uses `dhw_*` (snake_case). ebusd
> source naming uses `Hwc*` (camelCase). Both refer to domestic hot water.

| REG | IDX | `snake_case` name | ebusd `camelCase` | Type | Div | Unit | Confidence | Evidence | Falsifiable claim |
|-----|-----|-------------------|-------------------|------|-----|------|------------|----------|-------------------|
| 0x00 | 0xFF | `yield_hc_day` | `YieldHcDay` | energy(4) | 1 | kWh | HIGH | + P4 | Query at day-end; must match controller daily heating yield. |
| 0x01 | 0xFF | `yield_cooling_day` | `YieldCoolingDay` | energy(4) | 1 | kWh | LOW | D11/burmistrzak (B524 `020002 0001`) | Query during active cooling; non-zero. Zero in heating-only season. |
| 0x02 | 0xFF | `yield_hwc_day` | `YieldHwcDay` | energy(4) | 1 | kWh | LOW | D11/burmistrzak (B524 `020002 0002`) | Query during active DHW production; must increment over 24h. |
| 0x0E | **0x4D** | `yield_hc_month` | `YieldHcMonth` | word | /10 | kWh | HIGH | P4+P5+doc | Must match monthly heating energy on controller / 10. |
| 0x0F | **0x4D** | `cop_hc_month` | `CopHcMonth` | word | **/10** | ratio | HIGH | P4+P5 (corrected) | Raw / 10 must be 1.0-6.0. **CORRECTION 2 applied.** |
| 0x10 | **0x4D** | `yield_hc` | `YieldHc` | energy | 1 | kWh | HIGH | P4+P5 | Monotonically increasing lifetime counter; must be >= YieldHcMonth. |
| 0x11 | **0x4D** | `cop_hc` | `CopHc` | word | **/10** | ratio | HIGH | P4+P5 (corrected) | COP range 1.0-6.0. **CORRECTION 2 applied.** |
| 0x12 | **0x4D** | `yield_hwc_month` | `YieldHwcMonth` | energy | /10 | kWh | HIGH | P4+P5 | Must match monthly DHW yield / 10. |
| 0x13 | **0x4D** | `cop_hwc_month` | `CopHwcMonth` | word | **/10** | ratio | HIGH | P4+P5 (corrected) | COP range 1.0-4.0 for DHW typical. **CORRECTION 2 applied.** |
| 0x16 | **0x4D** | `yield_hwc` | `YieldHwc` | energy | 1 | kWh | HIGH | P4+P5 | Lifetime DHW yield; monotonically increasing. |
| 0x17 | **0x4D** | `cop_hwc` | `CopHwc` | word | **/10** | ratio | HIGH | P4+P5 (corrected) | COP range 1.0-4.0. **CORRECTION 2 applied.** |
| 0x1E | 0xFF | `compressor_blocktime` | `CompressorBlocktime` | word | ? | ? | LOW | D11/burmistrzak (B524 `020002 001E`) | Non-zero during defrost lockout; zero during normal operation. |
| 0x1F | 0x00 | `live_monitor_desired_supply_temp` | `LiveMonitorDesiredSupplyTemp` | temperature | -- | C | confirmed | | Must track desired supply temperature in live-monitor. |
| 0x20 | 0xFF | `flow_temp` | `FlowTemp` | D2C | /16 | C | MEDIUM | P4 | Must match flow temp sensor +/-0.5C. |
| 0x20 | 0x00 | `live_monitor_current_supply_temp` | `LiveMonitorCurrentSupplyTemp` | temperature | -- | C | confirmed | | Must track current supply temperature in live-monitor. |
| 0x21 | **0x4D** | `energy_integral` | `EnergyIntegral` | int16 | 1 | min | MEDIUM | P4+P5 | Sign-aware; negative during defrost. |
| 0x22 | 0xFF | `source_temp_input` | `SourceTempInput` | D2C | /16 | C | HIGH | P4+doc(live) | Must match outdoor/source temperature sensor +/-1C. |
| 0x23 | 0xFF | `current_yield_power` | `CurrentYieldPower` | **D1B** | /10 | kW | HIGH | P4+P5+doc (type corrected) | **CORRECTION 3 applied.** See Correction 3 falsifiable claim. |
| 0x24 | 0xFF | `current_consumed_power` | `CurrentConsumedPower` | **D1B** | /10 | kW | HIGH | P4+P5+doc (type corrected) | **CORRECTION 3 applied.** Must be >= 0 during normal operation. |
| 0x25 | **0x15** | `current_compressor_util` | `CurrentCompressorUtil` | D2C | /16 | % | HIGH | P4+P5+doc | Must be 0 when compressor off; 20-100% during active heating. |
| 0x26 | 0x00 | `live_monitor_air_intake_temp` | `LiveMonitorAirIntakeTemp` | temperature | -- | C | confirmed | | Must track air intake temperature in live-monitor. |
| 0x27 | 0xFF | `source_temp_output` | `SourceTempOutput` | D2C | /16 | C | HIGH | P4+doc(live) | Air-source: equals SourceTempInput. Brine: lower due to heat extraction. |
| 0x2A | **0x4D** | `yield_cooling_month` | `YieldCoolingMonth` | word | /10 | kWh | LOW | D11/burmistrzak (B524 `020002 002A`) | Non-zero only in cooling season. |
| 0x2B | **0x4D** | `cop_cooling_month` | `CopCoolingMonth` | word | /10 | ratio | MEDIUM | D11/burmistrzak (B524 `020002 002B`) | COP range 2.0-8.0. /10 factor assumed by analogy — see Q6. |
| 0x2C | **0x4D** | `yield_cooling` | `YieldCooling` | energy | 1 | kWh | LOW | D11/burmistrzak (B524 `020002 002C`) | Lifetime cooling yield; zero on heating-only systems. |
| 0x2D | **0x4D** | `cop_cooling` | `CopCooling` | word | /10 | ratio | MEDIUM | D11/burmistrzak (B524 `020002 002D`) | Lifetime cooling COP. /10 assumed — see Q6. |
| 0x3C | 0xFF | `water_throughput` | `WaterThroughput` | EXP/word | ? | l/h | LOW | D11/burmistrzak (B524 `020002 003C`) | Must correlate with pump speed. |
| 0x3D | 0xFF | `flow_pressure` | `FlowPressure` | D2C | **/64** | bar | HIGH | P4 (corrected) | **CORRECTION 1 applied.** Divide raw D2C by 64; 1.5-3.5 bar range. |
| 0x3E | 0xFF | `source_pressure` | `SourcePressure` | D2C | **/64** | bar | HIGH | P4 (corrected) | **CORRECTION 1 applied.** Same pressure divisor check as 0x3D. |
| 0x40 | 0xFF | `hours` | `Hours` | energy | 1 | h | HIGH | P4+P5 | Monotonically increasing; see Q1 (possible alias for CompressorHours). |
| 0x41 | 0xFF | `hours_hc` | `HoursHc` | energy | 1 | h | HIGH | P4+P5 | Hours of active heating; <= 0x40. |
| 0x43 | 0xFF | `hours_cool` | `HoursCool` | energy | 1 | h | MEDIUM | P4 | Hours of active cooling; zero on heating-only hardware. |
| 0x44 | 0xFF | `hours_hwc` | `HoursHwc` | energy | 1 | h | HIGH | P4+P5 | Hours of DHW production; <= 0x40. |
| 0x4D | **0x4D** | `total_energy_usage` | `TotalEnergyUsage` | word | ? | kWh? | LOW | D11/burmistrzak (B524 `020002 004D`) | If available: must be sum of heating + DHW + cooling energy. See Q7. |

> **Note:** Unnamed `ch_*` placeholders from P4 scan (0x01-0x07, 0x18, 0x3F,
> 0x46-0x63) are scan artifacts with no semantic claim. They remain in RE working
> notes only and are excluded from the production register map.

### Sub-Group 05xx34 — Lifecycle Counters

Request payload (4 bytes): `05 [IDX] 34 [REG]`

> **IDX bytes differ between the D3/P5 and fork sources.** Both sets are listed
> below, and both are answered on HMU (see [Observed replies](#observed-replies));
> "IDX CONTESTED" in the table marks that the sources differ.

| REG | `snake_case` name | ebusd `camelCase` | Type | Unit | D3/P5 IDX | Fork IDX | Fork sources | Confidence | Falsifiable claim |
|-----|-------------------|-------------------|------|------|-----------|----------|--------------|------------|-------------------|
| 0x00 | `compressor_hours` | `CompressorHours` | word | h | **0x68** | **0xB4** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | One IDX will return word matching B509 `540200 C2` CompressorHours. |
| 0x01 | `compressor_starts` | `CompressorStarts` | word | count | **0xA1** | **0xB4** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must increment by 1 per compressor start cycle. |
| 0x02 | `building_pump_hours` | `BuildingPumpHours` | word | h | **0x38** | **0xB4** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must be <= CompressorHours. |
| 0x03 | `building_pump_starts` | `BuildingPumpStarts` | word | count | **0x9D** | **0xB4** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must be >= CompressorStarts. |
| 0x04 | `stat5` | `Stat5` | UIN | ? | (absent) | **0xB4** | bumaas only | LOW | Unknown counter; may be pump or heater related. |
| 0x06 | `four_way_valve_hours` | `FourWayValveHours` | word | h | **0xD8** | **0x07** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must increment only during 4-way valve active (cooling/defrost). |
| 0x07 | `four_way_valve_switches` | `FourWayValveSwitches` | word | count | **0xD8** | **0x36** | koen-lee, bumaas | MEDIUM (D3 IDX shared with 0x06); IDX CONTESTED | Must increment per defrost cycle. |
| 0x0D | `eev_steps` | `EEVSteps` | word | steps | **0x02** | **0xE4** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Cumulative step counter; must be non-zero on any running HP. |
| 0x51 | `hours_fan1` | `HoursFan1` | word | h | **0xB1** | **0x3C** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must be <= total hours; parallel to B509 `540200 D7`. |
| 0x52 | `starts_fan1` | `StartsFan1` | word | count | **0x03** | **0xD6** | koen-lee, bumaas | HIGH (name+reg); IDX CONTESTED | Must increment per fan start event. |
| 0x5E | `hours_fan2` | `HoursFan2` | word | h | **0xC1** | (no fork data) | D3/P5 only | HIGH (D3 only) | Non-zero on dual-fan HP variants; parallel to B509 `540200 D9`. |
| 0x5F | `starts_fan2` | `StartsFan2` | word | count | **0x01** | (no fork data) | D3/P5 only | HIGH (D3 only) | Must increment per Fan2 start; zero on single-fan models. |

IDX discrepancy hypothesis: May reflect different HMU firmware variants or a protocol
revision. Both D3/P5 (per-register unique IDX) and fork (IDX=0xB4 for REG 0x00-0x03)
values may be correct for their respective firmware.

Resolution procedure: For each register, send two requests (one D3 IDX, one fork IDX).
Valid response = non-zero, non-error, plausible for counter type. B509 parallel path
(`B509 54 02 00 [REG]`) is IDX-free and recommended for verification.

### Sub-Group 05FF33 — Backup Heater Config (Stub)

Frame format: Read = `B51A 05 FF 33`, Write = `B51A 06 FF 33`

**Device scope:** VWZIO (0x76). D11 (xerion3800) extends this to VWZ (0x76) as well.

**Known register:** `heizstab_power_limit` / `HeizstabPowerLimit` — backup heater
power limit. Register offset, type, IDX, and range all TBD. P1 source only.

**Write capability:** `06 FF 33` write path confirmed (P1). Extreme caution — writes
the backup heater power ceiling. No write format decoding available.

**Confidence:** LOW. Single source (P1), no fork confirmation.

### Sub-Group 0405 — Compressor Modulation Live Monitor (Stub)

Frame format: `B51A 04 05 [??]`

This form is [operation `04`](#operation-04-available-registers): its reply
lists available registers and does not carry compressor modulation data as the
configuration label suggests.

**Device scope:** HMU (0x08) only. P1 source.

**Context:** Distinct from `B51A 04` single-byte selector. The `04 05` sub-command
suggests a two-byte selector for compressor modulation data.

**D11 addition:** `B51A 04 *r` (single-byte selector 0x04, no sub-group byte) is
independently confirmed by jonesPD and xerion3800 on HMU. The forks leave the
content undecoded (`:IGN:*`).

**Content:** the available-register table of
[operation `04`](#operation-04-available-registers).

## Candidate mirror and diagnosis layouts

The candidate layouts of B51A cover the ops `B5 1A 00` to `B5 1A 08`, for a
parameter mirror and its diagnosis; none of them has been confirmed on the wire.
Every request of this candidate layout is `B5 1A <OP> <sequence u8 @3>` and the sequence of the reply is
its own field (candidate, unconfirmed on the wire). Offsets count from the first
byte of the service prefix (PB, SB and the op byte): offset 0 = `B5`, 1 = `1A`,
2 = op byte. A target response on the bus carries no such prefix (eBUS framing:
`NN`, data, CRC); how the candidate response offsets map onto the bytes of a bus
response is unconfirmed on the wire.

| Op | Candidate meaning |
|---|---|
| `00` | application-interface reset request; the reply carries acknowledge flags @4 (bit 0: reset denied) |
| `01` | device-specific-number (DSN) validation request; fields flags @4, DSN `u16` LE @5, start `u16` LE @7, offset `u8` @9, mirror CRC `u16` LE @10, whose direction (request or reply) is not established |
| `02` | read parameter request |
| `03` | write parameter request |
| `04` | diagnostic-level configuration query (enable flags in a 13-byte static field) |
| `05` | diagnostic point configuration query |
| `06` | diagnostic value save request |
| `07` | parameter mirror state query |
| `08` | parameter mirror configuration query |

The algorithm and coverage of the mirror CRC are unknown.

The configured `05 [IDX] [SUBGROUP] [REG]` form above uses op `05`, which a
candidate layout gives as the diagnostic point configuration query; its byte
after the op is the per-register IDX byte (`FF`, `4D`, `15` and others), whereas
the candidate layout gives that byte as a sequence number. Whether they are the
same byte is unresolved.

The backup-heater write `B51A 06 FF 33` (sub-group `05FF33` above) uses op `06`,
which the candidate layout gives as the diagnostic value save request; its byte
after the op is `FF`, which the candidate layout gives as a sequence number.
Whether the backup-heater write and the candidate op `06` are the same layout or
competing meanings is unresolved; the backup-heater form is kept as documented
above.

The `B51A 04` and `B51A 04 05 [??]` spellings of the sub-group section above
name op `04` (diagnostic-level configuration query), whose request carries a
sequence byte and a page byte; see
[Operation `04`](#operation-04-available-registers).

No op on this page is documented as safe to send; a state-changing op needs a separately established safety procedure and target qualification, and an ACK does not show the resulting device state.

## Profiles

No op of this service is known to be available only on PeBUS (candidate);
whether the service is available under the PeBUS profile is not established (see
[EBUS and PeBUS protocol profiles](ebus-vaillant.md#ebus-and-pebus-protocol-profiles)).

## Open questions

- **Q1.** Whether the `hours` register (`0x40`) is an alias of `compressor_hours`
  is unresolved.
- **Q2.** Both IDX sets of the `05xx34` lifecycle counters are answered. What the
  IDX byte selects, and whether other values are answered too, is not
  established.
- **Q3.** The IDX of `current_yield_power` and `current_consumed_power` is both
  `0x00` and `0xFF` in different candidate readings; whether both work or one is
  wrong is unresolved.
- **Q4.** The candidate mirror and diagnosis ops (`00`..`08`) are known only as
  candidate layouts, apart from op `04` and the configured selectors on this
  page; whether any device implements the others is not established, and the
  mirror CRC algorithm and coverage are not established.
- **Q5.** The relation between the candidate sequence byte and the observed IDX
  byte is unresolved.
- **Q6.** The cooling COP registers (`0x2B`, `0x2D`) assume the same divisor of 10
  as the heating COP registers by analogy; this is not independently confirmed.
- **Q7.** The semantics and unit of `total_energy_usage` (`0x4D`) are unresolved.
- **Q8.** Apart from the op `04` reply, how the candidate response offsets map
  onto the data bytes of a bus response is unconfirmed on the wire.
- **Q10.** Whether the backup-heater write `B51A 06 FF 33` and the candidate op
  `06` (diagnostic value save request with a sequence byte) are the same layout
  or competing meanings is unresolved.

## Local Captures

No publishable capture is included in this reference.

## References

### Primary sources (live sessions)

- **P4**: Live session, issue #335 author — IDX=0xFF scan, pressure/COP corrections.
- **P5**: OpenHAB eBUS binding community thread — IDX-aware scan, COP correction,
  05FF34 lifecycle counters.

### Fork sources (D11 cross-validation)

- **F-burmistrzak**: HW5103 TypeSpec; cooling-season registers; B524-B51A structural path.
- **F-koen-lee**: 05FF34 lifecycle counters with contested IDX values.
- **F-bumaas**: Same as koen-lee; adds stat5 (REG=0x04).
- **F-jonesPD**: B51A 04 selector on HMU; VWZIO stub.
- **F-xerion3800**: VWZ B51A scope; yield3f40.inc.
- **F-kolibrie-eric**: 05FF32 sub-group header confirmation.
- **F-djwmarcx**: 05FF33 sub-group header confirmation.

### Derived sources

- **D3**: B51A Deep All-Source Merge (P1+P2+P4+P5).
- **D11**: Fork B509/B51A Cross-Validation (7 forks).

### TypeSpec

- Public TypeSpec: [08.hmu.tsp](https://github.com/john30/ebusd-configuration/blob/23a460b8fe1cc6e7a7e6d549190573ccfcfc450f/src/vaillant/08.hmu.tsp)
- Public TypeSpec: [08.hmu.HW5103.tsp](https://github.com/john30/ebusd-configuration/blob/23a460b8fe1cc6e7a7e6d549190573ccfcfc450f/src/vaillant/08.hmu.HW5103.tsp)
