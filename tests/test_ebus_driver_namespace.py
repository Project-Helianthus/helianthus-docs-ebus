"""Check the documented eBUS member names against the reviewed inventory."""

from collections import Counter
from pathlib import Path
import re

ROOT = Path(__file__).resolve().parents[1]
PAGE = ROOT / "api" / "ebus-driver-namespace.md"

QUERY_MEMBERS = """
adapter_hardware_info boiler_status bus_identification_evidence
bus_messages bus_periodicity bus_protocol_specimens bus_summary circuits
cylinders device devices dhw energy_totals fm5_interpretation fm5_semantic_mode
legacy_controller radio_devices schedules solar system
vaillant_regulator_capability watch_summary zones
""".split()

METHODS = {
    "Instance methods": """
        invoke set_boiler_config set_system_config set_circuit_config
        set_zone_config set_zone_time_program set_dhw_time_program
        set_circulation_time_program set_silent_time_program standard_services
        standard_commands standard_command standard_decode standard_responder_capability
        vaillant_capabilities vaillant_errors vaillant_errors_history vaillant_error_history
        vaillant_service_current vaillant_service_history vaillant_live_monitor
        vaillant_live_monitor_session explorer_scan_start explorer_scan_status
        explorer_scan_results explorer_scan_cancel explorer_read explorer_identification
        record_device devices_without_profile
    """,
    "Device methods": """
        retained_registers decode_vaillant_catalogue decode_b517_local_guard
        vendor_observations write_legacy_symbolic set_installer_phone_number
        maximum_heating_flow_temperature_setpoint maximum_dhw_flow_temperature_setpoint
        heating_partial_load_power dhw_partial_load_power set_circulation_pump
        set_diverter_valve set_heating_pump set_accessory_relays read_power_limits
        set_io_expander set_module_outputs set_module_mixer
    """,
    "Controller and schedule methods": """
        set_system_config ebus_v1_semantic_system_set_config set_circuit_config
        set_zone_config ebusreg.operation.frost_protection_delay_time
        ebusreg.operation.circuit_frost_protection_mode
        ebus_v1_semantic_schedules_set_zone_time_program
        ebus_v1_semantic_schedules_set_dhw_time_program
        ebus_v1_semantic_schedules_set_circulation_time_program
        ebus_v1_semantic_schedules_set_silent_time_program
    """,
    "Named controller settings": """
        thermal.operation.set_temperature ebusreg.operation.zone_operating_mode
        ebusreg.operation.zone_quick_veto_temperature ebusreg.operation.zone_quick_veto_duration
        ebusreg.operation.zone_holiday_setpoint ebusreg.operation.zone_setback_temperature
        ebusreg.operation.zone_holiday_start_date ebusreg.operation.zone_holiday_end_date
        ebusreg.operation.zone_holiday_start_clock_time ebusreg.operation.zone_holiday_end_clock_time
        ebusreg.operation.circuit_heating_curve_factor
        ebusreg.operation.circuit_flow_temperature_setpoint_maximum
        ebusreg.operation.circuit_flow_temperature_setpoint_minimum
        ebusreg.operation.heating_circuit_outdoor_temperature_limit_maximum
        ebusreg.operation.circuit_room_temperature_influence_mode
        ebusreg.operation.circuit_cooling_enabled ebusreg.operation.dhw_outdoor_bivalence_temperature_limit
        ebusreg.operation.room_humidity_limit_maximum ebusreg.operation.adaptive_heating_curve_enabled
        ebusreg.operation.heating_outdoor_bivalence_temperature_limit
        ebusreg.operation.heating_flow_temperature_setpoint_maximum_at_heat_pump_fault
        ebusreg.operation.dhw_flow_temperature_setpoint_maximum ebusreg.operation.maintenance_date
        ebusreg.operation.installer_name ebusreg.operation.installer_phone_number
        ebusreg.operation.installer_access_code thermal.operation.set_dhw_mode
        ebusreg.operation.dhw_temperature_setpoint thermal.operation.set_mode
    """,
    "Vendor commands": """
        parameter_write reset_notifications fan_mode_temporary fan_mode_persistent factory_reset
        burner_status modulation_actual heat_request_status boiler_setpoint_transfer solar_status
        solar_pump solar_power service_parameter_write date_time memory_write
    """,
}


def table_rows(heading: str) -> list[list[str]]:
    sections = re.split(r"^#{2,3} (.+)$", PAGE.read_text(encoding="utf-8"), flags=re.M)
    body = sections[sections.index(heading) + 1]
    return [
        [cell.strip() for cell in line[1:-1].split("|")]
        for line in body.splitlines()
        if line.startswith("| `")
    ]


def test_query_members_match_the_inventory() -> None:
    documented = Counter(row[0] for row in table_rows("Query members"))
    assert documented == Counter(f"`query.{name}`" for name in QUERY_MEMBERS)


def test_methods_match_the_inventory_in_each_scope() -> None:
    for heading, names in METHODS.items():
        rows = table_rows(heading)
        assert Counter(row[0] for row in rows) == Counter(f"`{name}`" for name in names.split()), heading
        width = 3 if heading in {"Named controller settings", "Vendor commands"} else 4
        assert all(len(row) == width and all(row) for row in rows), heading


def test_namespace_page_is_indexed_and_local_links_resolve() -> None:
    index = PAGE.with_name("index.md").read_text(encoding="utf-8")
    assert re.search(r"\]\(ebus-driver-namespace\.md\)", index)
    for target in re.findall(r"\]\(([^)#]+)(?:#[^)]*)?\)", PAGE.read_text(encoding="utf-8")):
        if "://" not in target:
            assert (PAGE.parent / target).is_file(), target


def test_partial_load_settings_keep_their_unit_unresolved() -> None:
    names = ("`heating_partial_load_power`", "`dhw_partial_load_power`")
    methods = {row[0]: row[1] for row in table_rows("Device methods")}
    for name in names:
        assert "unresolved (kW or %)" in methods[name], name
    records = [
        row for row in table_rows("Query and result record fields")
        if any(name in row[2] for name in names)
    ]
    assert records and all(row[1].startswith("unresolved (kW or %)") for row in records)
    text = " ".join(PAGE.read_text(encoding="utf-8").split())
    assert "partial-load settings (`0x0704` and `0x0804`) is unresolved" in text
    assert "partial-load power in kW" not in text
