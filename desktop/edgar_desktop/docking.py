"""Keep Edgar's window docked beside Open ERP's main window (Windows only)."""

from __future__ import annotations

import ctypes
import os
import re
import sys
from collections.abc import Callable
from ctypes import wintypes

OPEN_ERP_TITLE = re.compile(r"^Open ERP \d")
# Qt names its top-level window classes like "Qt6121QWindowIcon"; Tk's are "TkTopLevel".
QT_WINDOW_CLASS = re.compile(r"^Qt\d*QWindow")
Rect = tuple[int, int, int, int]  # left, top, right, bottom


def dock_rect(open_erp: Rect, work_area: Rect, width: int) -> tuple[Rect, bool]:
    """Edgar's rect beside Open ERP and whether it fits outside it.

    Edgar sits to the right of Open ERP when there is room on its monitor, otherwise
    just inside Open ERP's right edge (for example when Open ERP is maximized).
    """
    left, top, right, bottom = open_erp
    top = max(top, work_area[1])
    bottom = min(bottom, work_area[3])
    if right + width <= work_area[2]:
        return (right, top, right + width, bottom), True
    inside_right = min(right, work_area[2])
    return (inside_right - width, top, inside_right, bottom), False


if sys.platform == "win32":
    _user32 = ctypes.WinDLL("user32", use_last_error=True)
    _dwmapi = ctypes.WinDLL("dwmapi")
    _EnumWindowsProc = ctypes.WINFUNCTYPE(wintypes.BOOL, wintypes.HWND, wintypes.LPARAM)
    _user32.EnumWindows.argtypes = [_EnumWindowsProc, wintypes.LPARAM]
    _user32.GetWindowTextW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.GetWindowTextLengthW.argtypes = [wintypes.HWND]
    _user32.GetClassNameW.argtypes = [wintypes.HWND, wintypes.LPWSTR, ctypes.c_int]
    _user32.IsWindowVisible.argtypes = [wintypes.HWND]
    _user32.IsWindow.argtypes = [wintypes.HWND]
    _user32.IsIconic.argtypes = [wintypes.HWND]
    _user32.GetWindowRect.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.RECT)]
    _user32.GetAncestor.argtypes = [wintypes.HWND, wintypes.UINT]
    _user32.GetAncestor.restype = wintypes.HWND
    _user32.GetForegroundWindow.restype = wintypes.HWND
    _user32.GetWindowThreadProcessId.argtypes = [wintypes.HWND, ctypes.POINTER(wintypes.DWORD)]
    _user32.MonitorFromWindow.argtypes = [wintypes.HWND, wintypes.DWORD]
    _user32.MonitorFromWindow.restype = wintypes.HMONITOR
    _user32.SetWindowPos.argtypes = [
        wintypes.HWND, wintypes.HWND, ctypes.c_int, ctypes.c_int, ctypes.c_int, ctypes.c_int, wintypes.UINT,
    ]

    class _MonitorInfo(ctypes.Structure):
        _fields_ = [("cbSize", wintypes.DWORD), ("rcMonitor", wintypes.RECT),
                    ("rcWork", wintypes.RECT), ("dwFlags", wintypes.DWORD)]

    _user32.GetMonitorInfoW.argtypes = [wintypes.HMONITOR, ctypes.POINTER(_MonitorInfo)]

_GA_ROOT = 2
_DWMWA_EXTENDED_FRAME_BOUNDS = 9
_MONITOR_DEFAULTTONEAREST = 2
_HWND_TOPMOST = -1
_HWND_NOTOPMOST = -2
_SWP_NOSIZE, _SWP_NOMOVE, _SWP_NOACTIVATE = 0x0001, 0x0002, 0x0010


def _rect(value) -> Rect:
    return value.left, value.top, value.right, value.bottom


def _find_window(matches: Callable[[int, str], bool]) -> int | None:
    """The topmost visible window whose handle and title satisfy ``matches``."""
    found: list[int] = []

    def visit(hwnd, _):
        if _user32.IsWindowVisible(hwnd):
            length = _user32.GetWindowTextLengthW(hwnd)
            if length:
                buffer = ctypes.create_unicode_buffer(length + 1)
                _user32.GetWindowTextW(hwnd, buffer, length + 1)
                if matches(hwnd, buffer.value):
                    found.append(hwnd)
                    return False
        return True

    _user32.EnumWindows(_EnumWindowsProc(visit), 0)
    return found[0] if found else None


def find_open_erp_window() -> int | None:
    """The topmost visible Open ERP main window (title "Open ERP <version>...")."""
    return _find_window(lambda _, title: bool(OPEN_ERP_TITLE.match(title)))


def _other_process(hwnd: int) -> bool:
    process = wintypes.DWORD()
    _user32.GetWindowThreadProcessId(hwnd, ctypes.byref(process))
    return process.value != os.getpid()


def open_erp_client() -> str | None:
    """"tk" or "qt": which Open ERP client is open, or None when neither is.

    The main window Edgar docks beside decides; otherwise any other Open ERP window, such as
    the Qt client's "Open ERP | Qt Client Migration".
    """
    if sys.platform != "win32":
        return None
    hwnd = find_open_erp_window() or _find_window(
        lambda hwnd, title: title.startswith("Open ERP") and _other_process(hwnd),
    )
    if hwnd is None:
        return None
    buffer = ctypes.create_unicode_buffer(256)
    _user32.GetClassNameW(hwnd, buffer, 256)
    return "qt" if QT_WINDOW_CLASS.match(buffer.value) else "tk"


def visible_rect(hwnd: int) -> Rect:
    """The window's visible bounds, without Windows' invisible resize borders."""
    rect = wintypes.RECT()
    if _dwmapi.DwmGetWindowAttribute(
        wintypes.HWND(hwnd), _DWMWA_EXTENDED_FRAME_BOUNDS, ctypes.byref(rect), ctypes.sizeof(rect),
    ) != 0:
        _user32.GetWindowRect(hwnd, ctypes.byref(rect))
    return _rect(rect)


def work_area(hwnd: int) -> Rect:
    info = _MonitorInfo(cbSize=ctypes.sizeof(_MonitorInfo))
    _user32.GetMonitorInfoW(_user32.MonitorFromWindow(hwnd, _MONITOR_DEFAULTTONEAREST), ctypes.byref(info))
    return _rect(info.rcWork)


class Docker:
    """Moves a window beside Open ERP; call ``update`` regularly from the window's thread.

    ``window_id`` returns the window's native handle. ``width`` is in physical pixels.
    """

    def __init__(self, window_id: Callable[[], int], width: int = 440):
        self.window_id = window_id
        self.width = width
        self._last: tuple | None = None

    @property
    def hwnd(self) -> int:
        return _user32.GetAncestor(self.window_id(), _GA_ROOT)

    def update(self) -> str:
        """Dock the window and return a short status for the window."""
        if sys.platform != "win32":
            return "Docking needs Windows"
        target = find_open_erp_window()
        if target is None:
            return "Open ERP window not found"
        if _user32.IsIconic(target):
            return "Open ERP is minimized"
        own = self.hwnd
        rect, outside = dock_rect(visible_rect(target), work_area(target), self.width)
        foreground = _user32.GetForegroundWindow()
        process = wintypes.DWORD()
        _user32.GetWindowThreadProcessId(foreground, ctypes.byref(process))
        # Stay in front while the person is in Open ERP or Edgar, but not over other apps.
        in_front = foreground == target or process.value == os.getpid()
        state = (rect, in_front)
        if state != self._last:
            self._last = state
            outer = wintypes.RECT()
            _user32.GetWindowRect(own, ctypes.byref(outer))
            shown = visible_rect(own)
            # Add back the invisible borders so the visible edges line up with Open ERP.
            left = rect[0] - (shown[0] - outer.left)
            top = rect[1] - (shown[1] - outer.top)
            width = rect[2] - rect[0] + (shown[0] - outer.left) + (outer.right - shown[2])
            height = rect[3] - rect[1] + (shown[1] - outer.top) + (outer.bottom - shown[3])
            _user32.SetWindowPos(
                own, _HWND_TOPMOST if in_front else _HWND_NOTOPMOST,
                left, top, width, height, _SWP_NOACTIVATE,
            )
        return "Docked beside Open ERP" if outside else "Docked inside Open ERP's right edge"

    def release(self) -> None:
        self._last = None
        if sys.platform == "win32":
            _user32.SetWindowPos(
                self.hwnd, _HWND_NOTOPMOST, 0, 0, 0, 0, _SWP_NOMOVE | _SWP_NOSIZE | _SWP_NOACTIVATE,
            )
