"""Edgar's Open ERP tools for the desktop window.

Tool names, model descriptions and input schemas come from the VS Code extension's
package.json, the personality from .github/agents/edgar.agent.md and the screen
guide from guide/, so both Edgars share one definition. This module has no AI
dependencies; brain.py turns these specs into Copilot SDK tools.
"""

from __future__ import annotations

import json
import os
import re
import webbrowser
from copy import deepcopy
from dataclasses import dataclass
from pathlib import Path
from typing import Any, Callable, Literal, MutableMapping
from urllib.parse import quote, urlsplit

from .approvals import LOCAL, READ, SHOW, WEB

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
Here you can read jobs, blanket releases, saved PO materials, record timestamps, part steps, contacts, ordered-together
groups and Crystal Ball numbers, read the screen guide, show modules, records,
parts and Crystal Ball filters in Open ERP, and list and open the files in a saved part, PO, job
or customer's document folder. Every Open ERP tool asks the user
first. You can also open supported supplier pages after confirmation, but cannot read them or add items to a cart.
Step edits, Material Planner lines, saved quote and invoice PDFs in File Explorer, and Gmail
drafts aren't available in this window yet; for those, say so and suggest Edgar in VS Code.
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


DOCUMENT_FOLDER_KEYS = (
    "build_ref", "number", "customer", "release_number", "line_number", "part_number", "revision", "record_ref", "job_ref",
)


def describe_document_folder(args: dict) -> str:
    kind = args.get("kind")
    if kind == "customer":
        return f"customer {args.get('customer')}"
    if kind == "part":
        return f"part {args.get('part_number')} revision {args.get('revision') or '(blank)'} for {args.get('customer')}"
    details = [
        args.get("customer") and f"customer {args['customer']}",
        args.get("release_number") and f"release {args['release_number']}",
        args.get("line_number") and f"line {args['line_number']}",
        args.get("part_number") and f"part {args['part_number']}",
        isinstance(args.get("revision"), str) and f"revision {args['revision'] or '(blank)'}",
    ]
    details = [detail for detail in details if detail]
    suffix = f" ({', '.join(details)})" if details else ""
    if kind == "job":
        job = f"job {args['job_ref']}" if args.get("job_ref") else "the job"
        return f"{job} on PO {args.get('number')}{suffix}"
    return f"PO {args.get('number')}{suffix}"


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
    customer_scope: Literal["customer", "filters", "parts"] | None = None
    # Approval kind from approvals.py: whether the tool asks and how long an approval may be remembered.
    # None asks every time.
    approval: str | None = None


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


def _supplier_page(args: dict, root: Path) -> dict:
    supplier = args.get("supplier")
    part = args.get("supplier_part")
    if not isinstance(part, str) or not re.fullmatch(r"[A-Za-z0-9][A-Za-z0-9._/-]{0,63}", part.strip()):
        raise ToolError("Use one supplier catalog part number, without lengths or prices.")
    manifest = json.loads((root / "package.json").read_text(encoding="utf-8"))
    links = manifest["contributes"]["configuration"]["properties"]["edgar.supplierLinks"]["default"]
    key = next((name for name in links if isinstance(supplier, str)
                and name.casefold() == supplier.strip().casefold()), None)
    if key is None:
        raise ToolError(f"Desktop Edgar can open only these suppliers: {', '.join(links)}.")
    part = part.strip()
    template = links[key]
    target = urlsplit(template)
    if target.scheme != "https" or not target.hostname or target.username is not None \
            or "{part}" in target.netloc or "{part}" not in template:
        raise ToolError(f"The built-in supplier website for {key} is invalid.")
    return {"supplier": key, "supplier_part": part, "url": template.replace("{part}", quote(part, safe=""))}


SPECS: tuple[ToolSpec, ...] = (
    ToolSpec(
        name="get_open_erp_screen_guide",
        activity="Reading the screen guide",
        approval=LOCAL,
    ),
    ToolSpec(
        name="open_supplier_part_page",
        activity="Opening a supplier's catalog page",
        title="Open supplier website",
        approval=WEB,
    ),
    ToolSpec(
        name="query_open_erp_jobs",
        activity="Querying Open ERP jobs and schedule",
        capability="jobs.query",
        title="Read Open ERP jobs",
        confirm=_read(lambda a: f"job and schedule data (filters: {json.dumps(a.get('filters') or {})})"),
        run=lambda client, a: client.query_jobs(filters=a.get("filters") or {}, group_by=a.get("group_by") or None),
        customer_scope="filters",
        approval=READ,
    ),
    ToolSpec(
        name="query_open_erp_blankets",
        activity="Reconciling Open ERP blanket releases",
        capability="blankets.query",
        title="Read Open ERP blanket releases",
        confirm=_read(lambda a: f"blanket releases and quantities (search: {json.dumps(a)})"),
        run=lambda client, a: client.query_blankets(
            a.get("po_number"), **_pick(a, ("customer", "record_offset", "line_offset")),
        ),
        customer_scope="customer",
        approval=READ,
    ),
    ToolSpec(
        name="query_open_erp_order_materials",
        activity="Reading saved PO lines and Part Builder materials",
        capability="orders.materials",
        title="Read Open ERP PO materials",
        confirm=_read(lambda a: f"saved lines and recorded materials for PO {json.dumps(a.get('number'))}"
                      + (f", release {a['release_number']}" if a.get("release_number") else "")
                      + (f", customer {a['customer']}" if a.get("customer") else "")),
        run=lambda client, a: client.query_order_materials(
            a.get("number"), **_pick(a, ("customer", "release_number", "offset")),
        ),
        customer_scope="customer",
        approval=READ,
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
        customer_scope="customer",
        approval=READ,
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
        customer_scope="customer",
        approval=READ,
    ),
    ToolSpec(
        name="query_open_erp_contacts",
        activity="Looking up contacts in the Contact Registry",
        capability="contacts.query",
        title="Read Open ERP contacts",
        confirm=_read(lambda a: (
            f"Contact Registry {'company names and codes' if a.get('identities_only') else 'emails and phone numbers'} "
            f"matching {json.dumps(a.get('name') or '')}"
        )),
        run=lambda client, a: client.query_contacts(
            a.get("name"), kind=a.get("kind") or None, include_inactive=bool(a.get("include_inactive")),
            **({"identities_only": True} if a.get("identities_only") else {}),
        ),
        approval=READ,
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
        customer_scope="customer",
        approval=READ,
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
        customer_scope="parts",
        approval=READ,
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
        approval=SHOW,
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
        approval=SHOW,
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
        approval=SHOW,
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
        approval=SHOW,
    ),
    ToolSpec(
        name="list_open_erp_documents",
        activity="Listing the record's documents in Open ERP",
        capability="documents.list",
        title="List files in an Open ERP record's folder",
        confirm=_read(lambda a: (
            f"the file names, dates and sizes in the document folder of {describe_document_folder(a)}"
            + (f", subfolder {a['subfolder']}" if a.get("subfolder") else "")
        )),
        run=lambda client, a: client.list_documents(
            a.get("kind"), **_pick(a, (*DOCUMENT_FOLDER_KEYS, "subfolder")),
        ),
        approval=READ,
    ),
    ToolSpec(
        name="open_open_erp_document",
        activity="Opening the file from Open ERP",
        capability="documents.open",
        title="Open a file from an Open ERP record's folder",
        confirm=lambda a, database: (
            f"In {database}, open {a.get('path')} from the document folder of {describe_document_folder(a)} "
            "with this computer's default program for that file type? Edgar doesn't see the file's contents."
        ),
        run=lambda client, a: client.open_document(a.get("kind"), a.get("path"), **_pick(a, DOCUMENT_FOLDER_KEYS)),
        approval=SHOW,
    ),
)
SPECS_BY_NAME = {spec.name: spec for spec in SPECS}


def _customer_targets(args: dict, scope: str | None) -> list[dict]:
    if scope == "customer":
        return [args]
    if scope == "filters":
        filters = args.get("filters")
        return [filters] if isinstance(filters, dict) else []
    if scope == "parts":
        return [part for part in _parts(args) if isinstance(part, dict)]
    return []


def _has_customer(args: dict, scope: str | None) -> bool:
    return any(isinstance(target.get("customer"), str) and target["customer"].strip()
               for target in _customer_targets(args, scope))


def _customer_check_notice(args: dict) -> str:
    notice = " First check customer names and codes in the Contact Registry, including inactive customers."
    if args.get("search_customer_as_entered") is True:
        notice += " Use customer text as entered even if the registry differs; some searches match substrings."
    return notice


def _identity_response(lookup: dict) -> tuple[dict, list]:
    resolution = lookup.get("resolution") if isinstance(lookup, dict) else None
    companies = lookup.get("companies") if isinstance(lookup, dict) else None
    if (
        not isinstance(lookup, dict)
        or set(lookup) - {"api_version", "request", "scope", "companies", "total", "truncated", "resolution"}
        or ("request" in lookup and (not isinstance(lookup["request"], dict)
            or set(lookup["request"]) - {"name", "kind", "include_inactive", "identities_only"}))
        or not isinstance(resolution, dict)
        or set(resolution) - {"status", "customer"}
        or resolution.get("status") not in ("resolved", "ambiguous", "not_found")
        or not isinstance(companies, list)
        or not all(
            isinstance(company, dict)
            and not set(company) - {"company", "contact_code", "inactive", "match"}
            and isinstance(company.get("company"), str)
            and isinstance(company.get("contact_code"), str)
            for company in companies
        )
    ):
        raise ToolError("Open ERP returned an invalid Contact Registry identity response; no results were shared.")
    matched = resolution.get("customer")
    if resolution["status"] == "resolved" and (
        not isinstance(matched, str) or not matched.strip()
        or not any(company["company"] == matched for company in companies)
    ):
        raise ToolError("Open ERP returned an invalid customer identity; no results were shared.")
    return resolution, companies


def _checked_customer(lookup: dict, name: str, as_entered: bool) -> tuple[str, dict]:
    resolution, companies = _identity_response(lookup)
    status = resolution["status"]
    matched = resolution.get("customer")
    if status != "resolved" and not as_entered:
        choices = [
            {"name": company["company"], "code": company["contact_code"], "inactive": company.get("inactive")}
            for company in companies
        ]
        raise ToolError(
            f"Contact Registry could not uniquely identify customer {json.dumps(name)}. "
            f"Possible matches: {json.dumps(choices)}"
            f"{' (more matches exist)' if lookup.get('truncated') else ''}. "
            "No customer-filtered search was run; ask which customer or whether to search the text as entered."
        )
    used = name if as_entered else matched
    return used, {
        "requested": name, "used": used, "registry_status": status,
        "mode": "as_entered" if as_entered else "registry_name",
        "note": "Searches use saved customer text; alternate or historical names may be missed.",
    }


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
        if name == "open_supplier_part_page":
            page = _supplier_page(args, self._root)
            return spec.title, f"Open {page['url']} in your default browser? Nothing will be added to your cart."
        if spec is None or spec.confirm is None:
            return None
        args = args if isinstance(args, dict) else {}
        message = spec.confirm(args, self.database or "the paired Open ERP database")
        if _has_customer(args, spec.customer_scope):
            message += _customer_check_notice(args)
        return spec.title, message

    def website(self, name: str, args: dict) -> str | None:
        """The website a tool would open, so its approval can be remembered per site."""
        if name != "open_supplier_part_page":
            return None
        return urlsplit(_supplier_page(args if isinstance(args, dict) else {}, self._root)["url"]).hostname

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
        if name == "open_supplier_part_page":
            page = _supplier_page(args, self._root)
            try:
                opened = webbrowser.open_new_tab(page["url"])
            except (OSError, webbrowser.Error) as error:
                raise ToolError(f"Couldn't open the default browser: {error}") from error
            if not opened:
                raise ToolError("The default browser did not open the supplier page.")
            return json.dumps({"opened": True, **page})
        if spec.capability is None:
            return read_screen_guide(args.get("module"), self._root)
        if self.client is None:
            raise ToolError("Edgar isn't connected to Open ERP. Click Connect and pair with Open ERP first.")
        if self.capabilities and spec.capability not in self.capabilities:
            raise ToolError(
                "The paired Open ERP does not offer this capability. Update and restart Open ERP, then reconnect Edgar."
            )
        if name == "query_open_erp_contacts":
            identities_only = args.get("identities_only", False)
            if not isinstance(identities_only, bool):
                raise ToolError("identities_only must be a boolean.")
            if identities_only and "contacts.identities" not in self.capabilities:
                raise ToolError(
                    "The paired Open ERP cannot safely return company identities only. "
                    "Update and restart Open ERP, then reconnect Edgar; no contact search was run."
                )
        as_entered = args.get("search_customer_as_entered", False)
        if spec.customer_scope and not isinstance(as_entered, bool):
            raise ToolError("search_customer_as_entered must be a boolean.")
        try:
            resolutions = []
            if _has_customer(args, spec.customer_scope):
                if "contacts.identities" not in self.capabilities:
                    raise ToolError(
                        "The paired Open ERP cannot check customer names in the Contact Registry. "
                        "Update and restart Open ERP, then reconnect Edgar; no customer search was run."
                    )
                args = deepcopy(args)
                checked = {}
                for target in _customer_targets(args, spec.customer_scope):
                    customer = target.get("customer")
                    if not isinstance(customer, str) or not customer.strip():
                        continue
                    key = customer.strip().casefold()
                    if key not in checked:
                        lookup = self.client.query_contacts(
                            customer, kind="customer", include_inactive=True, identities_only=True,
                        )
                        checked[key] = _checked_customer(lookup, customer, as_entered)
                        resolutions.append(checked[key][1])
                    target["customer"] = checked[key][0]
            result = spec.run(self.client, args)
            if name == "query_open_erp_contacts" and args.get("identities_only") is True:
                _identity_response(result)
            if resolutions:
                result["edgar_customer_resolution"] = resolutions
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
            raise ToolError(
                f"Edgar couldn't run {name} because of an internal error ({type(error).__name__}: {error}). "
                "Edgar and the Open ERP Agent SDK may be out of step; update both, then restart Edgar."
            ) from error
        return json.dumps(result)
