"""Atomic local JSON persistence store with rolling backups and starter seeder."""

from __future__ import annotations

from datetime import datetime, timedelta
import json
import logging
import os
from pathlib import Path
import shutil
import threading

from src.models.note_model import (
    AlarmConfig,
    Priority,
    Recurrence,
    StickyNote,
    StickyTheme,
    TaskItem,
    WindowGeometry,
    generate_id,
    utc_now_iso,
)

logger = logging.getLogger("desktop_sticky_notes.json_store")


class StickyJsonStore:
    """Thread-safe atomic JSON repository with rolling backups and corruption recovery."""

    SCHEMA_VERSION = 1

    def __init__(
        self,
        storage_path: str | Path,
        backup_dir: str | Path,
        max_backups: int = 5,
    ) -> None:
        self.storage_path = Path(storage_path)
        self.backup_dir = Path(backup_dir)
        self.max_backups = max(1, int(max_backups))
        self._lock = threading.RLock()
        self._backup_seq = 0

        self.storage_path.parent.mkdir(parents=True, exist_ok=True)
        self.backup_dir.mkdir(parents=True, exist_ok=True)

    def save_notes(self, notes: list[StickyNote]) -> None:
        """Atomically persist all notes to JSON and maintain rolling backups."""
        with self._lock:
            self.storage_path.parent.mkdir(parents=True, exist_ok=True)
            self.backup_dir.mkdir(parents=True, exist_ok=True)

            payload = {
                "schema_version": self.SCHEMA_VERSION,
                "saved_at": utc_now_iso(),
                "notes": [note.to_dict() for note in notes],
            }
            serialized = json.dumps(payload, indent=2, ensure_ascii=False)

            tmp_path = self.storage_path.with_name(f"{self.storage_path.name}.tmp")
            with open(tmp_path, "w", encoding="utf-8") as handle:
                handle.write(serialized)
                handle.flush()
                os.fsync(handle.fileno())

            # Back up the previous valid primary file before atomic swap
            if self.storage_path.exists() and self._is_valid_json_file(self.storage_path):
                self._create_rolling_backup()

            os.replace(tmp_path, self.storage_path)

    def load_notes(self) -> list[StickyNote]:
        """Load notes from primary JSON, automatically recovering from backups on corruption."""
        with self._lock:
            if not self.storage_path.exists():
                return []

            parsed = self._read_notes_from_file(self.storage_path)
            if parsed is not None:
                return parsed

            logger.warning(
                "Primary storage file '%s' is corrupted; attempting backup recovery.",
                self.storage_path,
            )
            recovered = self._recover_from_backups()
            if recovered is not None:
                return recovered

            logger.error("No valid backup found for '%s'; starting with empty list.", self.storage_path)
            return []

    def seed_starter_notes(self) -> list[StickyNote]:
        """Create 3 staggered starter sticky notes for first-run onboarding."""
        now = datetime.now()
        upcoming_due = (now + timedelta(hours=2)).replace(second=0, microsecond=0).isoformat(timespec="seconds")

        starter_notes = [
            StickyNote(
                note_id=generate_id("note_"),
                title="Today's Top Priorities",
                body_text="Keep your highest-leverage work pinned right here on the desktop.",
                tasks=[
                    TaskItem(task_id=generate_id("tsk_"), text="Review morning priorities", completed=True),
                    TaskItem(task_id=generate_id("tsk_"), text="Ship core feature milestone", completed=False),
                    TaskItem(task_id=generate_id("tsk_"), text="Wrap up end-of-day summary", completed=False),
                ],
                priority=Priority.HIGH,
                tags=["focus", "daily"],
                theme=StickyTheme.CANARY,
                geometry=WindowGeometry(x=110, y=100, width=300, height=340, is_pinned=True, opacity=0.96),
                alarm=AlarmConfig(enabled=False),
                is_open=True,
                is_archived=False,
            ),
            StickyNote(
                note_id=generate_id("note_"),
                title="Release Checklist",
                body_text="Pre-release verification steps before tagging v1.0.",
                tasks=[
                    TaskItem(task_id=generate_id("tsk_"), text="Run full pytest suite", completed=True),
                    TaskItem(task_id=generate_id("tsk_"), text="Verify Windows .exe build", completed=False),
                ],
                priority=Priority.URGENT,
                tags=["work", "release"],
                theme=StickyTheme.MINT,
                geometry=WindowGeometry(x=440, y=130, width=300, height=340, is_pinned=True, opacity=0.96),
                alarm=AlarmConfig(
                    enabled=True,
                    due_iso=upcoming_due,
                    recurrence=Recurrence.NONE,
                    snoozed_until_iso="",
                    triggered=False,
                ),
                is_open=True,
                is_archived=False,
            ),
            StickyNote(
                note_id=generate_id("note_"),
                title="Quick Scratchpad",
                body_text="Jot down links, terminal snippets, or meeting notes without opening a browser tab.",
                tasks=[
                    TaskItem(task_id=generate_id("tsk_"), text="Try Roll-Up shade mode (▲)", completed=False),
                ],
                priority=Priority.LOW,
                tags=["ideas"],
                theme=StickyTheme.SKY,
                geometry=WindowGeometry(x=770, y=160, width=300, height=340, is_pinned=False, opacity=0.94),
                alarm=AlarmConfig(enabled=False),
                is_open=True,
                is_archived=False,
            ),
        ]
        return starter_notes

    def _create_rolling_backup(self) -> None:
        self._backup_seq += 1
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S_%f")
        backup_name = f"notes_{stamp}_{self._backup_seq:04d}.bak"
        backup_path = self.backup_dir / backup_name
        shutil.copy2(self.storage_path, backup_path)
        self._prune_old_backups()

    def _prune_old_backups(self) -> None:
        backups = sorted(self.backup_dir.glob("*.bak"), key=lambda p: p.name)
        excess = len(backups) - self.max_backups
        if excess > 0:
            for stale in backups[:excess]:
                try:
                    stale.unlink()
                except OSError as exc:
                    logger.debug("Could not remove stale backup '%s': %s", stale, exc)

    def _recover_from_backups(self) -> list[StickyNote] | None:
        backups = sorted(self.backup_dir.glob("*.bak"), key=lambda p: p.name, reverse=True)
        for candidate in backups:
            parsed = self._read_notes_from_file(candidate)
            if parsed is not None:
                logger.info("Recovered %d notes from backup '%s'.", len(parsed), candidate.name)
                try:
                    shutil.copy2(candidate, self.storage_path)
                except OSError as exc:
                    logger.debug("Could not restore backup over primary file: %s", exc)
                return parsed
        return None

    @staticmethod
    def _is_valid_json_file(path: Path) -> bool:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                data = json.load(handle)
            return isinstance(data, (dict, list))
        except Exception:
            return False

    @staticmethod
    def _read_notes_from_file(path: Path) -> list[StickyNote] | None:
        try:
            with open(path, "r", encoding="utf-8") as handle:
                raw = json.load(handle)
        except Exception:
            return None

        if isinstance(raw, dict):
            raw_notes = raw.get("notes")
            if not isinstance(raw_notes, list):
                return None
        elif isinstance(raw, list):
            raw_notes = raw
        else:
            return None

        return [
            StickyNote.from_dict(item)
            for item in raw_notes
            if isinstance(item, dict)
        ]
