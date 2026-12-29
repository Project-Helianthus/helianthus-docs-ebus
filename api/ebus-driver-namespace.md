# eBUS driver namespace

Native measurements keep the device's units. The shared graph uses SI units.
Use the `ebusreg` namespace for values and operations specific to an eBUS
device. This inventory describes the driver registrations on the
[registry main branch](https://github.com/Project-Helianthus/helianthus-ebusreg/tree/main/driver)
at the merge of [weekly cooling, circulation and silent programs](https://github.com/Project-Helianthus/helianthus-ebusreg/pull/847).
Discover the members of the running instance to determine what is available.

## MCP and GraphQL

With MCP, call `driver_namespaces_list` with `{}`, then use the returned
instance and root with `driver_members_list`. Supply `namespace`, `instance`,
`node` and `page_size`. An optional `kind` selects nodes, attributes, methods
or views. Continue with the returned `cut` and next `page_token`. Follow child
nodes to discover device methods. Copy the complete member key returned by
discovery. The following `tools/call` parameters use an illustrative instance
and root.

```json
{
  "name": "driver_member_get",
  "arguments": {
    "key": {
      "namespace": "ebusreg",
      "instance": "heating",
      "node": "heating",
      "local": "query.system"
    }
  }
}
```

The read returns a descriptor and its retained value. For a method, use
`driver_method_call` with its `key` and the base64 encoding of the method's
JSON argument bytes in `input`. Decode the returned `native` bytes as JSON.
A dispatch error can be returned separately from a protocol result.

GraphQL uses `tree_list` for discovery, `ebusreg_describe` and `ebusreg_read`
for members, and the typed `ebusreg_view_ebusreg_query` field for the query
view. The mutation `ebusreg_call(key, input)` takes the same member key and
base64 input as MCP. The typed view lets the client select individual fields.

```graphql
query NativeOutdoorTemperature($instance: String!) {
  ebusreg_view_ebusreg_query(instance: $instance) {
    system {
      state {
        outdoor_temperature
      }
    }
  }
}
```

Use the discovered instance key for `instance`. See the gateway's
[MCP namespace contract](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/architecture/mcp-namespaces.md)
and [GraphQL namespace contract](https://github.com/Project-Helianthus/helianthus-ebusgateway/blob/main/docs/architecture/http-control-plane-composition.md).

## Query members

The MCP local name includes `query.`. In the GraphQL view use the field after
that prefix. These fields read retained state. A missing value or view
means it is unavailable in that scope. A retained value can outlive a failed
refresh, so check freshness before using it as a current measurement.

| Member | Result |
| --- | --- |
| `query.adapter_hardware_info` | Adapter hardware and feature record. |
| `query.boiler_status` | Boiler state, configuration and diagnostics. |
| `query.bus_identification_evidence` | Retained bus identification records. GraphQL accepts an optional `limit`. |
| `query.bus_messages` | Retained message list and bounds. GraphQL accepts an optional `limit`. |
| `query.bus_periodicity` | Retained periodicity estimates and bounds. GraphQL accepts an optional `limit`. |
| `query.bus_protocol_specimens` | Retained logical requests and replies with counts and outcome. GraphQL accepts an optional integer `family` made from the two command bytes. |
| `query.bus_summary` | Admission, observation capability, counters and timing quality. |
| `query.circuits` | Circuit state, configuration, managing device and index. |
| `query.cylinders` | Cylinder temperature and status records. |
| `query.device` | Inventory indexed by address. GraphQL `address` selects one record or returns null. |
| `query.devices` | Inventory with the planes and methods advertised by each device. |
| `query.dhw` | Domestic hot-water state and settings. |
| `query.energy_totals` | Gas, electric and solar series with metadata, acquired register directions and the catalogue of directions. |
| `query.fm5_interpretation` | Function-module interpretation, mode and degradation information. |
| `query.fm5_semantic_mode` | Function-module operating classification. |
| `query.legacy_controller` | Retained planes, reads and operation descriptions for controllers without B524. |
| `query.radio_devices` | Radio device assignment, pairing, connection and measurements. |
| `query.schedules` | Retained weekly programs, days, slot times and slot temperatures. |
| `query.solar` | Solar collector and pump status. |
| `query.system` | System state, configuration, properties and capability information. |
| `query.vaillant_regulator_capability` | Regulator applicability and qualification. |
| `query.watch_summary` | Retained register-watch counts, freshness and degradation. |
| `query.zones` | Zone state, assignments and setpoints. |

## Native values and grades

- **Controller family and scalars.** The system, circuit, zone and hot-water
  views expose decoded scalars such as temperatures in °C, humidity in percent,
  gauge water pressure in bar and pump operating time in hours. Mode and status
  labels depend on the controller family. In `retained_registers`,
  `Native.native` is the decoded code and `Native.label` is the label when
  that family defines one. For example, code 1 of `dhw_operating_mode` can
  be labelled `Auto` or `TimeControlled` depending on the family.
  An unlabelled code can still have a raw value. Read the corresponding device's `Raw` bytes using the full B524
  `(opcode, group, instance, register)` to distinguish local and extended
  rows. See the [B524 register map](../protocols/vaillant/ebus-vaillant-b524-register-map.md),
  [scalar shapes](../protocols/vaillant/ebus-b524-scalar-shapes.md) and
  [qualification contract](vaillant-regulator-capability-v1.md).
- **Boiler.** `query.boiler_status` includes decoded values and settings such as
  flow temperature and temperature ceilings in °C. The native unit of the two
  partial-load settings (`0x0704` and `0x0804`) is unresolved between kW and
  percent. The driver's view descriptor labels them kW; that label does not
  establish the unit. Other B509 dictionary entries stay on the boiler's retained device
  surface. Use the [boiler register map](../protocols/vaillant/ebus-vaillant-b509-boiler-register-map.md)
  for per-register units, representations and applicability.
- **Heat pump and interface unit.** Use the device inventory to locate the
  device and `retained_registers` for its B509 and service values. The query
  view has no separate typed heat-pump record. These values include
  compressor speed in rev/s, refrigerant pressure in bar, absolute temperatures
  in °C, temperature differences in K, operating hours and counts. Keep
  interface-unit and direct heat-pump selectors separate. The reference of the
  direct pressure pair and the meaning of the candidate condensing temperature
  are unresolved. See the [heat-pump register map](../protocols/vaillant/ebus-vaillant-b509-heatpump-register-map.md),
  [service status](../protocols/vaillant/ebus-vaillant-b507.md) and
  [hydraulics](../protocols/vaillant/ebus-vaillant-b512.md).
- **Ventilation.** Vaillant controller ventilation settings and retained
  device values use the [B524 register map](../protocols/vaillant/ebus-vaillant-b524-register-map.md).
  On a Brink device, `vendor_observations` carries raw sensor replies and the
  decoded sensor and parameter values. The [Brink service page](../protocols/brink/brink-40xx.md)
  defines the units and scales by field, including RPM for fan speeds and
  m³/h for airflow. Its history reply is unresolved. The query view has no
  separate typed ventilation record.
- **Function module.** The function-module queries describe interpretation.
  Read the module's retained registers for its per-selector sensor fields and
  raw values. See [B523](../protocols/vaillant/ebus-vaillant-b523.md) and
  [sensor fields](../protocols/vaillant/ebus-b523-sensor-fields.md).
- **Controllers without B524 and standalone solar stations.** The legacy view
  holds controller B504 status and parameter reads, with
  `method`, `raw_hex`, decoded `fields`, `sent` and `unresolved` when
  supplied. A field supplies its own `unit`, `grade`, validity and any circuit
  roles. Operation descriptions identify the plane and method for `invoke`.
  See [B504](../protocols/vaillant/ebus-vaillant-b504.md),
  [B505](../protocols/vaillant/ebus-vaillant-b505.md) and
  [B510](../protocols/vaillant/ebus-vaillant-b510.md).
  The standalone Vaillant solar-station poll has no documented operand.
  Use `vendor_observations` for solar stations served by a vendor profile.
- **Error history.** B503 history results distinguish empty entries, entries
  with a code and entries with a calendar. Look at `category`, `state`,
  `marker`, `grade`, `code`, `date` and `raw_hex` when present. The slot
  form returns code slots without a date. Keep the received flags and grade
  beside the interpretation. See the [B503 history flags](../protocols/vaillant/ebus-b503-history-flags.md)
  and [B503 operations](../protocols/vaillant/ebus-vaillant-b503.md).
- **Energy.** Browse `query.energy_totals.catalogue_directions` for the
  catalogue, including rows without an acquired value. Use
  `register_directions` for register observations. Keep family, variant,
  field, direction, period, source and usage with a row. `value_kwh` is kWh,
  `raw` keeps the bytes, and `level` and `freshness` describe interpretation
  and availability separately. A catalogue direction with no reply has
  freshness `Unknown` and no value. Preserve the period and scope supplied
  with each row. See [B516 directions](../protocols/vaillant/ebus-b516-directional-types.md),
  [B507 energy candidates](../protocols/vaillant/ebus-b507-energy-candidates.md)
  and [B524 energy roles](../protocols/vaillant/ebus-b524-energy-roles.md).

`Proven` marks an established interpretation within its stated scope,
`Hypothesis` a tentative interpretation, and `Unknown` an unresolved one.
The catalogue may also carry a service-specific level. A missing grade or
unit supplies no default. These labels describe the interpretation.
Device qualification and permission to send requests are separate.

## Instance methods

Arguments are JSON objects unless a method specifies another type. A bus
request requires a current admitted source and the applicable route. A denial
can occur before the method sends anything.

| Method | Arguments | Result | Bus request |
| --- | --- | --- | --- |
| `invoke` | `address`, `plane`, `method`, method-specific `params`, `intent` (`READ_ONLY` or `MUTATE`), `allow_dangerous` boolean, `idempotency_key` for `MUTATE`, optional `timeout_ms` | Operation result or structured error. Typed tree operation dispatch has its own request and result contract. | Depends on the operation. |
| `set_boiler_config` | `field`, `value` | Config result. | Yes. |
| `set_system_config` | `field`, `value` | Config result. | Yes. |
| `set_circuit_config` | `index`, `field`, `value` | Config result. | Yes. |
| `set_zone_config` | `index`, `field`, `value` | Config result. | Yes. |
| `set_zone_time_program` | `kind`, `zone`, `weekday`, `slots` as JSON text | Time-program result. | Yes. |
| `set_dhw_time_program` | `weekday`, `slots` as JSON text | Time-program result. | Yes. |
| `set_circulation_time_program` | `weekday`, `slots` as JSON text | Time-program result. | Yes. |
| `set_silent_time_program` | `weekday`, `slots` as JSON text | Time-program result. | Yes. |
| `standard_services` | None | Standard service catalogue. | No. |
| `standard_commands` | Optional `pb` | Standard command list, optionally filtered by primary byte. | No. |
| `standard_command` | `id` | Standard command descriptor or catalogue error. | No. |
| `standard_decode` | `pb`, `sb`, `direction`, `frame_type`, `payload_hex` | Standard catalogue decoding or catalogue error. | No. |
| `standard_responder_capability` | None | `capability`, nullable. | No. |
| `vaillant_capabilities` | Optional `target_address` | `vaillant_b503` availability and reason. | Can probe current errors. |
| `vaillant_errors` | Optional `target_address` | Current error slots and entry interpretation. | Yes. |
| `vaillant_errors_history` | Optional `target_address` and `limit` (1–16, default 5) | `records` and nullable `failure` at the stopping index. | Yes. |
| `vaillant_error_history` | Optional `target_address` and `index` | One indexed error-history entry. | Yes. |
| `vaillant_service_current` | Optional `target_address` | Current service slots. | Yes. |
| `vaillant_service_history` | Optional `target_address` and `index` | One indexed service-history entry. | Yes. |
| `vaillant_live_monitor` | `action` (`enable`, `read` or `disable`), optional `target_address`, `issuer_token` required for disable | Issuer token, raw reply hex and disabled state, as applicable. | Yes. |
| `vaillant_live_monitor_session` | Optional `target_address` | Session state and ownership. | No. |
| `explorer_scan_start` | `target`, optional `kind`, `source`, `opcode`, `group_min`, `group_max`, `instance_max`, `register_max`, `b509_addr_min`, `b509_addr_max` | Start status or refusal. | Starts background reads. |
| `explorer_scan_status` | None | Current scan status. | No. |
| `explorer_scan_results` | Optional `offset`, `limit` (default 100) | Page of retained results with offset, limit and count. | No. |
| `explorer_scan_cancel` | None | Cancelled or no active scan. | No new request. |
| `explorer_read` | `target`, `addr`, `group` for B524, optional `kind`, `source`, `opcode`, `instance` | Register result including reply or read error. | Yes. |
| `explorer_identification` | `target`, optional `source` | Identification chunks, assembled identifier and any read error. | Yes. |
| `record_device` | `address`, optional `include_pii` and `include_frames` | Device record with identification and request results. | Yes. |
| `devices_without_profile` | None | `devices`, the inventory entries without a matching plane. | No. |

Root config methods return `success` and nullable `error`. Pass `value` as
text to preserve its spelling. See the
[configuration fields](../architecture/config-setter-mutation-surface.md)
and the [Explorer source rules](source-selection-migration.md). An omitted
B503 target selects the configured monitor target. An omitted index is
passed to the corresponding history reader for its default.

Where the host supports streams, the root also declares `zone_update`,
`dhw_update`, `energy_update`, `boiler_status_update`, `radio_devices_update`
and `explorer_scan_progress`, all without arguments. The first five deliver
retained view updates and the last delivers progress of an Explorer operation.
`broadcast` accepts optional byte filters `primary` and `secondary` and
returns passive frame events. Subscribing sends no bus request.

## Device methods

| Method | Arguments | Result | Bus request |
| --- | --- | --- | --- |
| `retained_registers` | Optional `group`, `instance`, `name` | Register list with selector, name, level, `Raw` reply bytes, age, optional decoded `Native` and `SI`, catalogue, candidate or decode error. | No. |
| `decode_vaillant_catalogue` | `primary`, `secondary`, `operation` from the request and retained logical reply bytes in `logical`. Optional `subselector`, `family`, `variant`, `direction`, `register` or `local` as applicable. | `found`, unchanged `raw`, optional `decode` (including local view results) and `reason`. | No. |
| `decode_b517_local_guard` | `context`, `fields` containing byte arrays, and `arguments` when required by the view | Local flags, eligibility and grade, including partial results. | No. |
| `vendor_observations` | None | Profile, message descriptors and retained raw and decoded observations. | No. |
| `write_legacy_symbolic` | 16-bit `address`, nonempty `data` bytes | Raw reply bytes, if any. | Yes. |
| `set_installer_phone_number` | JSON string | Normalized text after verified readback. | Yes. |
| `maximum_heating_flow_temperature_setpoint` | JSON number, °C | Readback-confirmed normalized temperature. | Yes. |
| `maximum_dhw_flow_temperature_setpoint` | JSON number, °C | Readback-confirmed normalized temperature. | Yes. |
| `heating_partial_load_power` | JSON integer, 0–40, native unit unresolved (kW or %) | Readback-confirmed register value. | Yes. |
| `dhw_partial_load_power` | JSON integer, 0–40, native unit unresolved (kW or %) | Readback-confirmed register value. | Yes. |
| `set_circulation_pump` | One command byte, percentage | Raw reply bytes, if any. | Yes. |
| `set_diverter_valve` | One position byte, including defined special values | Raw reply bytes, if any. | Yes. |
| `set_heating_pump` | One pump command byte | Raw positive feedback. | Yes. |
| `set_accessory_relays` | Three command bytes | Raw reply bytes, if any. | Yes. |
| `read_power_limits` | Empty byte sequence | Raw power-limits reply. | Yes. |
| `set_io_expander` | Two command bytes, mask and mode | Raw reply bytes, if any. | Yes. |
| `set_module_outputs` | Seven or fourteen command bytes, according to module family | Raw positive feedback. | Yes. |
| `set_module_mixer` | Three bytes for circuit, action and value | Raw positive feedback. | Yes. |

Byte arguments to the B512 and B523 command methods are the JSON payload
itself, encoded as a base64 string or an array of byte integers. Use the
[B512 command descriptions](../protocols/vaillant/ebus-b512-heatpump-io.md),
[B523 mixer and output descriptions](../protocols/vaillant/ebus-b523-config-mixer.md)
and [B501 symbolic service](../protocols/vaillant/ebus-b501-legacy-sequence.md)
for the native forms.

`decode_vaillant_catalogue` operates on supplied bytes. For example, an
unmatched selector returns `found: false` with the original `raw`. A matched
projection may expose per-field raw bytes, logical positions, numbers,
decoded values, units, labels and grades. Use the service's protocol page for
the layout and alternatives. The decoder keeps competing interpretations
side by side and `variant` can select an alternative when the catalogue
supports it. A short reply retains bytes and can return `reply_too_short`
with no decoded value for the affected field. A `local` object selects a detached view by
`view`, supplying its `procedure`, `start`, `length`, `initial`, `prior`,
`accepted` or `actual` as required by that view. See the
[reply policy](../protocols/vaillant/ebus-b519-reply-policy.md) and
[B517](../protocols/vaillant/ebus-vaillant-b517.md).

### Controller and schedule methods

| Method | Arguments | Result | Bus request |
| --- | --- | --- | --- |
| `set_system_config` | `field`, string `value` | `success: true` or dispatch error. | Yes. |
| `ebus_v1_semantic_system_set_config` | `field`, string `value` | `success: true` or dispatch error. | Yes. |
| `set_circuit_config` | Byte `index`, `field`, string `value` | `success: true` or dispatch error. | Yes. |
| `set_zone_config` | Byte `index`, `field`, string `value` | `success: true` or dispatch error. | Yes. |
| `ebusreg.operation.frost_protection_delay_time` | String `value` | Success and the unsigned two-byte readback in `value`. | Yes. |
| `ebusreg.operation.circuit_frost_protection_mode` | Byte `index`, string `value` | Success and the unsigned two-byte readback in `value`. | Yes. |
| `ebus_v1_semantic_schedules_set_zone_time_program` | `kind`, `zone`, `weekday`, `slots` array | Time-program result. | Yes. |
| `ebus_v1_semantic_schedules_set_dhw_time_program` | `weekday`, `slots` array | Time-program result. | Yes. |
| `ebus_v1_semantic_schedules_set_circulation_time_program` | `weekday`, `slots` array | Time-program result. | Yes. |
| `ebus_v1_semantic_schedules_set_silent_time_program` | `weekday`, `slots` array | Time-program result. | Yes. |

A weekday call writes one day's slots and verifies the day by reading it back.
Use `weekday` 0–6, `zone` 0–2 for a zone program and at least one slot.
A slot supplies integer
`start_hour`, `start_minute`, `end_hour` and `end_minute`. A zone slot also
requires numeric `temperature_c` in °C. Zone `kind` selects `heating` or
`cooling`. The driver encodes both in tenths of a degree Celsius. Heating
has a confirmed write scale, while the cooling writer uses the read scale.
The result includes `success`, `slot_results` and an error when applicable.
Each slot result supplies its index, acceptance and feedback code. See the
[B524 program contract](../protocols/vaillant/ebus-vaillant-b524.md)
and [B555 timer operations](../protocols/vaillant/ebus-vaillant-b555-timer-protocol.md)
for selectors and feedback.

### Named controller settings

Each method below takes string `value`. Indexed settings also require byte
`index` (native position). A supplied `field` must match the named setting.
These calls can send a bus request and return `success: true` on success
or a dispatch error. Use the [configuration field contract](../architecture/config-setter-mutation-surface.md)
for the value syntax and the [B524 register map](../protocols/vaillant/ebus-vaillant-b524-register-map.md)
for the units and evidence per selector.

| Method | Position | Setting |
| --- | --- | --- |
| `thermal.operation.set_temperature` | Indexed | `heating_zone_room_manual_temperature_setpoint` |
| `ebusreg.operation.zone_operating_mode` | Indexed | `heating_zone_operating_mode` |
| `ebusreg.operation.zone_quick_veto_temperature` | Indexed | `zone_room_temperature_setpoint_at_quick_veto` |
| `ebusreg.operation.zone_quick_veto_duration` | Indexed | `zone_quick_veto_time` |
| `ebusreg.operation.zone_holiday_setpoint` | Indexed | `zone_room_temperature_setpoint_at_holiday` |
| `ebusreg.operation.zone_setback_temperature` | Indexed | `heating_zone_room_setback_temperature_setpoint` |
| `ebusreg.operation.zone_holiday_start_date` | Indexed | `zone_holiday_start_date` |
| `ebusreg.operation.zone_holiday_end_date` | Indexed | `zone_holiday_end_date` |
| `ebusreg.operation.zone_holiday_start_clock_time` | Indexed | `zone_holiday_start_clock_time` |
| `ebusreg.operation.zone_holiday_end_clock_time` | Indexed | `zone_holiday_end_clock_time` |
| `ebusreg.operation.circuit_heating_curve_factor` | Indexed | `circuit_heating_curve_factor` |
| `ebusreg.operation.circuit_flow_temperature_setpoint_maximum` | Indexed | `heating_circuit_flow_temperature_setpoint_maximum` |
| `ebusreg.operation.circuit_flow_temperature_setpoint_minimum` | Indexed | `circuit_flow_temperature_setpoint_minimum` |
| `ebusreg.operation.heating_circuit_outdoor_temperature_limit_maximum` | Indexed | `heating_circuit_outdoor_temperature_limit_maximum` |
| `ebusreg.operation.circuit_room_temperature_influence_mode` | Indexed | `circuit_room_temperature_influence_mode` |
| `ebusreg.operation.circuit_cooling_enabled` | Indexed | `circuit_cooling_enabled` |
| `ebusreg.operation.dhw_outdoor_bivalence_temperature_limit` | Fixed | `dhw_outdoor_bivalence_temperature_limit` |
| `ebusreg.operation.room_humidity_limit_maximum` | Fixed | `room_humidity_limit_maximum` |
| `ebusreg.operation.adaptive_heating_curve_enabled` | Fixed | `adaptive_heating_curve_enabled` |
| `ebusreg.operation.heating_outdoor_bivalence_temperature_limit` | Fixed | `heating_outdoor_bivalence_temperature_limit` |
| `ebusreg.operation.heating_flow_temperature_setpoint_maximum_at_heat_pump_fault` | Fixed | `heating_flow_temperature_setpoint_maximum_at_heat_pump_fault` |
| `ebusreg.operation.dhw_flow_temperature_setpoint_maximum` | Fixed | `dhw_flow_temperature_setpoint_maximum` |
| `ebusreg.operation.maintenance_date` | Fixed | `maintenance_date` |
| `ebusreg.operation.installer_name` | Fixed | `installer_name` |
| `ebusreg.operation.installer_phone_number` | Fixed | `installer_phone_number` |
| `ebusreg.operation.installer_access_code` | Fixed | `installer_access_code` |
| `thermal.operation.set_dhw_mode` | Fixed | `dhw_operating_mode` |
| `ebusreg.operation.dhw_temperature_setpoint` | Fixed | `dhw_temperature_setpoint` |
| `thermal.operation.set_mode` | Fixed | System mode |

### Vendor commands

These methods are registered on nodes with the matching vendor profile.
Each valid call sends a request and returns raw reply bytes or null when no
reply is available. The driver supplies the current source.

| Method | Profile | Arguments |
| --- | --- | --- |
| `parameter_write` | Brink | `id`, integer `value` in wire units. |
| `reset_notifications` | Brink | None. |
| `fan_mode_temporary` | Brink | Integer `mode` from 0 to 3. |
| `fan_mode_persistent` | Brink | Integer `mode` from 0 to 3. |
| `factory_reset` | Brink | None. |
| `burner_status` | Wolf | `state`, `modulation`, optional `kessel_temperature` bytes. |
| `modulation_actual` | Wolf | `actual`, `maximum`. |
| `heat_request_status` | Wolf | `state`, `setpoint`, optional `pressure` bytes. |
| `boiler_setpoint_transfer` | Wolf | `celsius`, `forced_output`, `status`. |
| `solar_status` | Wolf | `status`, `ignored`, optional `rest` bytes. |
| `solar_pump` | Wolf | Boolean `on`, `ignored`, optional `temperatures` bytes. |
| `solar_power` | Wolf | `watts`, `yield_high`, `yield_sum_low`. |
| `service_parameter_write` | Wolf | Register identifier bytes `id`, integer `value`, four-byte `trailer`. |
| `date_time` | Weishaupt solar | `outdoor_c`, `seconds`, `minutes`, `hours`, `day`, `month`, `weekday`, `year`. Sends a broadcast. |
| `memory_write` | Kromschröder and Weishaupt burner | Identifier bytes `id` and `value` bytes. |

See the [Brink](../protocols/brink/brink-40xx.md),
[Wolf](../protocols/wolf/wolf-protocols.md),
[Weishaupt solar](../protocols/weishaupt/weishaupt-wrsol.md) and
[burner memory](../protocols/weishaupt/kromschroeder-5000.md) service pages.

## Query and result record fields

For registered query attributes in MCP, join the record and field names with
a dot to form the member's local name. In the GraphQL query view, select the
field within its enclosing record. The table also includes descriptors used
for method results. Use discovery to check the available query attributes. A dash means that the view
descriptor declares no unit. Service-specific native selectors and grades
remain in their linked protocol pages.

| Record | View unit | Fields |
| --- | --- | --- |
| `adapter_hardware_info` | — | `bootloader_checksum`, `bootloader_version`, `features`, `firmware_checksum`, `firmware_version`, `hardware_config`, `hardware_id`, `info_supported`, `is_ethernet`, `is_wifi`, `jumper_flags`, `jumpers`, `reset_cause`, `reset_cause_code`, `restart_count` |
| `adapter_hardware_info` | UTC timestamp | `last_identity_query`, `last_telemetry_query` |
| `adapter_hardware_info` | bytes | `version_response_len` |
| `adapter_hardware_info` | celsius | `temperature_c` |
| `adapter_hardware_info` | dBm | `wifi_rssi_dbm` |
| `adapter_hardware_info` | decivolts | `bus_voltage_max_dv`, `bus_voltage_min_dv` |
| `adapter_hardware_info` | millivolts | `supply_voltage_mv` |
| `boiler_config` | — | `central_heating_pump_mode`, `dhw_operating_mode`, `installer_phone_number` |
| `boiler_config` | celsius | `maximum_dhw_flow_temperature_setpoint`, `maximum_heating_flow_temperature_setpoint` |
| `boiler_config` | hours | `service_time_remaining` |
| `boiler_config` | unresolved (kW or %); descriptor label kW | `dhw_partial_load_power`, `heating_partial_load_power` |
| `boiler_diagnostics` | — | `central_heating_start_count`, `dhw_start_count`, `dhw_status_raw`, `fire_control_deactivation_count`, `heating_status_raw`, `temperature_limiter_deactivation_count` |
| `boiler_diagnostics` | hours | `central_heating_operating_time`, `dhw_operating_time`, `fan_operating_time`, `pump_operating_time` |
| `boiler_state` | — | `boiler_state_code`, `central_heating_pump_active`, `circulation_pump_active`, `dhw_demand_active`, `external_pump_active`, `flame_active`, `gas_valve_active`, `heating_switch_active` |
| `boiler_state` | bar | `water_pressure` |
| `boiler_state` | celsius | `dhw_target_temperature_c`, `dhw_temperature_c`, `dhw_temperature_setpoint`, `flow_temperature`, `flow_temperature_setpoint`, `return_temperature_c` |
| `boiler_state` | litres/minute | `dhw_water_flow_rate`, `primary_circuit_flow_rate` |
| `boiler_state` | microamperes | `flame_ionization_current` |
| `boiler_state` | percent | `diverter_valve_position`, `modulation_setpoint`, `storage_loading_pump_level` |
| `boiler_state` | rpm | `fan_speed`, `fan_speed_setpoint` |
| `boiler_status` | — | `config`, `diagnostics`, `resource_id`, `state` |
| `bus_admission` | — | `source_selection` |
| `bus_admission_active_probe` | — | `opcode`, `status`, `target` |
| `bus_admission_rejected_candidate` | — | `evidence_provenance`, `occupancy_state`, `reason`, `source` |
| `bus_admission_source_selection` | — | `active_probe`, `automatic_retry_scheduled`, `companion_target`, `failed_source`, `last_successful_source`, `mode`, `next_action`, `outcome`, `reason`, `rejected_candidates`, `retryable`, `selected_source`, `state` |
| `bus_bounded_list_summary` | — | `capacity`, `count` |
| `bus_identification_evidence` | — | `count`, `decoded`, `evidence_class`, `items`, `notice`, `qualification`, `session_id` |
| `bus_identification_evidence_item` | — | `address`, `captured_at`, `request_hex`, `response_hex`, `sequence`, `session_id` |
| `bus_message` | — | `family`, `frame_type`, `observed_at`, `outcome`, `request_len`, `response_len`, `scope`, `source_address`, `target_address` |
| `bus_messages_list` | — | `capacity`, `count`, `items`, `status` |
| `bus_observability_capability` | — | `active_supported`, `broadcast_supported`, `endpoint_state`, `passive_available`, `passive_reason`, `passive_state`, `passive_supported`, `tap_connected` |
| `bus_observability_counters` | — | `periodicity_budget_overflow_total`, `series_budget_overflow_total` |
| `bus_observability_degraded` | — | `active`, `reasons` |
| `bus_observability_startup` | — | `cache_epoch`, `last_updated_at`, `live_epoch`, `phase`, `reason` |
| `bus_observability_status` | — | `bus_admission`, `capability`, `degraded`, `feature_flags`, `last_updated_at`, `publisher_cadence_sec`, `publisher_cadence_source`, `startup`, `timing_quality`, `transport_class`, `warmup` |
| `bus_observability_timing_quality` | — | `active`, `busy`, `passive`, `periodicity` |
| `bus_observability_warmup` | — | `blocker`, `completed_transactions`, `completion_mode`, `elapsed_seconds`, `required_transactions`, `state` |
| `bus_periodicity_entry` | — | `family`, `last_interval`, `last_seen`, `max_interval`, `mean_interval`, `min_interval`, `primary`, `sample_count`, `secondary`, `source_bucket`, `state`, `target_bucket` |
| `bus_periodicity_list` | — | `capacity`, `count`, `items`, `status` |
| `bus_protocol_specimen` | — | `count`, `family`, `first_seen_at`, `frame_type`, `last_seen_at`, `outcome`, `request_hex`, `request_len`, `response_hex`, `response_len`, `source`, `target` |
| `bus_summary` | — | `counters`, `last_updated_at`, `messages`, `periodicity`, `reconstructor_invalid_src_class_skipped_total`, `reconstructor_prefix_resync_skipped_total`, `status` |
| `circuit_config` | — | `circuit_cooling_enabled`, `circuit_room_temperature_influence_mode`, `circuit_special_function_mode` |
| `circuit_config` | celsius | `circuit_flow_temperature_setpoint_minimum`, `heating_circuit_flow_temperature_setpoint_maximum`, `heating_circuit_outdoor_temperature_limit_maximum` |
| `circuit_config` | ratio | `circuit_heating_curve_factor` |
| `circuit_managing_device` | — | `address`, `device_id`, `role` |
| `circuit_state` | — | `circuit_pump_start_count_total`, `circuit_pump_unknown_8`, `circuit_state` |
| `circuit_state` | celsius | `calc_flow_temp_c`, `circuit_dew_point_temperature`, `circuit_flow_temperature`, `circuit_flow_temperature_setpoint` |
| `circuit_state` | hours | `circuit_pump_operating_time_total` |
| `circuit_state` | percent | `circuit_mixer_position`, `circuit_room_humidity` |
| `circuit_status` | — | `circuit_type`, `config`, `has_mixer`, `index`, `managing_device`, `resource_id`, `state` |
| `cylinder_status` | — | `index`, `resource_id` |
| `cylinder_status` | celsius | `charge_hysteresis_c`, `charge_offset_c`, `max_setpoint_c`, `temperature_c` |
| `device` | — | `address`, `addresses`, `device_id`, `discovery_source`, `display_name`, `energy_totals`, `hardware_version`, `mac_address`, `manufacturer`, `part_number`, `planes`, `product_family`, `product_model`, `projections`, `role`, `serial_number`, `software_version`, `verification_state` |
| `dhw_config` | — | `dhw_operating_mode`, `operation_mode_changeable`, `preset` |
| `dhw_config` | celsius | `dhw_temperature_setpoint` |
| `dhw_config` | date | `dhw_holiday_end_date`, `dhw_holiday_start_date` |
| `dhw_state` | — | `dhw_special_function_mode`, `overrun_active` |
| `dhw_state` | celsius | `dhw_temperature` |
| `dhw_state` | percent | `heating_demand_pct` |
| `dhw_status` | — | `config`, `resource_id`, `state` |
| `energy_channel` | — | `climate`, `dhw` |
| `energy_direction` | — | `direction`, `family`, `field`, `freshness`, `label`, `level`, `name`, `period`, `raw`, `scope_month`, `scope_year`, `source`, `usage`, `variant` |
| `energy_direction` | UTC timestamp | `observed_at` |
| `energy_direction` | kWh | `value_kwh` |
| `energy_point_meta` | — | `freshness_state`, `provenance`, `stale` |
| `energy_point_meta` | UTC timestamp | `last_observed_utc` |
| `energy_point_meta` | seconds | `age_seconds` |
| `energy_series` | — | `monthly_meta`, `today_meta`, `yearly_meta` |
| `energy_series` | kWh | `monthly`, `today`, `yearly` |
| `energy_totals` | — | `catalogue_directions`, `electric`, `gas`, `register_directions`, `solar` |
| `field` | — | `name`, `size`, `type` |
| `fm5_interpretation` | — | `degraded_reason`, `evidence_revision`, `mode` |
| `legacy_controller` | — | `operations`, `planes` |
| `legacy_field` | — | `circuit_roles`, `grade`, `name`, `raw_hex`, `unit`, `valid`, `value` |
| `legacy_operation` | — | `name`, `namespace`, `plane`, `unresolved` |
| `legacy_plane` | — | `name`, `reads` |
| `legacy_read` | — | `fields`, `method`, `raw_hex`, `sent`, `unresolved` |
| `method` | — | `name`, `primary`, `read_only`, `response`, `secondary` |
| `observe_first_feature_flag_state` | — | `external_write_policy`, `last_updated_at`, `normalizations`, `observe_first_enabled`, `passive_config_direct_apply`, `passive_state_direct_apply` |
| `plane` | — | `methods`, `name` |
| `projection` | — | `edges`, `nodes`, `plane` |
| `projection_edge` | — | `from`, `id`, `to` |
| `projection_node` | — | `canonical_path`, `id`, `path` |
| `radio_device` | — | `device_class_address`, `device_connected`, `device_model`, `device_paired`, `firmware_version`, `group`, `hardware_identifier`, `instance`, `remote_control_address`, `slot_mode`, `zone_assignment` |
| `radio_device` | celsius | `room_temperature_c` |
| `radio_device` | count | `reception_strength` |
| `radio_device` | percent | `room_humidity_pct` |
| `response_schema` | — | `fields` |
| `schedule_config` | — | `has_temperature`, `max_slots`, `temp_slots` |
| `schedule_config` | celsius | `max_temp_c`, `min_temp_c` |
| `schedule_config` | minutes | `min_duration`, `time_resolution` |
| `schedule_day_program` | — | `slots`, `weekday` |
| `schedule_program` | — | `config`, `days`, `hc`, `slots_used`, `zone` |
| `schedule_status` | — | `programs` |
| `schedule_timer_slot` | celsius | `temperature_c` |
| `schedule_timer_slot` | decicelsius | `temperature_raw` |
| `schedule_timer_slot` | hours | `end_hour`, `start_hour` |
| `schedule_timer_slot` | minutes | `end_minute`, `start_minute` |
| `solar_status` | — | `function_mode`, `pump_active`, `solar_enabled` |
| `solar_status` | celsius | `collector_temperature_c`, `return_temperature_c` |
| `solar_status` | hours | `pump_hours` |
| `solar_status` | raw | `current_yield` |
| `system_config` | — | `adaptive_heating_curve_enabled`, `dhw_outdoor_bivalence_temperature_limit_bound`, `installer_access_code`, `installer_name`, `installer_phone_number` |
| `system_config` | celsius | `dhw_flow_temperature_setpoint_maximum`, `dhw_outdoor_bivalence_temperature_limit`, `heating_flow_temperature_setpoint_maximum_at_heat_pump_fault`, `heating_outdoor_alternative_temperature_limit`, `heating_outdoor_bivalence_temperature_limit` |
| `system_config` | date | `maintenance_date` |
| `system_config` | percent | `room_humidity_limit_maximum` |
| `system_config_bound` | — | `narrowed_only`, `profile`, `reason`, `source` |
| `system_config_bound` | celsius | `max_c`, `min_c` |
| `system_properties` | — | `functional_module_configuration_code`, `hydraulic_scheme_code` |
| `system_state` | — | `maintenance_active`, `system_off` |
| `system_state` | bar | `water_pressure` |
| `system_state` | celsius | `dhw_cylinder_bottom_temperature`, `dhw_cylinder_top_temperature`, `flow_temperature`, `outdoor_temperature`, `outdoor_temperature_daily_average` |
| `system_status` | — | `config`, `gateway_brand`, `gateway_vendor`, `properties`, `resource_id`, `state` |
| `time_program_slot` | celsius | `temperature_c` |
| `time_program_slot` | hours | `end_hour`, `start_hour` |
| `time_program_slot` | minutes | `end_minute`, `start_minute` |
| `time_program_slot_result` | — | `accepted`, `error_code`, `error_description`, `slot_index` |
| `time_program_write_result` | — | `error`, `slot_results`, `success` |
| `watch_summary` | — | `activation_counts`, `degraded`, `direct_apply_eligibility_classes`, `freshness_classes`, `inventory`, `last_updated_at` |
| `watch_summary_activation_counts` | — | `active_keys`, `catalog_descriptors`, `source_classes` |
| `watch_summary_class_count` | — | `class`, `count` |
| `watch_summary_degraded` | — | `active`, `compactor_degraded`, `pinned_budget_degraded`, `reasons`, `shadowing_enabled` |
| `watch_summary_inventory` | — | `evictable_entries`, `pin_classes`, `pinned_entries`, `state_classes`, `static_pinned_footprint`, `total_entries`, `write_confirm_pinned_active` |
| `zone` | — | `config`, `id`, `name`, `resource_id`, `state` |
| `zone_config` | — | `allowed_modes`, `associated_circuit`, `circuit_type`, `operating_mode`, `operation_mode_changeable`, `preset`, `quick_veto`, `room_temperature_zone_mapping`, `source_label` |
| `zone_config` | celsius | `target_temp_c`, `zone_room_temperature_setpoint_at_holiday`, `zone_room_temperature_setpoint_at_quick_veto` |
| `zone_config` | date | `zone_holiday_end_date`, `zone_holiday_start_date` |
| `zone_config` | hours | `zone_quick_veto_time` |
| `zone_config` | local clock time | `zone_holiday_end_clock_time`, `zone_holiday_start_clock_time` |
| `zone_config` | local date-time | `quick_veto_expiry` |
| `zone_state` | — | `hvac_action`, `zone_special_function_mode` |
| `zone_state` | celsius | `zone_room_temperature` |
| `zone_state` | percent | `heating_demand_pct`, `zone_room_humidity`, `zone_valve_position` |
