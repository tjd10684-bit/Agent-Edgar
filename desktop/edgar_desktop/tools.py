"""Edgar's Open ERP tools for the desktop window.

Tool names, model descriptions and input schemas come from the VS Code extension's
package.json, the personality from .github/agents/edgar.agent.md and the screen
guide from guide/, so both Edgars share one definition. This module has no AI
dependencies; brain.py turns these specs into Copilot SDK tools.
"""

from __future__ import annotations

import json
import os
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, MutableMapping

REPO_ROOT = Path(__file__).resolve().parents[2]
# Open ERP's Database > Start Assistant hands these to the program it launches.
ENDPOINT_VARIABLE = "OPEN_ERP_AGENT_ENDPOINT"
PAIRING_CODE_VARIABLE = "OPEN_ERP_AGENT_PAIRING_CODE"


def take_launch_pairing(environ: MutableMapping[str, str] = os.environ) -> tuple[str, str] | None:
    """Remove and return the pairing details Open ERP passed at launch, so child processes never inherit them."""
    endpoint = environ.pop(ENDPOINT_VARIABLE, "").strip()
    code = environ.pop(PAIRING_CODE_VARIABLE, "").strip()
    return (endpoint, code) if endpoint and code else None

MODULE_LABELS = {
    "part_builder": "Part Builder",
    "quote_builder": "Quote Builder",
    "po_builder": "PO Builder",
    "job_traveler": "Job Builder",
    "inspection_front_end": "Quality Builder",
    "invoicing": "Invoice Builder",
    "master_schedule": "Master Schedule",
    "crystal_ball": "Crystal Ball",
    "material_planner": "Material Planner",
    "time_tracker": "Time Tracker",
    "customer_registry": "Contact Registry",
    "sales": "Sales",
    "expense_tracker": "Expense Tracker",
    "finance": "Finance",
    "metrology_library": "Metrology Library",
    "material_certificates": "Material Certificates",
    "tooling_library": "Tooling Library",
}
SCREEN_GUIDE_LABELS = {"open_erp": "Open ERP main window", **MODULE_LABELS}

DESKTOP_NOTE = """

# This window

You are running in the Edgar desktop window docked beside Open ERP, not in VS Code.
Here you can read jobs, record timestamps, part steps, contacts, ordered-together
groups and Crystal Ball numbers, read the screen guide, and show modules, records,
parts and Crystal Ball filters in Open ERP. Every Open ERP tool asks the user
first. Step edits, Material Planner lines, saved PDFs, Gmail drafts and supplier pages aren't
available in this window yet; for those, say so and suggest Edgar in VS Code.
"""


class ToolError(RuntimeError):
    """A tool failure whose message is safe to show the model and the user."""


def _pick(source: dict, keys: tuple[str, ...]) -> dict:
    return {key: source[key] for key in keys if source.get(key) is not None}


def _parts(args: dict) -> list:
    parts = args.get("parts")
    return parts if isinstance(parts, list) else []


def _part_names(args: dict) -> str:
    parts = _parts(args)
    names = ", ".join(str(part.get("part_number", "")) for part in parts[:5] if isinstance(part, dict))
    return names + (", …" if len(parts) > 5 else "")


def describe_record(args: dict) -> str:
    builder = {"po": "PO Builder", "quote": "Quote Builder", "invoice": "Invoice Builder", "job": "Job Builder"}
    kind = {"po": "PO", "quote": "quote", "invoice": "invoice", "job": "PO"}.get(args.get("kind"), args.get("kind"))
    details = [
        args.get("customer") and f"customer {args['customer']}",
        args.get("release_number") and f"release {args['release_number']}",
        args.get("line_number") and f"line {args['line_number']}",
        args.get("part_number") and f"part {args['part_number']}",
        isinstance(args.get("revision"), str) and f"revision {args['revision'] or '(blank)'}",
    ]
    details = [detail for detail in details if detail]
    suffix = f" ({', '.join(details)})" if details else ""
    return f"{kind} {args.get('number') or '(unnumbered)'}{suffix} in {builder.get(args.get('kind'), 'its builder')}"


def read_screen_guide(module: str, root: Path = REPO_ROOT) -> str:
    if module not in SCREEN_GUIDE_LABELS:
        raise ToolError("Choose open_erp or an Open ERP module id; Employee Registry is not covered.")
    return (root / "guide" / f"{module}.md").read_text(encoding="utf-8")


def _crystal_ball_parts(args: dict, *, blank_revision: bool) -> list[dict]:
    result = []
    for part in _parts(args):
        if not isinstance(part, dict):
            continue
        if blank_revision:
            result.append({
                "customer": part.get("customer"),
                "part_number": part.get("part_number"),
                "revision": part.get("revision") or "",
            })
        else:
            body = {"part_number": part.get("part_number")}
            body.update({key: part[key] for key in ("revision", "customer") if isinstance(part.get(key), str)})
            result.append(body)
    return result


@dataclass(frozen=True)
class ToolSpec:
    name: str
    activity: str
    # None for local tools that need no Open ERP connection.
    capability: str | None = None
    title: str = ""
    # Returns the confirmation text from (args, database); None means no confirmation.
    confirm: Callable[[dict, str], str] | None = None
    run: Callable[[Any, dict], dict] | None = None


def _read(describe: Callable[[dict], str]) -> Callable[[dict, str], str]:
    return lambda args, database: (
        f"Read {describe(args)} from {database}? Results will be shared with the chat model."
    )


def _ordered_together_summary(a: dict) -> str:
    together = "same due date" if a.get("together") == "due_date" else "same PO"
    customer = f", customer {a['customer']}" if a.get("customer") else ""
    return (
        f"parts ordered together ({together}, at least {a.get('min_orders') or 3} times "
        f"in {a.get('years') or 3} years{customer})"
    )


def _crystal_ball_summary(a: dict) -> str:
    year = f" ({a['year']})" if a.get("year") else ""
    return f"Crystal Ball numbers for {_part_names(a)}{year}"


def _show_parts_confirmation(a: dict, database: str) -> str:
    count = len(_parts(a))
    return (
        f"Switch {database} to Crystal Ball, showing only {count} part{'' if count == 1 else 's'} "
        f"({_part_names(a)})? Nothing is changed, and Clear Filter restores the previous view."
    )


SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        name="get_open_erp_screen_guide",
        activity="Reading the screen guide",
    ),
    ToolSpec(
        name="query_open_erp_jobs",
        activity="Querying Open ERP jobs and schedule",
        capability="jobs.query",
        title="Read Open ERP jobs",
        confirm=_read(lambda a: f"job and schedule data (filters: {json.dumps(a.get('filters') or {})})"),
        run=lambda client, a: client.query_jobs(filters=a.get("filters") or {}, group_by=a.get("group_by") or None),
    ),
    ToolSpec(
        name="query_open_erp_record_timestamps",
        activity="Searching Open ERP record timestamps",
        capability="records.timestamps",
        title="Read Open ERP record timestamps",
        confirm=_read(lambda a: f"{a.get('kind') or 'selected'} record timestamps (search: {json.dumps(a)})"),
        run=lambda client, a: client.query_record_timestamps(
            a.get("kind"), **_pick(a, (
                "timestamp", "date_from", "date_to", "last_days", "order", "limit", "offset",
                "number", "customer", "part_number", "revision", "name", "employee",
            )),
        ),
    ),
    ToolSpec(
        name="get_open_erp_part_operations",
        activity="Reading Open ERP Part Builder steps",
        capability="parts.operations",
        title="Read Open ERP part operations",
        confirm=_read(lambda a: f"Part Builder steps for {json.dumps(a.get('part_number') or '')}"),
        run=lambda client, a: client.part_operations(
            a.get("part_number"),
            revision=a["revision"] if isinstance(a.get("revision"), str) else None,
            customer=a.get("customer") or None,
        ),
    ),
    ToolSpec(
        name="query_open_erp_contacts",
        activity="Looking up contacts in the Contact Registry",
        capability="contacts.query",
        title="Read Open ERP contacts",
        confirm=_read(lambda a: f"Contact Registry emails and phone numbers matching {json.dumps(a.get('name') or '')}"),
        run=lambda client, a: client.query_contacts(
            a.get("name"), kind=a.get("kind") or None, include_inactive=bool(a.get("include_inactive")),
        ),
    ),
    ToolSpec(
        name="get_open_erp_parts_ordered_together",
        activity="Finding parts that customers order together",
        capability="parts.ordered_together",
        title="Find Open ERP parts ordered together",
        confirm=_read(_ordered_together_summary),
        run=lambda client, a: client.ordered_together(**_pick(
            a, ("years", "min_orders", "together", "pairs_only", "customer", "part_number", "limit"),
        )),
    ),
    ToolSpec(
        name="get_open_erp_crystal_ball_numbers",
        activity="Reading Crystal Ball stock and forecast numbers",
        capability="crystal_ball.parts",
        title="Read Crystal Ball numbers",
        confirm=_read(_crystal_ball_summary),
        run=lambda client, a: client.crystal_ball_parts(
            _crystal_ball_parts(a, blank_revision=False), year=a.get("year") or None,
        ),
    ),
    ToolSpec(
        name="open_open_erp_module",
        activity="Switching Open ERP to the module",
        capability="modules.open",
        title="Open an Open ERP module",
        confirm=lambda a, database: (
            f"Switch {database} to {MODULE_LABELS.get(a.get('module'), a.get('module'))}? "
            "Nothing is changed, and work open in other modules stays as it is."
        ),
        run=lambda client, a: client.open_module(a.get("module")),
    ),
    ToolSpec(
        name="open_open_erp_record",
        activity="Opening the record in Open ERP",
        capability="records.open",
        title="Open an Open ERP record",
        confirm=lambda a, database: (
            f"In {database}, open {describe_record(a)}? "
            "Nothing is changed; the builder may ask before discarding unsaved work."
        ),
        run=lambda client, a: client.open_record(
            a.get("kind"), a.get("number"),
            **_pick(a, ("customer", "release_number", "line_number", "part_number", "revision", "record_ref")),
        ),
    ),
    ToolSpec(
        name="open_open_erp_part",
        activity="Opening the part in Part Builder",
        capability="parts.open",
        title="Open this part in Open ERP",
        confirm=lambda a, database: (
            f"Switch {database} to Part Builder on {a.get('part_number')} "
            f"(revision {a.get('revision') or '(blank)'}, customer {a.get('customer')})? "
            "Part Builder may prompt before discarding unsaved changes."
        ),
        run=lambda client, a: client.open_part(
            build_ref=a.get("build_ref"), part_number=a.get("part_number"),
            revision=a.get("revision"), customer=a.get("customer"),
        ),
    ),
    ToolSpec(
        name="show_open_erp_parts_in_crystal_ball",
        activity="Showing the parts in Crystal Ball",
        capability="crystal_ball.show_parts",
        title="Show parts in Crystal Ball",
        confirm=_show_parts_confirmation,
        run=lambda client, a: client.show_crystal_ball_parts(
            _crystal_ball_parts(a, blank_revision=True), label=a.get("label") or None,
        ),
    ),
)
SPECS_BY_NAME = {spec.name: spec for spec in SPECS}


def load_tool_definitions(manifest: Path = REPO_ROOT / "package.json") -> list[dict]:
    """Model-facing name, description and JSON schema for each desktop tool, from package.json."""
    entries = json.loads(manifest.read_text(encoding="utf-8"))["contributes"]["languageModelTools"]
    by_name = {entry["name"]: entry for entry in entries}
    missing = [spec.name for spec in SPECS if spec.name not in by_name]
    if missing:
        raise RuntimeError(f"package.json has no tool entry for: {', '.join(missing)}")
    return [
        {
            "name": spec.name,
            "description": by_name[spec.name]["modelDescription"],
            "parameters": by_name[spec.name].get("inputSchema") or {"type": "object", "properties": {}},
        }
        for spec in SPECS
    ]


def system_prompt(agent_file: Path = REPO_ROOT / ".github" / "agents" / "edgar.agent.md") -> str:
    """Edgar's personality without its VS Code front matter, plus notes about this window."""
    text = agent_file.read_text(encoding="utf-8")
    if text.startswith("---"):
        end = text.find("\n---", 3)
        if end != -1:
            text = text[end + 4:]
    return text.strip() + DESKTOP_NOTE


class Toolbox:
    """Runs desktop tools against one paired Open ERP window."""

    def __init__(self, client_factory: Callable[[str], Any] | None = None, root: Path = REPO_ROOT):
        self._client_factory = client_factory
        self._root = root
        self.client = None
        self.database: str | None = None
        self.capabilities: list[str] = []

    @property
    def connected(self) -> bool:
        return self.client is not None

    def pair(self, endpoint: str, code: str) -> dict:
        factory = self._client_factory
        if factory is None:
            from open_erp_agent import AgentApiClient

            factory = lambda url: AgentApiClient(url, timeout=30.0)
        client = factory(endpoint)
        info = client.pair(code)
        self.client = client
        self.database = info.get("database_name") or "the paired Open ERP database"
        self.capabilities = list(info.get("capabilities") or [])
        return info

    def disconnect(self) -> None:
        client, self.client = self.client, None
        self.database = None
        self.capabilities = []
        if client is not None:
            client.disconnect()

    def confirmation(self, name: str, args: dict) -> tuple[str, str] | None:
        """The (title, message) to ask before running a tool, or None when it needs no confirmation."""
        spec = SPECS_BY_NAME.get(name)
        if spec is None or spec.confirm is None:
            return None
        return spec.title, spec.confirm(args if isinstance(args, dict) else {},
                                        self.database or "the paired Open ERP database")

    def activity(self, name: str, args: dict) -> str:
        if name == "get_open_erp_screen_guide" and isinstance(args, dict):
            return f"Reading the {SCREEN_GUIDE_LABELS.get(args.get('module'), 'Open ERP')} screen guide"
        spec = SPECS_BY_NAME.get(name)
        return spec.activity if spec else f"Running {name}"

    def execute(self, name: str, args: dict) -> str:
        """Run a tool and return the text for the model; raises ToolError with a readable message."""
        spec = SPECS_BY_NAME.get(name)
        if spec is None:
            raise ToolError(f"Edgar's desktop window has no tool named {name}.")
        args = args if isinstance(args, dict) else {}
        if spec.capability is None:
            return read_screen_guide(args.get("module"), self._root)
        if self.client is None:
            raise ToolError("Edgar isn't connected to Open ERP. Click Connect and pair with Open ERP first.")
        if self.capabilities and spec.capability not in self.capabilities:
            raise ToolError(
                "The paired Open ERP does not offer this capability. Update and restart Open ERP, then reconnect Edgar."
            )
        try:
            result = spec.run(self.client, args)
        except ValueError as error:
            raise ToolError(str(error)) from error
        except Exception as error:
            if getattr(error, "status", None) == 401:
                self.client = None
                self.database = None
                raise ToolError(
                    "The API session expired or was disconnected. Restart Agent API in Open ERP, then connect Edgar again."
                ) from error
            if type(error).__name__ == "AgentApiError":
                raise ToolError(str(error)) from error
            raise
        return json.dumps(result)
