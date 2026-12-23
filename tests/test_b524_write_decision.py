"""The B524 attribute byte and description record are information, not a write permission."""
from pathlib import Path
import re

import pytest


ROOT = Path(__file__).resolve().parents[1]
B524 = ROOT / "protocols/vaillant/ebus-vaillant-b524.md"
ANCHOR = "ebus-vaillant-b524.md#22-common-read-response-header-0x02--0x06"

PERMISSION_WORDING = (
    r"(?i)permission to write is",
    r"(?i)writable through the B524 access flag",
    r"(?i)follow the access flag",
    r"(?i)bit 1 marks writable",
    r"(?i)access is the B524 access bit",
    r"(?i)where the device declares it writable",
    r"(?i)not user-(?:settable|configurable)",
    r"FLAGS=0x0[0-3] \((?:user|user-facing|technical|stable|volatile) R[WO]\)",
)

WRITE_PAGES = (
    "architecture/config-setter-mutation-surface.md",
    "architecture/zone-setpoint-semreg-cutover.md",
    "architecture/zone-mode-semreg-cutover.md",
    "architecture/dhw-setpoint-semreg-cutover.md",
    "architecture/dhw-mode-semreg-cutover.md",
    "architecture/vaillant-controller-qualification-v1.md",
)


def flat(path):
    return " ".join(path.read_text(encoding="utf-8").split())


def test_no_page_states_a_write_permission_from_the_device():
    pages = [
        page
        for folder, pattern in (("architecture", "*.md"), ("architecture/fixtures", "*.json"),
                                ("protocols/vaillant", "*.md"), ("api", "*.md"))
        for page in (ROOT / folder).rglob(pattern)
    ]
    assert pages
    found = [
        (page.relative_to(ROOT).as_posix(), wording)
        for page in pages
        for wording in PERMISSION_WORDING
        if re.search(wording, flat(page))
    ]
    assert not found


def test_the_referenced_section_calls_the_meaning_a_candidate():
    section = B524.read_text(encoding="utf-8").split(
        "### 2.2 Common read-response header (`0x02` / `0x06`)", 1)[1].split("\n### ", 1)[0]
    assert "The candidate bit names are `Visible` for bit 0 and `Read/Write` for bit 1" in " ".join(section.split())


@pytest.mark.parametrize("name", WRITE_PAGES)
def test_write_page_leaves_the_decision_to_the_regulator(name):
    text = flat(ROOT / name)
    assert ANCHOR in text
    assert "candidate meaning" in text
    assert "regulator" in text
    assert "the readback are the result" in text
    assert re.search(r"the write is allowed|the range is unknown and the setting remains", text)
