"""Checks of the product evidence for the B509 boiler flow temperature.

The boiler register map keeps three sources apart and states a candidate layout
of the reply data. These tests recompute the documented values from the bytes,
and keep the exclusions, the set point, the return temperature and the evidence
grade where the evidence leaves them.
"""

import csv
import json
import re
from pathlib import Path

import pytest

ROOT = Path(__file__).resolve().parents[1]
VAILLANT = ROOT / "protocols" / "vaillant"
BOILER_MAP = VAILLANT / "ebus-vaillant-b509-boiler-register-map.md"
CORRESPONDENCE = VAILLANT / "fixtures" / "b509-register-name-correspondence.csv"
MAPPING = ROOT / "architecture" / "boiler-temperature-semreg-mapping.md"
QUALIFICATION = ROOT / "architecture" / "fixtures" / "vaillant-controller-qualification-v1.json"

EVIDENCE = "## Product evidence for `0x1800`"
REPLACEMENT = bytes.fromhex("0080")
FLOW = ("boiler", "0D", "0x1800")


def _section(path: Path, heading: str) -> str:
    lines = path.read_text(encoding="utf-8").splitlines()
    level = heading.split(" ", 1)[0]
    body = []
    for line in lines[lines.index(heading) + 1 :]:
        if re.match(rf"#{{1,{len(level)}}} ", line):
            break
        body.append(line)
    return "\n".join(body)


def _table(text: str, first_header: str) -> list[list[str]]:
    lines = text.splitlines()
    start = next(i for i, line in enumerate(lines) if line.startswith(f"| {first_header} |"))
    rows = []
    for line in lines[start + 2 :]:
        if not line.startswith("|"):
            break
        rows.append([cell.strip() for cell in line.strip().strip("|").split("|")])
    return rows


def _data2c(data: bytes) -> float | None:
    assert len(data) == 2
    if data == REPLACEMENT:
        return None
    return int.from_bytes(data, "little", signed=True) / 16


def _source(kind: str) -> list[str]:
    rows = [row for row in _table(_section(BOILER_MAP, EVIDENCE), "Source") if row[0].startswith(kind)]
    assert len(rows) == 1, kind
    return rows[0]


def _fixture() -> dict[tuple[str, str, str], dict[str, str]]:
    with CORRESPONDENCE.open(encoding="utf-8", newline="") as handle:
        return {
            (row["device_class"], row["operation"], row["selector"]): row
            for row in csv.DictReader(handle)
        }


def test_manufacturer_source_covers_the_product_and_the_display_only() -> None:
    assert "article number 0010015667" in " ".join(_section(BOILER_MAP, EVIDENCE).split())
    source, states, missing = _source("Manufacturer")
    assert "0020177780_04" in source
    assert "#page=8)" in source and "#page=38)" in source
    assert "d.40" in states and "d.41 as the return temperature" in states
    for wire_fact in ("18 00", "DATA2c", "E6 02", "BAI00", "status byte"):
        assert wire_fact not in states, wire_fact
    for gap in ("selector", "reply width", "codec"):
        assert gap in missing, gap


def test_product_is_named_by_family_and_article_number_only() -> None:
    section = re.sub(r"\]\([^)\s]+\)", "]", _section(BOILER_MAP, EVIDENCE))
    text = " ".join(section.split())
    assert "one gas boiler of the AWB ThermoMaster family, article number 0010015667." in text
    # An output size with a variant letter, or a country variant, names a model.
    assert not re.findall(r"\b\d{2}-[A-Z]\b|\([A-Z]-[A-Z]{2}\)", text)


def test_field_report_and_community_profile_stay_separate_sources() -> None:
    _, report, report_gap = _source("Field report")
    for fact in ("`BAI00`", "SW 0707", "HW 1303", "`E6 02 00`", "`0D 18 00`"):
        assert fact in report, fact
    assert "DATA2c" not in report and "sensor status" not in report
    for gap in ("complete exchange", "reply form", "d.40 reading"):
        assert gap in report_gap, gap

    source, profile, profile_gap = _source("Community profile")
    assert "bai.0010021901_inc.tsp" in source
    assert "`18 00`" in profile and "`DATA2c`" in profile and "sensor status byte" in profile
    assert profile_gap.startswith("A manufacturer definition")


def test_documented_data_bytes_decode_to_the_stated_values() -> None:
    rows = _table(_section(BOILER_MAP, EVIDENCE), "Data bytes")
    seen = {}
    for data_cell, origin, temperature, status in rows:
        data = bytes.fromhex(data_cell.strip("`"))
        seen[data] = origin
        if len(data) == 2:
            assert status == "absent" and temperature.startswith("not established"), data_cell
            continue
        assert len(data) == 3, data_cell
        assert status == f"`{data[2]:02X}`", data_cell
        value = _data2c(data[:2])
        if data[2]:
            assert temperature.startswith("not established"), data_cell
        elif value is None:
            assert temperature == "none, replacement value", data_cell
        else:
            assert temperature == f"{value:g} °C", data_cell
    assert [data for data, origin in seen.items() if origin == "reported"] == [bytes.fromhex("E60200")]
    assert {bytes.fromhex(x) for x in ("000000", "F0FF00", "008000", "E60201", "E602")} == {
        data for data, origin in seen.items() if origin == "synthetic"
    }


def test_the_reported_sample_does_not_prove_the_status_boundary() -> None:
    # A zero last byte leaves both readings equal; a non-zero one separates them.
    sample, other = bytes.fromhex("E60200"), bytes.fromhex("E60201")
    assert int.from_bytes(sample, "little", signed=True) / 16 == _data2c(sample[:2]) == 46.375
    assert int.from_bytes(other, "little", signed=True) / 16 != _data2c(other[:2])
    text = " ".join(_section(BOILER_MAP, EVIDENCE).split())
    assert "One sample does not prove this layout." in text
    assert "**Hypothesis**, for this product only" in text


@pytest.mark.parametrize(
    "key",
    (
        ("heat_pump", "0D", "0x1800"),
        ("heat_pump_interface_unit", "0D", "0x1800"),
        ("boiler", "0E", "0x1800"),
        ("boiler", "0D", "0x0018"),
        ("boiler", "0D", "0x3900"),
    ),
)
def test_flow_identity_holds_only_for_the_complete_key(key: tuple[str, str, str]) -> None:
    rows = _fixture()
    assert rows[FLOW]["name"] == "flow_temperature"
    assert key not in rows or rows[key]["name"] != "flow_temperature"


def test_set_point_and_return_are_not_the_measured_flow() -> None:
    rows = _fixture()
    assert rows[("boiler", "0D", "0x3900")]["name"] == "flow_temperature_setpoint"
    assert [key for key, row in rows.items() if row["name"] == "flow_temperature"] == [FLOW]
    boiler = [row for row in rows.values() if row["device_class"] == "boiler"]
    assert not [row for row in boiler if "return" in row["name"] or "d.41" in row["vaillant_friendly_name"]]
    returned = [row for row in _table(MAPPING.read_text(encoding="utf-8"), "Existing boiler field")
                if row[0].startswith("Return")]
    assert len(returned) == 1
    assert "**Unknown**" in returned[0][1] and returned[0][3].startswith("No value is published")


def test_scope_excludes_other_boilers_and_heat_pumps() -> None:
    text = " ".join(_section(BOILER_MAP, EVIDENCE).split())
    assert "**Other boilers are not covered.** `BAI00` names the boiler class, not a product" in text
    assert "**Heat pumps are excluded** (`EHP00`, `HMU`)" in text

    contract = json.loads(QUALIFICATION.read_text(encoding="utf-8"))
    target = contract["boiler_target"]
    assert (target["level"], target["hardware_test_record"]) == ("declared", None)
    assert target["evidence_grade"] == target["flow_row"]["evidence_grade"] == "Hypothesis"
    outcomes = {row["id"]: row["expect"]["outcome"] for row in contract["vectors"]}
    for vector in ("heat_pump_EHP00", "heat_pump_HMU00"):
        assert outcomes[vector] == "reject_heat_pump_collision", vector


def test_mapping_page_keeps_the_two_byte_rule_apart_from_the_report() -> None:
    text = " ".join(_section(MAPPING, "### Reported three-byte reply data").split())
    assert "then exactly two value bytes" in text
    assert "or three bytes without an echo, publish no element" in text
    assert "does not evaluate the status" in text
    assert "does not say which echo" in text
    assert "The report qualifies no boiler" in text
    flow = [row for row in _table(MAPPING.read_text(encoding="utf-8"), "Existing boiler field")
            if row[0].startswith("Flow")]
    assert len(flow) == 1 and "Native meaning **Hypothesis**" in flow[0][1]


def test_value_rules_table_decodes_as_stated() -> None:
    decoded = {}
    for data_cell, meaning in _table(_section(MAPPING, "## Value rules"), "Value bytes"):
        if not data_cell.startswith("`"):
            continue
        data = bytes.fromhex(data_cell.strip("`"))
        value = _data2c(data)
        decoded[data] = value
        expected = "Replacement value; no update" if value is None else f"`{value:.10g} °C`"
        assert meaning.startswith(expected), data_cell
    assert decoded[REPLACEMENT] is None
    assert decoded[bytes.fromhex("C0F9")] == -100
