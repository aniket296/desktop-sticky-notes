"""Windows native sound alert helper with safe headless fallback."""

from __future__ import annotations

import logging
import sys
import threading

logger = logging.getLogger(__name__)

# Pleasant ascending triad chime: (frequency_hz, duration_ms)
_CHIME_NOTES: tuple[tuple[int, int], ...] = (
    (659, 110),  # E5
    (784, 110),  # G5
    (1047, 190), # C6
)


def _play_sync() -> None:
    if sys.platform != "win32":
        return
    try:
        import winsound  # type: ignore[import-not-found]

        try:
            for freq, duration in _CHIME_NOTES:
                winsound.Beep(freq, duration)
        except RuntimeError:
            # Fallback to standard Windows notification sound if Beep driver is unavailable
            winsound.MessageBeep(winsound.MB_ICONASTERISK)
    except Exception as exc:
        logger.debug("Sound alert skipped in current environment: %s", exc)


def play_alarm_chime(async_play: bool = True) -> None:
    """Play a pleasant multi-tone Windows notification chime without blocking UI."""
    if async_play:
        worker = threading.Thread(target=_play_sync, name="AlarmChimeThread", daemon=True)
        worker.start()
    else:
        _play_sync()
