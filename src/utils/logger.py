"""Rotating file logger and thread-safe GUI status queue handler."""

from __future__ import annotations

import logging
from logging.handlers import RotatingFileHandler
from pathlib import Path
import queue


class StatusQueueHandler(logging.Handler):
    """Thread-safe logging handler that pushes concise messages to a queue for GUI status bars."""

    def __init__(self, status_queue: queue.Queue[str], max_items: int = 200) -> None:
        super().__init__()
        self.status_queue = status_queue
        self.max_items = max_items

    def emit(self, record: logging.LogRecord) -> None:
        try:
            message = self.format(record)
            if self.status_queue.qsize() >= self.max_items:
                try:
                    self.status_queue.get_nowait()
                except queue.Empty:
                    pass
            self.status_queue.put_nowait(message)
        except Exception:
            self.handleError(record)


def setup_logger(
    log_file: Path | str,
    level_name: str = "INFO",
    status_queue: queue.Queue[str] | None = None,
    logger_name: str = "desktop_sticky_notes",
) -> logging.Logger:
    """Configure a rotating file logger with an optional thread-safe GUI status queue."""
    target_path = Path(log_file)
    target_path.parent.mkdir(parents=True, exist_ok=True)

    level = getattr(logging, level_name.upper(), logging.INFO)
    app_logger = logging.getLogger(logger_name)
    app_logger.setLevel(level)
    app_logger.propagate = False

    # Clear existing handlers to avoid duplicate entries on re-initialization
    for existing in list(app_logger.handlers):
        app_logger.removeHandler(existing)
        try:
            existing.close()
        except Exception:
            pass

    file_handler = RotatingFileHandler(
        filename=str(target_path),
        maxBytes=1_048_576,  # 1 MB
        backupCount=3,
        encoding="utf-8",
    )
    file_handler.setLevel(level)
    file_formatter = logging.Formatter(
        "%(asctime)s | %(levelname)-8s | %(name)s | %(message)s",
        datefmt="%Y-%m-%d %H:%M:%S",
    )
    file_handler.setFormatter(file_formatter)
    app_logger.addHandler(file_handler)

    if status_queue is not None:
        q_handler = StatusQueueHandler(status_queue)
        q_handler.setLevel(logging.INFO)
        q_handler.setFormatter(logging.Formatter("%(message)s"))
        app_logger.addHandler(q_handler)

    return app_logger
