import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))

from edgar_desktop.app import markdown_segments  # noqa: E402
from edgar_desktop.docking import dock_rect  # noqa: E402
from edgar_desktop.tools import (  # noqa: E402
    SPECS, Toolbox, ToolError, load_tool_definitions, system_prompt, take_launch_pairing,
)


class FakeClient:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.calls = []

    def pair(self, code):
        return {
            "database_name": "Training snapshot",
            "capabilities": ["jobs.query", "parts.open", "records.timestamps", "records.open"],
        }

    def open_part(self, **kwargs):
        self.calls.append(("open_part", kwargs))
        return {"opened": True}

    def query_record_timestamps(self, kind, **kwargs):
        self.calls.append(("query_record_timestamps", kind, kwargs))
        return {"records": [{"number": "Q-7", "customer": "Acme", "record_ref": "quote-1"}]}

    def open_record(self, kind, number, **kwargs):
        self.calls.append(("open_record", kind, number, kwargs))
        return {"opened": True}

    def query_jobs(self, **kwargs):
        error = RuntimeError("expired")
        error.status = 401
        raise error


def paired_toolbox():
    toolbox = Toolbox(client_factory=FakeClient)
    toolbox.pair("http://127.0.0.1:5000", "code")
    return toolbox


def test_every_desktop_tool_uses_the_vs_code_manifest_entry():
    definitions = load_tool_definitions()
    assert [d["name"] for d in definitions] == [spec.name for spec in SPECS]
    assert all(d["description"] and d["parameters"]["type"] == "object" for d in definitions)


def test_system_prompt_drops_front_matter_and_describes_the_window():
    prompt = system_prompt()
    assert not prompt.startswith("---") and "name: Edgar" not in prompt
    assert prompt.startswith("# Role and voice") and "# This window" in prompt
    assert "can't read the inspection workbook" in prompt
    assert "safety glasses" in prompt


def test_open_erp_tools_need_a_connection_but_the_screen_guide_does_not():
    toolbox = Toolbox(client_factory=FakeClient)
    assert "Part Builder" in toolbox.execute("get_open_erp_screen_guide", {"module": "part_builder"})
    with pytest.raises(ToolError, match="isn't connected"):
        toolbox.execute("open_open_erp_part", {"part_number": "A1"})
    for module in ("employee_registry", "../package", "_template"):
        with pytest.raises(ToolError):
            toolbox.execute("get_open_erp_screen_guide", {"module": module})


def test_paired_tool_passes_only_its_fields_and_confirms_first():
    toolbox = paired_toolbox()
    args = {"build_ref": "b1", "part_number": "A1", "revision": "", "customer": "ACME", "extra": "ignored"}
    title, message = toolbox.confirmation("open_open_erp_part", args)
    assert title == "Open this part in Open ERP"
    assert "Training snapshot" in message and "revision (blank)" in message
    assert toolbox.confirmation("get_open_erp_screen_guide", {"module": "open_erp"}) is None
    assert toolbox.execute("open_open_erp_part", args) == '{"opened": true}'
    assert toolbox.client.calls == [
        ("open_part", {"build_ref": "b1", "part_number": "A1", "revision": "", "customer": "ACME"}),
    ]


def test_timestamp_tool_confirms_read_and_can_open_the_selected_record():
    toolbox = paired_toolbox()
    args = {"kind": "quote", "timestamp": "created_at", "last_days": 5, "revision": "", "extra": "ignored"}
    title, message = toolbox.confirmation("query_open_erp_record_timestamps", args)
    assert title == "Read Open ERP record timestamps"
    assert "Training snapshot" in message and "quote" in message and "shared with the chat model" in message
    assert '"record_ref": "quote-1"' in toolbox.execute("query_open_erp_record_timestamps", args)
    record = {"kind": "quote", "number": "Q-7", "customer": "Acme", "record_ref": "quote-1"}
    assert "quote Q-7" in toolbox.confirmation("open_open_erp_record", record)[1]
    assert toolbox.execute("open_open_erp_record", record) == '{"opened": true}'
    assert toolbox.client.calls == [
        ("query_record_timestamps", "quote", {"timestamp": "created_at", "last_days": 5, "revision": ""}),
        ("open_record", "quote", "Q-7", {"customer": "Acme", "record_ref": "quote-1"}),
    ]
    assert "quote (unnumbered)" in toolbox.confirmation(
        "open_open_erp_record", {"kind": "quote", "number": "", "record_ref": "draft-1"},
    )[1]


def test_missing_capability_and_expired_session_give_readable_errors():
    toolbox = paired_toolbox()
    with pytest.raises(ToolError, match="does not offer this capability"):
        toolbox.execute("open_open_erp_module", {"module": "sales"})
    toolbox.capabilities.remove("records.timestamps")
    with pytest.raises(ToolError, match="does not offer this capability"):
        toolbox.execute("query_open_erp_record_timestamps", {"kind": "quote"})
    assert not toolbox.client.calls
    with pytest.raises(ToolError, match="expired"):
        toolbox.execute("query_open_erp_jobs", {})
    assert not toolbox.connected


def test_launch_pairing_is_taken_out_of_the_environment():
    environ = {"OPEN_ERP_AGENT_ENDPOINT": "http://127.0.0.1:5123", "OPEN_ERP_AGENT_PAIRING_CODE": "code", "PATH": "x"}
    assert take_launch_pairing(environ) == ("http://127.0.0.1:5123", "code")
    assert environ == {"PATH": "x"}
    assert take_launch_pairing({"OPEN_ERP_AGENT_ENDPOINT": "http://127.0.0.1:5123"}) is None


def test_window_follows_open_erp_light_and_dark_mode(tmp_path, monkeypatch):
    import json
    import tkinter as tk

    from edgar_desktop.theme import ThemeFollower
    from qms_common.theme import PALETTES

    monkeypatch.setenv("APPDATA", str(tmp_path))
    preferences = tmp_path / "Open ERP" / "preferences.json"
    preferences.parent.mkdir()
    preferences.write_text(json.dumps({"theme": "dark"}), encoding="utf-8")
    root = tk.Tk()
    try:
        seen = []
        follower = ThemeFollower(root, seen.append)
        assert root.cget("background") == PALETTES["dark"]["bg"] and seen == [PALETTES["dark"]]
        preferences.write_text(json.dumps({"theme": "light"}), encoding="utf-8")
        follower.check()
        assert root.cget("background") == PALETTES["light"]["bg"] and seen[-1] == PALETTES["light"]
    finally:
        root.destroy()


def test_dock_rect_goes_beside_open_erp_or_inside_its_right_edge():
    work = (0, 0, 1920, 1040)
    assert dock_rect((100, 50, 1300, 850), work, 440) == ((1300, 50, 1740, 850), True)
    assert dock_rect((0, 0, 1920, 1040), work, 440) == ((1480, 0, 1920, 1040), False)


def test_markdown_segments_render_bold_code_bullets_and_links():
    segments = markdown_segments("## Steps\n- Open **Part Builder** and click `Open...`\nSee [guide](http://x)")
    assert ("Steps\n", ("heading",)) in segments
    assert ("• ", ()) in segments
    assert ("Part Builder", ("bold",)) in segments
    assert ("Open...", ("code",)) in segments
    assert "".join(text for text, _ in segments) == "Steps\n• Open Part Builder and click Open...\nSee guide\n"
