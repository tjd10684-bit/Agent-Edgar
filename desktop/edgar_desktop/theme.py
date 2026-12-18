"""Edgar's light/dark look, matched to whichever Open ERP client is open.

Open ERP's Tk client saves its mode per computer (View > Dark Mode); its Qt client saves its
Appearance with ``QSettings("OpenERP", "QtClient")``. Edgar follows the Qt client's setting when
only the Qt client is open, and the Tk setting otherwise. Colors come from Open ERP's shared
palettes in ``qms_common.theme``; without qms_common installed, Edgar keeps Qt's default look.
"""

from __future__ import annotations

from collections.abc import Callable

from PySide6.QtCore import QObject, QSettings, QTimer
from PySide6.QtGui import QColor, QPalette
from PySide6.QtWidgets import QApplication

from .docking import open_erp_client

try:
    from qms_common import theme as open_erp_theme
except Exception:  # noqa: BLE001 - any import problem just means Edgar keeps the default look.
    open_erp_theme = None

DEFAULT_COLORS = {"hint": "#555555", "warning": "#b00020", "heading": "#f0f0f0"}
CHECK_MS = 1000

# Adapted from the Qt client's shell style sheet; @role is replaced with the palette's color.
STYLE = """
QWidget { background: @bg; color: @fg; }
QMainWindow { background: @bg; color: @fg; }
ToggleSwitch { qproperty-onColor: @select_bg; qproperty-offColor: @border; qproperty-knobColor: @select_fg; }
QLabel { background: transparent; color: @fg; }
QLabel#brand { font-size: 22px; font-weight: 700; }
QLabel#dialogTitle { font-size: 16px; font-weight: 700; }
QLabel#hint { color: @hint; }
QToolBar { background: @field; border-bottom: 1px solid @border; spacing: 8px; padding: 6px; }
QToolButton { padding: 6px 12px; color: @fg; }
QToolButton:disabled { color: @disabled_fg; }
QTextEdit#transcript { background: @field; border: 1px solid @border; border-radius: 10px; padding: 4px; }
QComboBox { background: @button; color: @fg; padding: 5px 10px; border: 1px solid @border; }
QComboBox QAbstractItemView { background: @field; color: @fg;
    selection-background-color: @select_bg; selection-color: @select_fg; }
QStatusBar { background: @bg; color: @hint; }
QGroupBox { border: 1px solid @border; border-radius: 8px; margin-top: 10px; }
QGroupBox::title { subcontrol-origin: margin; left: 12px; padding: 0 5px; }
QLineEdit, QPlainTextEdit { background: @field; color: @fg; border: 1px solid @border; }
QLineEdit { padding: 5px; }
QPlainTextEdit { padding: 3px; }
QPushButton { background: @button; color: @fg; border: 1px solid @border;
    border-radius: 5px; padding: 6px 10px; }
QPushButton:focus { border-color: @select_bg; }
QPushButton:disabled, QLineEdit:disabled, QComboBox:disabled { color: @disabled_fg; }
QRadioButton::indicator { width: 12px; height: 12px; border: 1px solid @border; border-radius: 7px; background: @field; }
QRadioButton::indicator:checked { background: qradialgradient(cx: 0.5, cy: 0.5, radius: 0.5, fx: 0.5, fy: 0.5,
    stop: 0 @select_bg, stop: 0.5 @select_bg, stop: 0.6 @field, stop: 1 @field); }
"""


def apply_colors(app: QApplication, colors: dict[str, str]) -> None:
    """Restyle every Edgar window with an Open ERP palette, as the Qt client does."""
    palette = QPalette()
    for role, color in (
        (QPalette.ColorRole.Window, "bg"), (QPalette.ColorRole.WindowText, "fg"),
        (QPalette.ColorRole.Base, "field"), (QPalette.ColorRole.AlternateBase, "readonly_field"),
        (QPalette.ColorRole.Text, "fg"), (QPalette.ColorRole.Button, "button"),
        (QPalette.ColorRole.ButtonText, "fg"), (QPalette.ColorRole.Highlight, "select_bg"),
        (QPalette.ColorRole.HighlightedText, "select_fg"),
        (QPalette.ColorRole.ToolTipBase, "field"), (QPalette.ColorRole.ToolTipText, "fg"),
        (QPalette.ColorRole.PlaceholderText, "hint"),
    ):
        palette.setColor(role, QColor(colors[color]))
    for role in (QPalette.ColorRole.WindowText, QPalette.ColorRole.Text, QPalette.ColorRole.ButtonText):
        palette.setColor(QPalette.ColorGroup.Disabled, role, QColor(colors["disabled_fg"]))
    app.setPalette(palette)
    style = STYLE
    # Longest names first, so @button doesn't replace the start of @button_active.
    for role in sorted(colors, key=len, reverse=True):
        style = style.replace(f"@{role}", colors[role])
    app.setStyleSheet(style)


class ThemeFollower(QObject):
    """Applies the open client's mode now and again whenever it changes."""

    def __init__(
        self, owner: QObject, on_change: Callable[[dict[str, str]], None], *,
        client: Callable[[], str | None] = open_erp_client,
        qt_settings: Callable[[], QSettings] = lambda: QSettings("OpenERP", "QtClient"),
    ):
        super().__init__(owner)
        self.on_change = on_change
        self.client = client
        self.qt_settings = qt_settings
        self.mode: str | None = None
        if open_erp_theme is None:
            on_change(DEFAULT_COLORS)
            return
        self.timer = QTimer(self)
        self.timer.timeout.connect(self.check)
        self.timer.start(CHECK_MS)
        self.check()

    def check(self) -> None:
        if self.client() == "qt":
            mode = self.qt_settings().value("appearance/theme", open_erp_theme.DARK)
            if mode not in open_erp_theme.PALETTES:
                mode = open_erp_theme.DARK
        else:
            mode = open_erp_theme.load_theme_preference()
        if mode != self.mode:
            self.mode = mode
            colors = open_erp_theme.PALETTES[mode]
            apply_colors(QApplication.instance(), colors)
            self.on_change(colors)
