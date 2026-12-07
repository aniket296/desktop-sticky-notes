"""Windows System Tray daemon powered by pystray with graceful headless fallback."""

from __future__ import annotations

import logging
from pathlib import Path
import threading
from typing import Callable, Optional

from PIL import Image, ImageDraw

logger = logging.getLogger("desktop_sticky_notes.tray_manager")


def _build_fallback_image() -> Image.Image:
    """Create a minimal in-memory icon image if app_icon.ico is unavailable."""
    img = Image.new("RGBA", (64, 64), (24, 24, 27, 255))
    draw = ImageDraw.Draw(img)
    draw.rectangle([10, 10, 54, 54], fill=(245, 158, 11, 255))
    draw.rectangle([10, 22, 54, 54], fill=(254, 243, 199, 255))
    return img


class TrayManager:
    """Manages a background pystray.Icon menu for Desktop Sticky Notes."""

    def __init__(
        self,
        icon_path: Path | str | None,
        on_new_note: Callable[[], None],
        on_open_manager: Callable[[], None],
        on_show_all: Callable[[], None],
        on_hide_all: Callable[[], None],
        on_exit: Callable[[], None],
    ) -> None:
        self.icon_path = Path(icon_path) if icon_path else None
        self._on_new_note = on_new_note
        self._on_open_manager = on_open_manager
        self._on_show_all = on_show_all
        self._on_hide_all = on_hide_all
        self._on_exit = on_exit

        self._icon: Optional[object] = None
        self._thread: Optional[threading.Thread] = None
        self._started = False

    def start(self) -> bool:
        """Launch the system tray icon on a daemon thread. Returns False if unavailable."""
        if self._started:
            return True

        try:
            import pystray
        except Exception as exc:
            logger.warning("pystray is unavailable; running without system tray icon: %s", exc)
            return False

        try:
            if self.icon_path and self.icon_path.exists():
                image = Image.open(self.icon_path)
            else:
                image = _build_fallback_image()

            menu = pystray.Menu(
                pystray.MenuItem("New Sticky Note", lambda _icon, _item: self._on_new_note()),
                pystray.MenuItem(
                    "Open Manager Dashboard",
                    lambda _icon, _item: self._on_open_manager(),
                    default=True,
                ),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Show All Stickies", lambda _icon, _item: self._on_show_all()),
                pystray.MenuItem("Hide All Stickies", lambda _icon, _item: self._on_hide_all()),
                pystray.Menu.SEPARATOR,
                pystray.MenuItem("Exit Application", lambda _icon, _item: self._on_exit()),
            )
            icon = pystray.Icon(
                name="DesktopStickyNotes",
                icon=image,
                title="Desktop Sticky Notes",
                menu=menu,
            )
            self._icon = icon
            self._thread = threading.Thread(
                target=self._run_icon,
                name="SystemTrayDaemon",
                daemon=True,
            )
            self._started = True
            self._thread.start()
            logger.info("Windows system tray icon started.")
            return True
        except Exception as exc:
            logger.warning("Failed to initialize system tray backend: %s", exc)
            self._icon = None
            self._started = False
            return False

    def _run_icon(self) -> None:
        try:
            if self._icon is not None:
                self._icon.run()  # type: ignore[attr-defined]
        except Exception as exc:
            logger.debug("System tray thread exited: %s", exc)

    def stop(self) -> None:
        """Stop and remove the system tray icon cleanly."""
        icon = self._icon
        self._icon = None
        self._started = False
        if icon is not None:
            try:
                icon.stop()  # type: ignore[attr-defined]
            except Exception as exc:
                logger.debug("Error stopping system tray icon: %s", exc)
