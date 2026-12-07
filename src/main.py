"""Application entrypoint for Desktop Sticky Notes with Task Tracking."""

from __future__ import annotations

import ctypes
import sys

from src.gui.app import StickyNotesApp


def enable_windows_dpi_awareness() -> None:
    """Enable crisp Per-Monitor / System DPI scaling on Windows 10/11."""
    if sys.platform != "win32":
        return
    try:
        ctypes.windll.shcore.SetProcessDpiAwareness(1)
    except Exception:
        try:
            ctypes.windll.user32.SetProcessDPIAware()
        except Exception:
            pass


def main() -> None:
    """Launch the Desktop Sticky Notes application."""
    enable_windows_dpi_awareness()
    app = StickyNotesApp()
    app.run()


if __name__ == "__main__":
    main()
