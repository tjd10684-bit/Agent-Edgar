"""Start Edgar's desktop window: python -m edgar_desktop"""

import tkinter as tk

from .docking import enable_dpi_awareness


def main() -> None:
    from .tools import take_launch_pairing

    # Take the pairing details before the chat runtime starts so it never inherits them.
    launch_pairing = take_launch_pairing()
    enable_dpi_awareness()
    root = tk.Tk()
    from .app import EdgarWindow

    EdgarWindow(root, launch_pairing)
    root.mainloop()


if __name__ == "__main__":
    main()
