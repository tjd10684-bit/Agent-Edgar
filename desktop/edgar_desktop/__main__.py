"""Start Edgar's desktop window: python -m edgar_desktop"""

import sys


def main() -> int:
    from .tools import take_launch_pairing

    # Take the pairing details before the chat runtime starts so it never inherits them.
    launch_pairing = take_launch_pairing()
    # Qt makes the window per-monitor DPI aware itself, so docking measures physical pixels.
    from PySide6.QtWidgets import QApplication

    app = QApplication(sys.argv[:1])
    app.setStyle("Fusion")
    from .app import EdgarWindow

    window = EdgarWindow(launch_pairing)
    window.show()
    return app.exec()


if __name__ == "__main__":
    sys.exit(main())
