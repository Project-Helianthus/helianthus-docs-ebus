# Bounded transport and semantic Prometheus coverage

This is the deployment contract for the remaining baud-observation and
Thermal/HVAC and Infrastructure exports, and for the
[native point export](#native-point-coverage). **Target** names below reserve a
bounded projection; they do not claim an implemented collector, qualified
binding, live measurement, or release acceptance. Existing transport names
remain compatible. Nothing here changes MCP namespaces or GraphQL contracts;
all MCP namespaces remain pre-stable.

## Source owners and evidence boundary

The gateway owns collection, lifecycle and Prometheus exposition. Its
[bus observability store][bus-owner] owns the implemented transport names in
the coverage table. SemReg owns the [Thermal/HVAC][thermal-owner] and
[Infrastructure][infrastructure-owner] definitions, canonical units and
validation. A pack definition is neither a native acquisition seam nor an
exporter. Branch links identify source owners, not immutable acceptance
evidence; revalidate the exact deployment candidate before enabling rules.

For eBUS facts, start with the public [native B524 contract][native-b524],
then the [semantic mapping][thermal-map] and its
[typed candidate index][thermal-fixture]. Preserve the native
`(opcode, group, instance, register)` identity in provenance, outside the
labels of the semantic series. Never substitute OP02 and OP06 or infer writes from reads. For other
protocols, their corresponding public native documentation and admitted
source owner must establish the mapping first; this page defines no native
Modbus or eeBUS behavior. A documented native CAN point is eligible under the
same acquisition, qualification and SI rules.

Evidence conclusions remain `Proven`, `Hypothesis` or `Unknown`, separately
from qualification, freshness and export implementation. The thermal map covers
the rows the controller (or boiler) rule declares for the families the register
matrix lists. The qualification is declared per family from the documentation
pages ([controller qualification][qualification]), with the hardware test level
recorded beside it, and it does not establish Prometheus output. The two exact
candidate rows are not live series.
An exact mapping disposition does not mean a qualified device.

## Bounded label and admission contract

The structured domains below apply to the semantic value rows and availability
series. `domain_field_table` selects exactly the pack fields under the matching
domain heading in the semantic tables; it does not form a cross product.

| Series group | Label | Allowed domain |
| --- | --- | --- |
| `semantic_values` | `slot` | `0..15` |
| `helianthus_semantic_field_available` | `slot` | `0..15` |
| `helianthus_semantic_field_available` | `domain` | `thermal, infrastructure` |
| `helianthus_semantic_field_available` | `field` | `domain_field_table` |

- The new baud series have no exporter labels: one observation source per
  gateway collector. Never choose one of several physical buses implicitly;
  ambiguous source selection makes observation unavailable.
- Every semantic slot series has `slot`. A quantity with a unit also has the
  constant label `unit`, with the value in the [semantic tables](#semantic-coverage-and-units):
  a name has one unit and carries no unit itself. A state or a ratio has no
  `unit` label, and a ratio keeps the `_ratio` name ending.
- The fixed set `0` through `15`, at most 16 concrete resource/fact/dimension
  tuples in each domain, is the capacity bound of this contract. The gateway
  does not enforce it: it rejects only a negative slot, and a slot that it
  [assigns](#slot-assignment-by-the-running-gateway) has no upper bound.
- A slot series is identified by its domain, resource, fact definition and
  dimension values. Asset, source, source epoch, native binding, driver
  generation and service instance are provenance recorded at assignment, not
  identity: a change of one of them keeps the slot. Because the source is not
  identity, a slot series does not separate the history of two sources of one
  resource. Slots are local bounded selections, never raw identifiers, hashes,
  fingerprints or encoded locators.
- `helianthus_semantic_field_available` additionally has `domain` from
  `thermal`, `infrastructure` and `field` from exactly the corresponding
  field column below. Only configured tuples exist. The configured-slot example
  in this section is the legacy selection, whose slot validation accepts 0
  through 15 per domain. For exactly that legacy selection, each of the 33
  fields has at most 16 value and 16 availability series: an upper estimate of
  1,056 semantic series per scrape target for the exporter label set, without a
  domain/field cross product. The legacy deployment example is
  `T × 1,056`, where `T` counts distinct retained target-label combinations,
  including `job`, `instance` and any other relabeled target labels. Multiple
  collectors and changes to those combinations multiply that example; capacity
  acceptance must bound `T` over the retention period. The composed scrape takes
  every resource of the served cut. This arithmetic is a static check of the
  legacy roster and example. It does not apply to admission or to the semantic
  or native scrape. The baud target budget reserves two per target; only availability is emitted. Existing bus series retain their own bounded
  source-owner budgets.
- In semantic series, do not export raw asset IDs, addresses, locators, request bytes, serials,
  network endpoints, contributor identities, capture times or fingerprints
  as labels. Do not turn arbitrary pack dimension text into labels. Internal
  provenance retains the exact source binding and dimensions separately.
  A slot must not silently aggregate different sources or dimensions.
- Scrape configuration must use bounded, non-identifying target labels too;
  replace an endpoint-valued `instance` before ingestion. Alert annotations
  must not copy native payloads or private identifiers.
- Overflow, ambiguous selection, unknown symbols, invalid units or conflicting
  contributions fail closed for the affected selection. Retain valid siblings
  and their last-known-good provenance; do not evict them to admit new series.

### Slot assignment by the running gateway

This part describes the [assignment step][slot-cut], the
[slot numbering][slot-assign] and the [slot store][slot-file] of the gateway.

**Which devices take part.** Every asset that the driver host serves takes
part, whichever driver publishes it, without a configured asset list or a
switch. A fact gets a slot when all of the following hold:

- its asset has a current source, only public or metadata-only evidence, and
  can be evaluated;
- it is one of the thermal or infrastructure fields of the
  [semantic tables](#semantic-coverage-and-units);
- it has one text qualifier, which names its resource, and that resource is
  current where the publication lists resources;
- one of its candidates has a current binding, a source epoch, a driver
  generation and a service of the pack of its domain.

Freshness and qualification of the value are not conditions of the assignment:
an assigned field without an admitted value has availability `0`.

**When a slot is assigned.** The gateway compares the assignments with the
complete cut of the driver host when it starts, after every accepted
publication event and at least every 5 seconds. A new tuple takes the lowest
number that no assignment of its domain has, retired ones included. Each tuple
has its own slot, so two fields of one resource can have different numbers, and
the two domains number independently. A scrape never assigns or retires a slot.

**Where it is kept.** The store is in the directory of the runtime state file
of the gateway. The gateway creates an absent store, reopens a present one and
holds its lock until shutdown. An assignment is persisted before a scrape reads
it. Without an open driver host there is no store and no slot series. A store
that is corrupt or cannot be read, and a failed assignment step, a failed write
included, withhold every slot series, availability included, until a restart
that opens the store.

**What happens at a restart.** The stored assignments are validated again and
a scrape uses them at once, so a series keeps its slot number. A stored
assignment whose resource the process has not read yet is kept, unless the cut
lists that resource as not current. A removed store is not detected, because an
empty one is created and the numbers are assigned anew: restore the store to
keep the slot series of a target, and keep one store for each scrape target
`{job, instance}`.

**When a slot is retired.** A slot is retired when the cut lists its resource
as not current, or when a resource that the process has read is no longer in
the cut. A fact that is missing, or has lost its binding or service, while its
resource is current keeps its slot, and its value is withheld. A cut that
cannot be read completely changes no slot, in either direction: an asset is
omitted because it has no current source or its publication is withheld, or the
host marks the cut partial. While this lasts, new resources get no slot either.
The one exception is an omitted asset that the process has never read and that
holds no slot; it does not stop the assignment of the others.

**A number is never given to another resource.** A retired slot stays in the
store. Its availability series stays at `0` and it has no value sample. The
number is not reused, and the retired tuple itself is not assigned again: a
resource that returns under the same identity after retirement gets no new
value series for that field. Another resource is a new identity and takes a
never-used number.

## Missing values, lifecycle and resets

For every semantic target numeric/status field, emit a value only from the current,
admitted, qualified, valid and fresh source record, using the same semantic
revision and evaluation as the public projection. A scrape serves values that
were read before it and never starts a read on a bus. Do not read native devices
from a scrape, reconstruct from UI labels, or use raw MCP as a fallback.
Preserve eBUS MCP compatibility and GraphQL parity: unavailable public facts
cannot become current semantic measurements.

For a semantic field, unknown, unsupported, withheld, stale, withdrawn, conflicting or invalid
values have **no value sample**. The availability gauge is `0` for such a
configured field and `1` only when its value is exportable. An unconfigured
field has neither series. Zero availability describes a known export state,
never a zero measurement. No `or vector(0)`, zero fill, carried-forward
measurement, or fabricated CAN sample is allowed. Historical samples remain
historical; dashboards and alerts must join availability to suppress old
samples during Prometheus lookback. Retained last-known-good records keep
their original receipt and explicit non-current state outside these gauges;
reevaluation cannot refresh acquisition time. Partial updates preserve valid
sibling fields.

All target value and availability series are gauges, including cumulative
energy readings. They have no exporter reset-to-zero operation. At startup,
reconnect, source replacement or freshness/clock discontinuity, availability
is `0` until revalidated; omit the value. A changed source reading can move a
gauge in either direction. Do not compute `rate` on energy gauges or infer
consumption across meter replacement/reset. Energy totals remain native
readings, with kWh converted to joules by multiplying by 3,600,000.

Existing transport counters reset on recreation of their owning in-memory
store/process. Reconnection does not mean a new counter epoch; use
`rate`/`increase`, never subtract unrelated absolute totals. Busy-time
availability may disappear during warmup while retained counters survive.
Connectivity is a state gauge, so a known disconnected state is legitimately
`0`; it is not a measurement of traffic or baud.

## Transport coverage

`Proven` below applies only to the cited bus-store implementation observation,
not native wire behavior or deployment acceptance. `Unknown` marks targets
without qualified timing or acquisition evidence.

| Series | Type / unit | Labels | Owner, missing behavior and coverage | Status |
|---|---|---|---|---|
| `ebus_passive_tap_connected` | gauge / boolean | none | Bus store; implemented in inspected source, known connection state 0/1; exact-candidate revalidation required | `Proven` |
| `ebus_bus_busy_seconds_total` | counter / seconds | none | Bus store; implemented, emitted only when passive state is available and timing is available; revalidate candidate | `Proven` |
| `ebus_bus_busy_ratio` | gauge / ratio 0..1 | `window`: `1m`, `5m`, `15m`, `1h` | Bus store; implemented with the same availability condition; recomputed rolling window, not a baud estimate; revalidate candidate | `Proven` |
| `ebus_passive_tap_reconnect_attempts_total` | counter / attempts | none | Bus store; implemented, cumulative connection attempts; revalidate candidate | `Proven` |
| `ebus_passive_tap_reconnect_successes_total` | counter / connections | none | Bus store; implemented, cumulative successful connections; revalidate candidate | `Proven` |
| `ebus_passive_tap_reconnect_failures_total` | counter / failures | none | Bus store; implemented, cumulative failed connections; revalidate candidate | `Proven` |
| `ebus_baud_observed_symbols_per_second` | gauge / physical symbols per second | none | **Target**, gateway transport timing owner; absent until a qualified native timing observation exists | `Unknown` |
| `ebus_baud_observation_available` | gauge / boolean | none | **Target**, same owner; 0 when configured but no valid observation, 1 with current observation; absent if collector not implemented/configured | `Unknown` |
| CAN transport or semantic measurements | unavailable | none admitted | **Pending CAN acquisition**; no native acquisition seam established by this contract, no reserved fake value series | `Unknown` |

The baud target measures physical signaling intervals over a completed,
source-owner-validated observation window, with window validity, expiry and
timing uncertainty retained in provenance. Configured baud, retained frame
byte rate, idle time and TCP arrival spacing cannot supply it. The transport
owner must establish a qualified timing seam and its window/expiry policy
before implementation acceptance. The latest valid completed estimate is a
gauge, not a running counter; after expiry or reconnection omit it and mark
availability 0. No numerical default baud is a measurement. These target
names remain unimplemented in the inspected bus store.

## Semantic coverage and units

Every row below is **Target / exact-candidate revalidation required**, owned
by the named SemReg pack for meaning and the gateway for export. Renderer support is Proven for the names in the emitted table below; qualification remains separate. The field identifiers are a closed allowlist, not
free-form labels. All rows use the gauge lifecycle and `slot` bound above.
Label `unit` is the value of the constant label `unit` on the series; `none`
means the series has no such label. Formerly is documentary and holds the name
that carried the unit, or `none`: the gateway serves no alias and no second
series under a former name, and the history of an installation is carried over
by hand.

### Thermal/HVAC

| Pack field | Target series | Label `unit` | Unit / conversion | Formerly |
|---|---|---|---|---|
| `thermal.action.state` | `helianthus_thermal_action_state` | `none` | enum: idle=0, heating=1, cooling=2, dhw=3, ventilating=4 | `none` |
| `thermal.demand.level` | `helianthus_thermal_demand_ratio` | `none` | ratio; percent / 100 | `none` |
| `thermal.measurement.air_temperature` | `helianthus_thermal_air_temperature` | `kelvin` | Kelvin; identity | `none` |
| `thermal.measurement.circuit_flow_temperature` | `helianthus_thermal_circuit_flow_temperature` | `kelvin` | Kelvin; identity | `helianthus_thermal_circuit_flow_temperature_kelvin` |
| `thermal.measurement.dhw_temperature` | `helianthus_thermal_dhw_temperature` | `kelvin` | Kelvin; identity | `helianthus_thermal_dhw_temperature_kelvin` |
| `thermal.measurement.flow_rate` | `helianthus_thermal_flow` | `cubic_meters_per_second` | m³/s; litre/minute / 60,000 | `helianthus_thermal_flow_cubic_meters_per_second` |
| `thermal.measurement.heat_generator_flow_temperature` | `helianthus_thermal_heat_generator_flow_temperature` | `kelvin` | Kelvin; identity | `helianthus_thermal_heat_generator_flow_temperature_kelvin` |
| `thermal.measurement.humidity` | `helianthus_thermal_relative_humidity_ratio` | `none` | ratio; percent / 100 | `none` |
| `thermal.measurement.thermal_power` | `helianthus_thermal_power` | `watts` | watts; preserve sign | `helianthus_thermal_power_watts` |
| `thermal.mode.system` | `helianthus_thermal_system_mode` | `none` | enum: off=0, auto=1, heat=2, cool=3 | `none` |
| `thermal.mode.zone` | `helianthus_thermal_zone_mode` | `none` | enum: off=0, auto=1, comfort=2, eco=3 | `none` |
| `thermal.setpoint.dhw_temperature_setpoint` | `helianthus_thermal_dhw_setpoint` | `kelvin` | Kelvin; identity; read-only observation | `helianthus_thermal_dhw_setpoint_kelvin` |
| `thermal.setpoint.temperature_setpoint` | `helianthus_thermal_temperature_setpoint` | `kelvin` | Kelvin; identity; read-only observation | `none` |
| `thermal.status.fault` | `helianthus_thermal_fault_present` | `none` | boolean: clear=0, present=1 | `none` |
| `thermal.status.operation` | `helianthus_thermal_operation_active` | `none` | boolean: idle=0, active=1 | `none` |

The gateway's [slot metric table][slot-table] applies no factor to a quantity:
it exports the registry value in the pack's canonical unit, and withholds a
value published in another unit, a percent included. A division or
multiplication in the column Unit / conversion brings a customary native unit
into the canonical unit before publication to the registry. It is not a step of
the gateway's slot export. An enum or boolean row exports the number of the
pack symbol.

### Photovoltaic, storage and charger

These three packs have no slot series and no row in the slot metric table. The
[per-fact series][fact-series] carry their facts, as they also carry the thermal
and infrastructure facts, without a switch: `helianthus_semantic_fact_state`
for a fact's state, `helianthus_semantic_fact_value` for a numeric or boolean
value that is qualified, promoted, good, available, fresh and without an open
conflict, `helianthus_semantic_evidence_age` and
`helianthus_semantic_open_conflicts`. The labels `pack`, `fact`, `resource`,
`resource_kind` and, where they apply, `dimension` and `connector` select a
series, not `slot`. The label `unit` of a value holds the registry unit
identifier, such as `unit.watt`, or `boolean`; a percent on a ratio fact is
divided by 100 and labelled `ratio`. A symbol fact has a state series and no
value series.

The gateway names these facts and units for the three packs:

- photovoltaic: `pv.ac.current` (`unit.ampere`) and `pv.ac.voltage`
  (`unit.volt`) by phase; `pv.ac.aggregate_active_power` (`unit.watt`),
  `pv.ac.frequency` (`unit.hertz`), `pv.energy.generated` (`unit.joule`),
  `pv.temperature.inverter` (`unit.kelvin`) and the symbol fact
  `pv.status.operating`;
- storage: `storage.capacity.charge` and `storage.capacity.discharge`
  (`unit.ampere_hour`), `storage.pack.current` (`unit.ampere`),
  `storage.pack.voltage` (`unit.volt`), `storage.state.soc` (`unit.ratio`),
  `storage.temperature.pack` (`unit.kelvin`) and the symbol fact
  `storage.status.operating`;
- charger: `evse.limit.configured_current` and
  `evse.limit.allocated_current` (`unit.ampere`).

The controller's system outdoor and system flow observations map to
`thermal.measurement.outdoor_air_temperature` and
`thermal.measurement.system_flow_temperature` in SemReg. The frozen renderer
has no series for those two elements. This 33-field roster does not relabel
them as zone air or heat-generator flow to claim Prometheus output.

Enum numbers encode exactly the pack symbols with the corresponding field
prefix; they are categories, never ordinal severity or unknown sentinels.
No unlisted symbol maps to 0. Setpoint visibility supplies no write authority.
The two exact candidate links of the local thermal mapping fixture are the
system outdoor and system flow temperatures named above, which have no series
here; no row of these tables has an exact link in that fixture. Both links
still require qualified binding and export revalidation.
The rolling-average candidate remains
withheld: its time-window loss cannot become an instantaneous temperature.
Other pack fields have definitions, not native mapping evidence here.

### Infrastructure

| Pack field | Target series | Label `unit` | Unit / conversion | Formerly |
|---|---|---|---|---|
| `infrastructure.ac.active_power` | `helianthus_infrastructure_ac_active_power` | `watts` | watts; preserve sign | `helianthus_infrastructure_ac_active_power_watts` |
| `infrastructure.ac.apparent_power` | `helianthus_infrastructure_ac_apparent_power` | `volt_amperes` | VA; identity | `helianthus_infrastructure_ac_apparent_power_volt_amperes` |
| `infrastructure.ac.current` | `helianthus_infrastructure_ac_current` | `amperes` | amperes; identity | `helianthus_infrastructure_ac_current_amperes` |
| `infrastructure.ac.frequency` | `helianthus_infrastructure_ac_frequency` | `hertz` | hertz; identity | `helianthus_infrastructure_ac_frequency_hertz` |
| `infrastructure.ac.power_factor` | `helianthus_infrastructure_ac_power_factor_ratio` | `none` | ratio; preserve sign | `none` |
| `infrastructure.ac.reactive_power` | `helianthus_infrastructure_ac_reactive_power` | `vars` | var; preserve sign | `helianthus_infrastructure_ac_reactive_power_vars` |
| `infrastructure.ac.voltage` | `helianthus_infrastructure_ac_voltage` | `volts` | volts; identity | `helianthus_infrastructure_ac_voltage_volts` |
| `infrastructure.energy.export` | `helianthus_infrastructure_energy_export` | `joules` | joules; kWh × 3,600,000; gauge | `helianthus_infrastructure_energy_export_joules` |
| `infrastructure.energy.import` | `helianthus_infrastructure_energy_import` | `joules` | joules; kWh × 3,600,000; gauge | `helianthus_infrastructure_energy_import_joules` |
| `infrastructure.power.apparent` | `helianthus_infrastructure_apparent_power` | `volt_amperes` | VA; identity | `helianthus_infrastructure_apparent_power_volt_amperes` |
| `infrastructure.power.export_active` | `helianthus_infrastructure_export_active_power` | `watts` | watts; nonnegative directional value | `helianthus_infrastructure_export_active_power_watts` |
| `infrastructure.power.export_reactive` | `helianthus_infrastructure_export_reactive_power` | `vars` | var; nonnegative directional value | `helianthus_infrastructure_export_reactive_power_vars` |
| `infrastructure.power.import_active` | `helianthus_infrastructure_import_active_power` | `watts` | watts; nonnegative directional value | `helianthus_infrastructure_import_active_power_watts` |
| `infrastructure.power.import_reactive` | `helianthus_infrastructure_import_reactive_power` | `vars` | var; nonnegative directional value | `helianthus_infrastructure_import_reactive_power_vars` |
| `infrastructure.status.breaker` | `helianthus_infrastructure_breaker_open` | `none` | boolean: closed=0, open=1 | `none` |
| `infrastructure.status.connection` | `helianthus_infrastructure_connection_connected` | `none` | boolean: disconnected=0, connected=1 | `none` |
| `infrastructure.status.fault` | `helianthus_infrastructure_fault_present` | `none` | boolean: clear=0, present=1 | `none` |
| `infrastructure.status.readiness` | `helianthus_infrastructure_ready` | `none` | boolean: not_ready=0, ready=1 | `none` |

Phase, meter and grid-connection dimensions remain distinct source keys;
never sum or substitute them to populate a missing field. The pack does not
establish a native Infrastructure binding or a CAN measurement.

## Thermal mapping dispositions

These structured claims are compared to the [thermal fixture][thermal-fixture].
They describe candidate dispositions, with qualification and export still
requiring separate acceptance.

### Exact fact IDs

| semreg_fact |
| --- |
| `thermal.measurement.outdoor_air_temperature` |
| `thermal.measurement.system_flow_temperature` |

### Withheld associations

| legacy_system_field | loss |
| --- | --- |
| `state.outdoor_temperature_avg24h` | `rolling_average_window_unrepresentable` |

## Offline alert examples

These rules illustrate known-unavailable versus observed-fault alerts. Enable
target-series rules only after exact-candidate collector verification. They
are passive diagnostics and authorize no polling, device writes or rollout.
Here `job` and `instance` are bounded non-identifying deployment labels;
one collector owns each pair. No rule fills unknown measurements with zero.

```yaml
groups:
  - name: helianthus.bounded-coverage
    rules:
      - alert: HelianthusPassiveTapDisconnected
        expr: ebus_passive_tap_connected == 0
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: Passive tap reports disconnected
      - alert: HelianthusBaudObservationUnavailable
        expr: ebus_baud_observation_available == 0
        for: 10m
        labels:
          severity: info
        annotations:
          summary: Configured baud observation is unavailable
      - alert: HelianthusSemanticFieldUnavailable
        expr: helianthus_semantic_field_available == 0
        for: 10m
        labels:
          severity: info
        annotations:
          summary: Configured semantic field is unavailable
      - alert: HelianthusThermalFaultObserved
        expr: |
          (helianthus_thermal_fault_present == 1)
          and on(job, instance, slot)
          (helianthus_semantic_field_available{domain="thermal",field="thermal.status.fault"} == 1)
        for: 2m
        labels:
          severity: warning
        annotations:
          summary: Admitted fresh thermal fault is present
```

Collector absence requires a separately configured expected-target inventory
and scrape-health alert; these rules intentionally do not equate an absent
collector with a healthy field. The local CI gate runs
`python3 scripts/validate_prometheus_semantic_coverage.py` and its mutation
tests to check the structured field/name/unit tables, label domains, thermal
dispositions against their source fixture, and example selectors. Explanatory
prose, lifecycle rationale, transport ownership descriptions and alert
annotations require human review under the
[finite validation scope](../development/prometheus-validation-scope.md).
These static checks do not evaluate PromQL. PromQL evaluation, exporter tests, candidate revalidation and physical acquisition
evidence are separate acceptance work. Existing
[adaptermux alert rules](prometheus-alerts.md) retain their source contracts.

[bus-owner]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/bus_observability_store.go
[thermal-owner]: https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/thermal/definitions.go
[infrastructure-owner]: https://github.com/Project-Helianthus/helianthus-semreg/blob/main/semreg/v1/packs/infrastructure/definitions.go
[native-b524]: ../protocols/vaillant/ebus-vaillant-b524.md
[thermal-map]: ../architecture/b524-semantic-mapping.md
[thermal-fixture]: ../architecture/fixtures/vaillant-semreg-thermal-map-v1.json
[qualification]: ../architecture/vaillant-controller-qualification-v1.md
[slot-cut]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/cmd/gateway/semantic_metrics_runtime_cut.go
[slot-assign]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/internal/semanticmetrics/assign.go
[slot-file]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/internal/semanticmetrics/slot_file_store_unix.go
[slot-table]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/internal/semanticmetrics/metrics.go
[fact-series]: https://github.com/Project-Helianthus/helianthus-gateway/blob/main/semantic_prometheus.go

## Emitted metric names

Proven means renderer support, independently of qualification. This table covers
all 123 custom families; enablement and omission conditions still apply. Expvar-only
values are outside Prometheus exposition. No library-emitted exception is established
for these custom families. Constant-unit series are the rows whose Constant unit
cell is not `none`. Numeric scales, signs and conversions remain unchanged,
including seconds, kelvin, percent divided by 100, litre/minute divided by 60,000
and kWh multiplied by 3,600,000. Counter names retain `_total`. No name that
starts with `helianthus_` ends in a unit; the predicate `_ratio` stays. `ebus_bus_busy_seconds_total`, a
counter of the eBUS engine, also still carries its unit in its name and has no
`unit` label.

A constant unit admits exactly one value per family, adds no series multiplier,
and cannot carry arbitrary dimensions. Removing a suffix must preserve unique
series names; collisions fail admission. Existing bounded labels and partial
last-known-good state remain required.

| Series | Type | Labels | Constant unit |
| --- | --- | --- | --- |
| `active_read_saved_seconds` | `gauge` | `family, freshness_profile` | `none` |
| `active_reads_avoided_total` | `counter` | `family, freshness_profile` | `none` |
| `ambiguous_total` | `counter` | `family, reason` | `none` |
| `direct_apply_total` | `counter` | `family, freshness_profile` | `none` |
| `ebus_active_echo_mismatch_subclass_total` | `counter` | `subclass` | `none` |
| `ebus_adaptermux_active_arbitration_held` | `gauge` | `none` | `none` |
| `ebus_adaptermux_escape_pair_verify_failures_total` | `counter` | `step` | `none` |
| `ebus_adaptermux_foreign_initiator_releases_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_inter_write_drained_bytes_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_stale_active_bytes_discarded_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_syn_seen_after_transport_window_expired_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_syn_seen_during_grant_window_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_syn_seen_while_inter_write_empty_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_syn_suppressed_between_writes_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_syn_suppressed_pre_echo_total` | `counter` | `none` | `none` |
| `ebus_adaptermux_transaction_endings_total` | `counter` | `reason` | `none` |
| `ebus_baud_observation_available` | `gauge` | `none` | `none` |
| `ebus_bus_busy_ratio` | `gauge` | `window` | `none` |
| `ebus_bus_busy_seconds_total` | `counter` | `none` | `none` |
| `ebus_dedup_degraded_state` | `gauge` | `none` | `none` |
| `ebus_dedup_degraded_total` | `counter` | `reason` | `none` |
| `ebus_dedup_epoch_resets_total` | `counter` | `none` | `none` |
| `ebus_dedup_local_participant_inbound_total` | `counter` | `none` | `none` |
| `ebus_dedup_pending_flush_total` | `counter` | `reason` | `none` |
| `ebus_errors_total` | `counter` | `class, phase, scope` | `none` |
| `ebus_frame_bytes_total` | `counter` | `family, frame_type, part, scope` | `none` |
| `ebus_frames_observed_total` | `counter` | `dst, family, frame_type, scope, src` | `none` |
| `ebus_observability_recent_messages` | `gauge` | `none` | `none` |
| `ebus_observability_series_budget_overflow_total` | `counter` | `none` | `none` |
| `ebus_observability_transport_info` | `gauge` | `scope, timing_quality, transport_class` | `none` |
| `ebus_passive_capability_probe_attempts_total` | `counter` | `none` | `none` |
| `ebus_passive_capability_probe_outcomes_total` | `counter` | `outcome` | `none` |
| `ebus_passive_capability_transitions_total` | `counter` | `from, to` | `none` |
| `ebus_passive_capability_unavailable_reason` | `gauge` | `reason` | `none` |
| `ebus_passive_completed_transactions_total` | `counter` | `none` | `none` |
| `ebus_passive_direct_apply_candidates_evaluated_total` | `counter` | `none` | `none` |
| `ebus_passive_fanout_overflow_total` | `counter` | `consumer, criticality` | `none` |
| `ebus_passive_reconstructor_abandons_total` | `counter` | `reason` | `none` |
| `ebus_passive_reconstructor_invalid_src_class_skipped_total` | `counter` | `none` | `none` |
| `ebus_passive_reconstructor_prefix_resync_skipped_total` | `counter` | `none` | `none` |
| `ebus_passive_reconstructor_recoveries_total` | `counter` | `reason` | `none` |
| `ebus_passive_tap_connected` | `gauge` | `none` | `none` |
| `ebus_passive_tap_reconnect_attempts_total` | `counter` | `none` | `none` |
| `ebus_passive_tap_reconnect_failures_total` | `counter` | `none` | `none` |
| `ebus_passive_tap_reconnect_successes_total` | `counter` | `none` | `none` |
| `ebus_passive_warmup_blocker_reason` | `gauge` | `reason` | `none` |
| `ebus_passive_warmup_completed_transactions` | `gauge` | `none` | `none` |
| `ebus_passive_warmup_completion_mode` | `gauge` | `mode` | `none` |
| `ebus_passive_warmup_elapsed_seconds` | `gauge` | `none` | `none` |
| `ebus_passive_warmup_required_transactions` | `gauge` | `none` | `none` |
| `ebus_passive_warmup_state` | `gauge` | `state` | `none` |
| `ebus_periodicity_tuple_budget_overflow_total` | `counter` | `none` | `none` |
| `energy_broadcast_freshness_transitions_total` | `counter` | `from, to` | `none` |
| `energy_broadcast_selectors` | `gauge` | `state` | `none` |
| `external_write_policy_state` | `gauge` | `policy` | `none` |
| `feature_flag_enabled` | `gauge` | `flag` | `none` |
| `feature_flag_normalizations_total` | `counter` | `reason` | `none` |
| `helianthus_huawei_transport_events_total` | `counter` | `family, function, outcome` | `none` |
| `helianthus_infrastructure_ac_active_power` | `gauge` | `slot, unit` | `watts` |
| `helianthus_infrastructure_ac_apparent_power` | `gauge` | `slot, unit` | `volt_amperes` |
| `helianthus_infrastructure_ac_current` | `gauge` | `slot, unit` | `amperes` |
| `helianthus_infrastructure_ac_frequency` | `gauge` | `slot, unit` | `hertz` |
| `helianthus_infrastructure_ac_power_factor_ratio` | `gauge` | `slot` | `none` |
| `helianthus_infrastructure_ac_reactive_power` | `gauge` | `slot, unit` | `vars` |
| `helianthus_infrastructure_ac_voltage` | `gauge` | `slot, unit` | `volts` |
| `helianthus_infrastructure_apparent_power` | `gauge` | `slot, unit` | `volt_amperes` |
| `helianthus_infrastructure_breaker_open` | `gauge` | `slot` | `none` |
| `helianthus_infrastructure_connection_connected` | `gauge` | `slot` | `none` |
| `helianthus_infrastructure_energy_export` | `gauge` | `slot, unit` | `joules` |
| `helianthus_infrastructure_energy_import` | `gauge` | `slot, unit` | `joules` |
| `helianthus_infrastructure_export_active_power` | `gauge` | `slot, unit` | `watts` |
| `helianthus_infrastructure_export_reactive_power` | `gauge` | `slot, unit` | `vars` |
| `helianthus_infrastructure_fault_present` | `gauge` | `slot` | `none` |
| `helianthus_infrastructure_import_active_power` | `gauge` | `slot, unit` | `watts` |
| `helianthus_infrastructure_import_reactive_power` | `gauge` | `slot, unit` | `vars` |
| `helianthus_infrastructure_ready` | `gauge` | `slot` | `none` |
| `helianthus_native_temperature` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `kelvin` |
| `helianthus_native_temperature_difference` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `kelvin` |
| `helianthus_native_pressure` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `pascals` |
| `helianthus_native_volume_flow` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `cubic_meters_per_second` |
| `helianthus_native_energy` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `joules` |
| `helianthus_native_power` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `watts` |
| `helianthus_native_time` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `seconds` |
| `helianthus_native_ratio` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `ratio` |
| `helianthus_native_count` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `count` |
| `helianthus_native_rotational_speed` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `hertz` |
| `helianthus_native_frequency` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `hertz` |
| `helianthus_native_current` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `amperes` |
| `helianthus_native_voltage` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `volts` |
| `helianthus_native_point_age` | `gauge` | `protocol, device, index, point, unit, driver_instance` | `seconds` |
| `helianthus_native_render_overflow` | `gauge` | `none` | `none` |
| `helianthus_payload_aa_auto_syn_absorbed_total` | `counter` | `none` | `none` |
| `helianthus_payload_aa_auto_syn_drain_exhausted_total` | `counter` | `none` | `none` |
| `helianthus_payload_aa_auto_syn_recovered_total` | `counter` | `none` | `none` |
| `helianthus_round9_absorb_entered_total` | `counter` | `none` | `none` |
| `helianthus_semantic_evidence_age` | `gauge` | `connector, dimension, fact, pack, resource, resource_kind, unit` | `seconds` |
| `helianthus_semantic_fact_state` | `gauge` | `availability, connector, dimension, fact, freshness, pack, promotion, qualification, quality, resource, resource_kind` | `none` |
| `helianthus_semantic_fact_value` | `gauge` | `connector, dimension, fact, pack, resource, resource_kind, unit` | `none` |
| `helianthus_semantic_field_available` | `gauge` | `domain, field, slot` | `none` |
| `helianthus_semantic_open_conflicts` | `gauge` | `connector, dimension, fact, pack, resource, resource_kind` | `none` |
| `helianthus_semantic_projection_available` | `gauge` | `domain` | `none` |
| `helianthus_semantic_projection_item` | `gauge` | `domain, item, outcome` | `none` |
| `helianthus_semantic_projection_loss` | `gauge` | `domain, item, loss_kind` | `none` |
| `helianthus_semantic_render_overflow` | `gauge` | `none` | `none` |
| `helianthus_thermal_action_state` | `gauge` | `slot` | `none` |
| `helianthus_thermal_air_temperature` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_circuit_flow_temperature` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_demand_ratio` | `gauge` | `slot` | `none` |
| `helianthus_thermal_dhw_setpoint` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_dhw_temperature` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_fault_present` | `gauge` | `slot` | `none` |
| `helianthus_thermal_flow` | `gauge` | `slot, unit` | `cubic_meters_per_second` |
| `helianthus_thermal_heat_generator_flow_temperature` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_operation_active` | `gauge` | `slot` | `none` |
| `helianthus_thermal_power` | `gauge` | `slot, unit` | `watts` |
| `helianthus_thermal_relative_humidity_ratio` | `gauge` | `slot` | `none` |
| `helianthus_thermal_temperature_setpoint` | `gauge` | `slot, unit` | `kelvin` |
| `helianthus_thermal_system_mode` | `gauge` | `slot` | `none` |
| `helianthus_thermal_zone_mode` | `gauge` | `slot` | `none` |
| `helianthus_transport_runtime_status` | `gauge` | `outcome, protocol, reason, state` | `none` |
| `helianthus_v8_shadow_would_have_dropped_total` | `counter` | `none` | `none` |
| `missed_due_to_transport_limitations_total` | `counter` | `family, freshness_profile, limitation` | `none` |
| `passive_hits_total` | `counter` | `family, freshness_profile` | `none` |

## Provisional metric exceptions

Each name below remains emitted and provisional, outside the unit-label rule:
its unit is in the name and it has no `unit` label. For each, the open question
is which bounded unit-label change preserves its quantity and every consumer?
These are custom exceptions, not proven library constraints. Other unchanged
names retain their recorded meaning.

- `active_read_saved_seconds`: provisional; the renderer of the eBUS engine writes this name with its unit.
- `ebus_passive_warmup_elapsed_seconds`: provisional; the renderer of the eBUS engine writes this name with its unit.

The frozen comparison records 107 emitted families against 109 existing supported
families. Those two operands stay outside the live inventory of 123. The frozen
public table also recorded two temperature names with a former unit suffix
and the constant unit `none`. Neither is a member of the live emitted table.

## Native point coverage

This section states the export of native register values whose interpretation
is clear, including registers that SemReg does not publish. The native families
are emitted always, and this page states no switch. Every native family is a
member of the emitted table above, and its tuple (series, type, labels,
constant unit) equals the one in the native-families table. The family names
are provisional. Open question: does the register-name vocabulary admit
`native` as a qualifier in a metric name? Until it is settled, each name below
keeps its spelling and stays provisional.

Native and semantic families have different names and different contracts,
and neither suppresses the other. Consumer-grade use, such as Home Assistant,
Matter and the alert examples above, takes the semantic family. A native
family shows the native value as the owning protocol documents it; it is not a
semantic resource, a qualified binding or a write path.

### Native families

| Series | Type | Quantity | Constant unit | Labels | Status |
| --- | --- | --- | --- | --- | --- |
| `helianthus_native_temperature` | `gauge` | temperature | `kelvin` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_temperature_difference` | `gauge` | temperature difference | `kelvin` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_pressure` | `gauge` | pressure | `pascals` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_volume_flow` | `gauge` | volume flow | `cubic_meters_per_second` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_energy` | `gauge` | energy | `joules` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_power` | `gauge` | power | `watts` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_time` | `gauge` | time | `seconds` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_ratio` | `gauge` | ratio | `ratio` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_count` | `gauge` | count | `count` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_rotational_speed` | `gauge` | rotational speed | `hertz` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_frequency` | `gauge` | frequency | `hertz` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_current` | `gauge` | electric current | `amperes` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_voltage` | `gauge` | voltage | `volts` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_point_age` | `gauge` | age of the held observation | `seconds` | `protocol, device, index, point, unit, driver_instance` | `emitted` |
| `helianthus_native_render_overflow` | `gauge` | value series omitted in the scrape | `none` | `none` | `emitted` |

Each value family and the age family has exactly one constant `unit` label
value, and it is SI. `helianthus_native_render_overflow` has no labels and no
unit. A temperature is in kelvin, an absolute temperature; a temperature
difference is in kelvin, without an offset; a pressure is in pascals
(bar × 100,000); a volume flow is in cubic meters per second (litre/minute /
60,000); an energy is in joules (kWh × 3,600,000); a power is in watts; a time
is in seconds; a ratio is a plain number (percent / 100); a count is a plain
number; a rotational speed is in revolutions per second, with the unit
`hertz` (revolutions per minute / 60); a frequency is in hertz; a current is
in amperes and a voltage in volts. Conversion to customary units, such as bar, litre per minute,
kWh, percent or revolutions per minute, happens only at display. A family name
carries no unit suffix, and the count family carries no `_total`: it is a
gauge reading of the native register, not an exporter counter. Energy and
count readings follow the gauge lifecycle above; never compute `rate` on them
across a meter replacement or reset.

### Native labels

| Label | Allowed domain |
| --- | --- |
| `protocol` | `ebus, modbus, eebus, can` |
| `device` | `documented_device_class` |
| `index` | `documented_instance_index` |
| `point` | `canonical_register_name` |
| `unit` | `family_constant_unit` |
| `driver_instance` | `stable_instance_component` |

- `protocol` names the protocol whose public native documentation owns the
  point. The domain is `ebus`, `modbus`, `eebus` and `can`. A documented native
  CAN point is eligible under the same acquisition, qualification and SI rules.
- `device` is the device class written in the point's row of that
  documentation, in snake_case. It is never an address, serial, hash, model,
  product name or operator label.
- `index` is present only where the protocol documentation defines a native
  instance index for the row, such as a B524 instance. Its value is the
  unpadded decimal instance number within the documented range. A row without
  a documented instance index has no `index` label.
- `point` is the canonical register name, spelled as the owning documentation
  repository spells it under the
  [register naming rules](https://github.com/Project-Helianthus/helianthus-docs/blob/main/architecture/naming.md#register-and-field-names).
  Raw bytes, selectors, opcodes and addresses are never a `point` value.
- `unit` is the constant unit of the family from the table above.
- `driver_instance` is the stable Instance component supplied by the driver
  namespace. It is never a bus address, serial, user or site string, or a
  discovery ordinal. Native value and age series carry it. A point without a
  documented instance index carries `protocol`, `device`, `point`, `unit` and
  `driver_instance`, and no `index` label. None is fabricated: not empty, not
  `0`, and not an ordinal.

These labels are native locators, never a semantic resource identity. They do
not join to a semantic `slot`, select no SemReg fact and supply no write
authority. The rule against raw asset IDs, addresses, request bytes, serials,
network endpoints, contributor identities and fingerprints as labels applies
to native series too. A label set belongs to one native identity for the
lifetime of the scrape target: the first identity admitted to a label set keeps
it, and a different native identity that maps to the same label set, whether
held at the same time or observed after the first was evicted or expired, is
withheld. Opcode, group and register stay out of band, so the label set alone
cannot tell two identities apart; the lifetime reservation is what keeps their
histories from merging in one series.

### Clear interpretation

The native registry of the owning protocol decides whether a point has a clear
interpretation; the gateway only applies applicability to the identified target
and freshness. A point is exported only when all of the following hold:

1. Its canonical name is final: not provisional, not unresolved, without an
   open question, and not `label_only` or `conflict`.
2. It is a numeric quantity. A boolean, mode, state, code, bitfield, text,
   date, identifier or access code is never a native point.
3. Its unit is known, and the native registry holds a machine-readable codec
   and scale for it.
4. Its row names a documented device class, and that class matches the
   identified target.
5. A pressure states its reference, absolute or gauge, in the registry row;
   otherwise the point is withheld. The reference is never a label.

A point that fails any condition is withheld, and no other source fills it. A
clear interpretation is a naming and codec condition; evidence status
(`Proven`, `Hypothesis`, `Unknown`) and qualification stay separate.

### Native freshness, age and budget

- Values come only from retained observations. A scrape sends no bus request,
  starts no read and schedules none.
- A value sample is present only while its observation is fresh. A stale
  observation has no value sample, and no value is carried forward or filled
  with zero.
- `helianthus_native_point_age` holds the seconds since the held observation
  was received. It is present while an observation of the point is held, fresh
  or stale, and absent when none is held.
- No native sample carries an exposition timestamp.
- Native value series and ages are emitted for every valid point, the 1025th
  of a scrape target included, with no count limit. The emission itself is
  proved by the composed scrape.
- `helianthus_native_render_overflow` holds the number of value series omitted
  in the scrape, `0` when none.
- The native families are emitted always, and this page states no switch.
- An invalid unit, an unknown device class or a label collision withholds the
  affected point. Valid siblings and their last-known-good provenance remain.

The validator checks the two tables of this section: the family name pattern,
one constant SI unit per family, the closed label keys and their domains, and
that every native family is a member of the emitted table and that its tuple
(series, type, labels, constant unit) equals the one in the native-families
table.
