import inspect
import json
import os
import sys
from pathlib import Path

import pytest

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "desktop"))
SDK = Path(os.environ.get("EDGAR_AGENT_SDK") or Path(__file__).resolve().parents[2] / "Open-ERP-Agent-SDK" / "python")
sys.path.insert(1, str(SDK / "src"))

from edgar_desktop.app import markdown_segments  # noqa: E402
from edgar_desktop.docking import dock_rect  # noqa: E402
from edgar_desktop.tools import (  # noqa: E402
    SPECS, Toolbox, ToolError, load_tool_definitions, system_prompt, take_launch_pairing,
)

try:
    from open_erp_agent import AgentApiClient  # noqa: E402
except ImportError:
    AgentApiClient = None


def sdk_call(method, *args, **kwargs):
    """Fail, as the real client would, when Edgar calls an SDK method that doesn't exist or takes other arguments."""
    if AgentApiClient is not None:
        inspect.signature(getattr(AgentApiClient, method)).bind(None, *args, **kwargs)


class FakeClient:
    def __init__(self, endpoint):
        self.endpoint = endpoint
        self.calls = []

    def pair(self, code):
        return {
            "database_name": "Training snapshot",
            "capabilities": [
                "jobs.query", "blankets.query", "parts.open", "records.timestamps", "records.open",
                "contacts.query", "contacts.identities", "crystal_ball.parts", "documents.list", "documents.open",
                "orders.materials",
            ],
        }

    def open_part(self, **kwargs):
        sdk_call("open_part", **kwargs)
        self.calls.append(("open_part", kwargs))
        return {"opened": True}

    def query_record_timestamps(self, kind, **kwargs):
        sdk_call("query_record_timestamps", kind, **kwargs)
        self.calls.append(("query_record_timestamps", kind, kwargs))
        if kind == "part":
            return {"total": 2 if kwargs.get("customer") == "Acme Tooling" else 0, "records": []}
        return {"records": [{"number": "Q-7", "customer": "Acme", "record_ref": "quote-1"}]}

    def query_order_materials(self, number, **kwargs):
        sdk_call("query_order_materials", number, **kwargs)
        self.calls.append(("query_order_materials", number, kwargs))
        return {"lines": [{"part_number": "P-10", "quantity": 3}]}

    def query_contacts(self, name, **kwargs):
        sdk_call("query_contacts", name, **kwargs)
        self.calls.append(("query_contacts", name, kwargs))
        matches = {
            "ACM": {"resolution": {"status": "resolved", "customer": "Acme Tooling"},
                    "companies": [{"company": "Acme Tooling", "contact_code": "ACM", "inactive": False}]},
            "Ac": {"resolution": {"status": "ambiguous", "customer": None},
                   "companies": [{"company": "Acme Tooling", "contact_code": "ACM", "inactive": False}]},
            "unknown": {"resolution": {"status": "not_found", "customer": None}, "companies": []},
        }
        return matches[name]

    def query_blankets(self, po_number, **kwargs):
        sdk_call("query_blankets", po_number, **kwargs)
        self.calls.append(("query_blankets", po_number, kwargs))
        return {"records": [{"part_number": "P-10", "remaining_unreleased": 45}]}

    def open_record(self, kind, number, **kwargs):
        sdk_call("open_record", kind, number, **kwargs)
        self.calls.append(("open_record", kind, number, kwargs))
        return {"opened": True}

    def list_documents(self, kind, **kwargs):
        sdk_call("list_documents", kind, **kwargs)
        self.calls.append(("list_documents", kind, kwargs))
        return {"folder_found": True, "files": [{"path": "DRAWINGS/A1.pdf", "openable": True}]}

    def open_document(self, kind, path, **kwargs):
        sdk_call("open_document", kind, path, **kwargs)
        self.calls.append(("open_document", kind, path, kwargs))
        return {"opened": True, "path": path}

    def query_jobs(self, **kwargs):
        sdk_call("query_jobs", **kwargs)
        if kwargs.get("filters", {}).get("customer"):
            self.calls.append(("query_jobs", kwargs))
            return {"records": [], "total": 0}
        error = RuntimeError("expired")
        error.status = 401
        raise error

    def crystal_ball_parts(self, parts, **kwargs):
        sdk_call("crystal_ball_parts", parts, **kwargs)
        self.calls.append(("crystal_ball_parts", parts, kwargs))
        return {"parts": parts}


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


def test_po_materials_checks_customer_before_requesting_the_exact_release():
    toolbox = paired_toolbox()
    name = "query_open_erp_order_materials"
    args = {"number": "P-1", "customer": "ACM", "release_number": 2, "offset": 0}
    _, message = toolbox.confirmation(name, args)
    assert all(text in message for text in ("Training snapshot", "P-1", "release 2", "Contact Registry", "chat model"))
    assert json.loads(toolbox.execute(name, args))["lines"][0]["quantity"] == 3
    assert toolbox.client.calls == [
        ("query_contacts", "ACM", {"kind": "customer", "include_inactive": True, "identities_only": True}),
        ("query_order_materials", "P-1", {"customer": "Acme Tooling", "release_number": 2, "offset": 0}),
    ]


def test_supplier_page_confirms_the_catalog_url_and_reports_browser_failure(monkeypatch):
    toolbox = Toolbox()
    opened = []
    monkeypatch.setattr("edgar_desktop.tools.webbrowser.open_new_tab", lambda url: opened.append(url) or True)
    name = "open_supplier_part_page"
    args = {"supplier": "mmc", "supplier_part": "9083K47"}
    url = "https://www.mcmaster.com/9083K47/"
    assert url in toolbox.confirmation(name, args)[1]
    assert not opened
    with pytest.raises(ToolError, match="Desktop Edgar can open only"):
        toolbox.execute(name, {**args, "supplier": "https://example.com"})
    with pytest.raises(ToolError, match="catalog part number"):
        toolbox.execute(name, {**args, "supplier_part": "9083K47 >> 6FT"})
    assert json.loads(toolbox.execute(name, args))["url"] == url
    assert opened == [url]
    monkeypatch.setattr("edgar_desktop.tools.webbrowser.open_new_tab", lambda url: False)
    with pytest.raises(ToolError, match="did not open"):
        toolbox.execute(name, args)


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


def test_document_tools_name_the_record_and_file_and_send_only_folder_fields():
    toolbox = paired_toolbox()
    listing = {"kind": "job", "number": "9002", "job_ref": "job-1", "subfolder": "SCANS", "path": "x", "extra": "y"}
    title, message = toolbox.confirmation("list_open_erp_documents", listing)
    assert title == "List files in an Open ERP record's folder"
    assert "document folder of job job-1 on PO 9002, subfolder SCANS from Training snapshot" in message
    assert "shared with the chat model" in message
    assert '"openable": true' in toolbox.execute("list_open_erp_documents", listing)
    part = {"kind": "part", "build_ref": "b1", "part_number": "A1", "revision": "", "customer": "ACME",
            "path": "DRAWINGS/A1.pdf", "subfolder": "DRAWINGS"}
    title, message = toolbox.confirmation("open_open_erp_document", part)
    assert title == "Open a file from an Open ERP record's folder"
    assert message.startswith(
        "In Training snapshot, open DRAWINGS/A1.pdf from the document folder of part A1 revision (blank) for ACME "
        "with this computer's default program"
    )
    assert '"opened": true' in toolbox.execute("open_open_erp_document", part)
    assert toolbox.client.calls == [
        ("list_documents", "job", {"number": "9002", "job_ref": "job-1", "subfolder": "SCANS"}),
        ("open_document", "part", "DRAWINGS/A1.pdf",
         {"build_ref": "b1", "part_number": "A1", "revision": "", "customer": "ACME"}),
    ]


def test_customer_code_is_resolved_before_counting_saved_parts():
    toolbox = paired_toolbox()
    args = {"kind": "part", "timestamp": "created_at", "customer": "ACM", "last_days": 30}
    title, message = toolbox.confirmation("query_open_erp_record_timestamps", args)
    assert title == "Read Open ERP record timestamps"
    assert "Contact Registry" in message and "including inactive" in message
    result = json.loads(toolbox.execute("query_open_erp_record_timestamps", args))
    assert result["total"] == 2
    assert result["edgar_customer_resolution"][0]["used"] == "Acme Tooling"
    assert toolbox.client.calls == [
        ("query_contacts", "ACM", {"kind": "customer", "include_inactive": True, "identities_only": True}),
        ("query_record_timestamps", "part", {
            "timestamp": "created_at", "last_days": 30, "customer": "Acme Tooling",
        }),
    ]
    assert args["customer"] == "ACM"


@pytest.mark.parametrize("name", ["Ac", "unknown"])
def test_uncertain_customer_never_runs_the_record_search(name):
    toolbox = paired_toolbox()
    with pytest.raises(ToolError, match="No customer-filtered search was run"):
        toolbox.execute("query_open_erp_record_timestamps", {"kind": "part", "customer": name})
    assert len(toolbox.client.calls) == 1 and toolbox.client.calls[0][0] == "query_contacts"


def test_customer_search_as_entered_needs_explicit_confirmation_and_reports_scope():
    toolbox = paired_toolbox()
    args = {"kind": "part", "customer": "unknown", "search_customer_as_entered": True}
    assert "Use customer text as entered" in toolbox.confirmation("query_open_erp_record_timestamps", args)[1]
    result = json.loads(toolbox.execute("query_open_erp_record_timestamps", args))
    assert result["edgar_customer_resolution"][0]["mode"] == "as_entered"
    assert result["edgar_customer_resolution"][0]["registry_status"] == "not_found"
    assert toolbox.client.calls[1][2]["customer"] == "unknown"


def test_customer_resolution_handles_nested_filters_and_reuses_identity_for_parts():
    toolbox = paired_toolbox()
    args = {"filters": {"customer": "ACM", "status": "NEW"}}
    toolbox.execute("query_open_erp_jobs", args)
    assert toolbox.client.calls[-1][1]["filters"] == {"customer": "Acme Tooling", "status": "NEW"}
    assert args["filters"]["customer"] == "ACM"
    toolbox.client.calls.clear()
    parts = {"parts": [{"customer": "ACM", "part_number": "P-1"},
                       {"customer": "ACM", "part_number": "P-2"}]}
    toolbox.execute("get_open_erp_crystal_ball_numbers", parts)
    assert [call[0] for call in toolbox.client.calls] == ["query_contacts", "crystal_ball_parts"]
    assert all(part["customer"] == "Acme Tooling" for part in toolbox.client.calls[-1][1])


def test_customer_search_stops_when_registry_capability_is_missing():
    toolbox = paired_toolbox()
    toolbox.capabilities.remove("contacts.identities")
    with pytest.raises(ToolError, match="no customer search was run"):
        toolbox.execute("query_open_erp_record_timestamps", {"kind": "part", "customer": "ACM"})
    assert not toolbox.client.calls


def test_customer_literal_option_must_be_boolean_even_without_customer_filter():
    toolbox = paired_toolbox()
    with pytest.raises(ToolError, match="search_customer_as_entered must be a boolean"):
        toolbox.execute("query_open_erp_record_timestamps", {
            "kind": "part", "search_customer_as_entered": "yes",
        })
    assert not toolbox.client.calls


def test_identity_only_contact_lookup_requires_advertised_capability():
    toolbox = paired_toolbox()
    toolbox.capabilities.remove("contacts.identities")
    with pytest.raises(ToolError, match="no contact search was run"):
        toolbox.execute("query_open_erp_contacts", {"name": "ACM", "identities_only": True})
    with pytest.raises(ToolError, match="identities_only must be a boolean"):
        toolbox.execute("query_open_erp_contacts", {"name": "ACM", "identities_only": "yes"})
    assert not toolbox.client.calls
    toolbox.execute("query_open_erp_contacts", {"name": "ACM"})
    assert toolbox.client.calls == [("query_contacts", "ACM", {"kind": None, "include_inactive": False})]


def test_identity_response_with_unexpected_contact_details_is_not_shared():
    toolbox = paired_toolbox()
    toolbox.client.query_contacts = lambda *_args, **_kwargs: {
        "resolution": {"status": "resolved", "customer": "Acme Tooling"},
        "companies": [{"company": "Acme Tooling", "contact_code": "ACM", "email": "private@example.test"}],
    }
    with pytest.raises(ToolError, match="invalid Contact Registry identity response; no results were shared"):
        toolbox.execute("query_open_erp_contacts", {"name": "ACM", "identities_only": True})
    with pytest.raises(ToolError, match="invalid Contact Registry identity response; no results were shared"):
        toolbox.execute("query_open_erp_record_timestamps", {"kind": "part", "customer": "ACM"})


def test_blanket_tool_requests_confirmation_and_passes_filters():
    toolbox = paired_toolbox()
    args = {"po_number": "B-100", "customer": "ACM", "record_offset": 0, "line_offset": 500}
    title, message = toolbox.confirmation("query_open_erp_blankets", args)
    assert title == "Read Open ERP blanket releases"
    assert "Training snapshot" in message and "B-100" in message and "shared with the chat model" in message
    assert '"remaining_unreleased": 45' in toolbox.execute("query_open_erp_blankets", args)
    assert toolbox.client.calls == [
        ("query_contacts", "ACM", {"kind": "customer", "include_inactive": True, "identities_only": True}),
        ("query_blankets", "B-100", {"customer": "Acme Tooling", "record_offset": 0, "line_offset": 500}),
    ]
    toolbox.capabilities.remove("blankets.query")
    with pytest.raises(ToolError, match="does not offer this capability"):
        toolbox.execute("query_open_erp_blankets", args)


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


def test_unexpected_tool_error_is_reported_readably_and_keeps_the_connection():
    toolbox = paired_toolbox()
    toolbox.client.query_contacts = lambda name, *, kind=None, include_inactive=False: {}
    with pytest.raises(ToolError, match=r"internal error \(TypeError: .*identities_only.*out of step"):
        toolbox.execute("query_open_erp_jobs", {"filters": {"customer": "ACM"}})
    assert toolbox.connected


def test_fake_client_matches_the_agent_sdk():
    if AgentApiClient is None:
        pytest.skip(f"Open ERP Agent SDK not found at {SDK}; set EDGAR_AGENT_SDK to check the fake client against it.")
    for name in vars(FakeClient):
        if not name.startswith("_"):
            assert callable(getattr(AgentApiClient, name, None)), f"AgentApiClient has no {name}()"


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
