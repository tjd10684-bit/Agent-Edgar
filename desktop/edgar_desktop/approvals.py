"""Remembered tool approvals for Edgar's desktop window, modeled on VS Code chat's.

Each tool has an approval kind that limits how long an approval may be remembered:
for this chat, for this paired database, or always. Changes to Open ERP are never
remembered. The approval dialog shows the remember buttons, but they stay greyed
out and nothing is remembered until SCOPED_APPROVALS_ENABLED is switched on.

Edgar keeps this memory itself and answers the Copilot SDK with approve-once, so
every tool call still reaches Edgar's permission handler. That way a remembered
approval ends with its chat and never follows Edgar to another database.
"""

from __future__ import annotations

import json
import threading
from pathlib import Path

SCOPED_APPROVALS_ENABLED = False
APPROVALS_FILE = "desktop-approvals.json"

# Approval kinds.
LOCAL = "local"      # No Open ERP data or side effects; runs without asking.
READ = "read"        # Results are sent to the chat model.
SHOW = "show"        # Navigates Open ERP or opens a file; changes nothing.
WEB = "web"          # Opens a web page; remembered per website.
PROPOSE = "propose"  # Fills in a dialog or draft that the user still saves or sends.
SAVE = "save"        # Changes Open ERP; always asks.

# Approval scopes.
ONCE = "once"
CHAT = "chat"
DATABASE = "database"
ALWAYS = "always"
SCOPE_LABELS = {CHAT: "Allow for this chat", DATABASE: "Allow for this database", ALWAYS: "Always allow"}

# How long an approval of each kind may be remembered. Other kinds, including SAVE, always ask.
REMEMBERABLE = {
    READ: (CHAT,),
    SHOW: (CHAT, DATABASE, ALWAYS),
    WEB: (CHAT, ALWAYS),
    PROPOSE: (CHAT,),
}


def _target(kind: str | None, database: str | None, site: str | None) -> str | None:
    """What an approval of this kind is tied to: the website for web pages, otherwise the paired database."""
    return site if kind == WEB else database


class Approvals:
    """The approvals a user chose to remember. Used from both the chat and window threads."""

    def __init__(self, path: Path | None = None, enabled: bool = SCOPED_APPROVALS_ENABLED):
        self.enabled = enabled
        self._path = path
        self._lock = threading.Lock()
        self._chat: set[tuple[str, str]] = set()
        self._saved: set[tuple[str, str, str]] = self._load()

    def scopes(self, kind: str | None, database: str | None, site: str | None = None) -> tuple[str, ...]:
        """The remember buttons to enable for this approval; none while remembering is switched off."""
        if not self.enabled or not _target(kind, database, site):
            return ()
        return REMEMBERABLE.get(kind, ())

    def remembered(self, name: str, kind: str | None, database: str | None, site: str | None = None) -> bool:
        target = _target(kind, database, site)
        if not self.enabled or not target:
            return False
        allowed = REMEMBERABLE.get(kind, ())
        with self._lock:
            return (
                (CHAT in allowed and (name, target) in self._chat)
                or (DATABASE in allowed and (DATABASE, name, target) in self._saved)
                or (ALWAYS in allowed and (ALWAYS, name, site if kind == WEB else "") in self._saved)
            )

    def remember(self, name: str, kind: str | None, scope: str, database: str | None, site: str | None = None) -> None:
        if not self.enabled or scope == ONCE:
            return
        if scope not in self.scopes(kind, database, site):
            raise ValueError(f"{name} approvals can't be remembered for {scope}.")
        target = _target(kind, database, site)
        with self._lock:
            if scope == CHAT:
                self._chat.add((name, target))
                return
            self._saved.add((scope, name, target if scope == DATABASE or kind == WEB else ""))
            self._write()

    def new_chat(self) -> None:
        with self._lock:
            self._chat.clear()

    def forget_all(self) -> None:
        with self._lock:
            self._chat.clear()
            self._saved.clear()
            self._write()

    def _load(self) -> set[tuple[str, str, str]]:
        try:
            entries = json.loads(self._path.read_text(encoding="utf-8"))["approvals"]
        except (AttributeError, OSError, ValueError, KeyError, TypeError):
            return set()
        if not isinstance(entries, list):
            return set()
        return {
            (entry["scope"], entry["tool"], entry["for"])
            for entry in entries
            if isinstance(entry, dict) and entry.get("scope") in (DATABASE, ALWAYS)
            and isinstance(entry.get("tool"), str) and isinstance(entry.get("for"), str)
        }

    def _write(self) -> None:
        if self._path is None:
            return
        self._path.parent.mkdir(parents=True, exist_ok=True)
        entries = [{"scope": scope, "tool": name, "for": target} for scope, name, target in sorted(self._saved)]
        self._path.write_text(json.dumps({"approvals": entries}, indent=2), encoding="utf-8")
