"""Configuration loader and application path management."""

from __future__ import annotations

from dataclasses import dataclass
import os
from pathlib import Path
import sys

from dotenv import load_dotenv

from src.models.note_model import StickyTheme


def get_project_root() -> Path:
    """Return the runtime project root (handles both source and PyInstaller bundles)."""
    if getattr(sys, "frozen", False) and hasattr(sys, "_MEIPASS"):
        return Path(getattr(sys, "_MEIPASS"))
    return Path(__file__).resolve().parent.parent.parent


def get_asset_path(filename: str) -> Path:
    """Resolve an asset file path inside the assets/ directory."""
    return get_project_root() / "assets" / filename


def _env_int(name: str, default: int, minimum: int = 1) -> int:
    raw = os.getenv(name)
    if raw is None:
        return default
    try:
        return max(minimum, int(raw.strip()))
    except ValueError:
        return default


@dataclass(frozen=True)
class AppConfig:
    """Strongly-typed runtime application configuration."""

    app_data_dir: Path
    notes_file: Path
    backups_dir: Path
    log_file: Path
    log_level: str
    alarm_poll_interval_sec: int
    max_backup_files: int
    default_sticky_theme: StickyTheme
    default_sticky_width: int
    default_sticky_height: int

    def ensure_directories(self) -> None:
        """Create local app data and backup directories if they do not exist."""
        self.app_data_dir.mkdir(parents=True, exist_ok=True)
        self.backups_dir.mkdir(parents=True, exist_ok=True)


def load_config(data_dir: Path | str | None = None, env_path: Path | str | None = None) -> AppConfig:
    """Load configuration from `.env` and environment variables with safe defaults."""
    if env_path is not None:
        load_dotenv(dotenv_path=Path(env_path), override=False)
    else:
        default_env = get_project_root() / ".env"
        if default_env.exists():
            load_dotenv(dotenv_path=default_env, override=False)
        else:
            load_dotenv(override=False)

    base_dir = Path(data_dir) if data_dir is not None else Path.home() / ".desktop_sticky_notes"
    config = AppConfig(
        app_data_dir=base_dir,
        notes_file=base_dir / "notes.json",
        backups_dir=base_dir / "backups",
        log_file=base_dir / "app.log",
        log_level=os.getenv("APP_LOG_LEVEL", "INFO").strip().upper() or "INFO",
        alarm_poll_interval_sec=_env_int("ALARM_POLL_INTERVAL_SEC", 5, minimum=1),
        max_backup_files=_env_int("MAX_BACKUP_FILES", 5, minimum=1),
        default_sticky_theme=StickyTheme.from_value(os.getenv("DEFAULT_STICKY_THEME", "CANARY")),
        default_sticky_width=_env_int("DEFAULT_STICKY_WIDTH", 300, minimum=220),
        default_sticky_height=_env_int("DEFAULT_STICKY_HEIGHT", 340, minimum=200),
    )
    config.ensure_directories()
    return config
