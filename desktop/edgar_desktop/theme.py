"""Follows Open ERP's light/dark mode using Open ERP's own theme code.

Open ERP saves the mode per computer (View > Dark Mode); Edgar reads that preference and restyles
himself through ``qms_common.theme`` so both windows match. Without qms_common installed, Edgar
keeps Tk's default look.
"""

from __future__ import annotations

import tkinter as tk
from collections.abc import Callable
from tkinter import ttk

try:
    from qms_common import theme as open_erp_theme
except Exception:  # noqa: BLE001 - any import problem just means Edgar keeps the default look.
    open_erp_theme = None

DEFAULT_COLORS = {"hint": "#555555", "warning": "#b00020", "heading": "#f0f0f0"}
CHECK_MS = 1000


class ThemeFollower:
    """Applies Open ERP's saved mode now and again whenever it changes."""

    def __init__(self, root: tk.Tk, on_change: Callable[[dict[str, str]], None]):
        self.root = root
        self.on_change = on_change
        self.mode: str | None = None
        ttk.Style(root).configure("Hint.TLabel", foreground=DEFAULT_COLORS["hint"])
        if open_erp_theme is None:
            on_change(DEFAULT_COLORS)
            return
        self._poll()

    def check(self) -> None:
        mode = open_erp_theme.load_theme_preference()
        if mode != self.mode:
            self.mode = mode
            open_erp_theme.apply_theme(self.root, mode)
            self.on_change(open_erp_theme.palette())

    def _poll(self) -> None:
        self.check()
        self.root.after(CHECK_MS, self._poll)
