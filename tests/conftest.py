"""Shared pytest fixtures for Desktop Sticky Notes tests."""

from __future__ import annotations

from datetime import datetime, timedelta
from pathlib import Path
from typing import Callable

import pytest

from src.core.json_store import StickyJsonStore
from src.models.note_model import (
    AlarmConfig,
    Priority,
    Recurrence,
    StickyNote,
    StickyTheme,
    TaskItem,
    WindowGeometry,
    generate_id,
)


@pytest.fixture
def temp_store(tmp_path: Path) -> StickyJsonStore:
    """Create an isolated StickyJsonStore inside pytest's tmp_path."""
    storage_file = tmp_path / "notes.json"
    backup_dir = tmp_path / "backups"
    return StickyJsonStore(storage_path=storage_file, backup_dir=backup_dir, max_backups=3)


@pytest.fixture
def note_factory() -> Callable[..., StickyNote]:
    """Factory fixture producing customizable StickyNote instances."""

    def _make_note(
        title: str = "Sample Note",
        body_text: str = "Body details",
        priority: Priority = Priority.MEDIUM,
        tags: list[str] | None = None,
        theme: StickyTheme = StickyTheme.CANARY,
        tasks: list[TaskItem] | None = None,
        alarm: AlarmConfig | None = None,
        is_open: bool = True,
        is_archived: bool = False,
        updated_at: str = "",
    ) -> StickyNote:
        return StickyNote(
            note_id=generate_id("note_"),
            title=title,
            body_text=body_text,
            tasks=tasks if tasks is not None else [],
            priority=priority,
            tags=tags if tags is not None else [],
            theme=theme,
            geometry=WindowGeometry(x=150, y=180, width=300, height=340, is_pinned=True, opacity=0.95),
            alarm=alarm if alarm is not None else AlarmConfig(),
            is_open=is_open,
            is_archived=is_archived,
            updated_at=updated_at,
        )

    return _make_note


@pytest.fixture
def sample_notes(note_factory: Callable[..., StickyNote]) -> list[StickyNote]:
    """Return a diverse set of notes covering priorities, tags, tasks, alarms, and archive state."""
    base_due = (datetime(2026, 12, 8, 9, 0, 0) + timedelta(hours=1)).isoformat(timespec="seconds")
    return [
        note_factory(
            title="Production Hotfix",
            body_text="Investigate timeout on checkout worker.",
            priority=Priority.URGENT,
            tags=["work", "incident"],
            theme=StickyTheme.CORAL,
            tasks=[
                TaskItem("t1", "Inspect server logs", completed=True),
                TaskItem("t2", "Deploy patch to staging", completed=False),
            ],
            alarm=AlarmConfig(enabled=True, due_iso=base_due, recurrence=Recurrence.NONE),
            is_open=True,
            is_archived=False,
            updated_at="2026-12-07T10:00:00",
        ),
        note_factory(
            title="Sprint Planning",
            body_text="Prepare Q1 roadmap slides and velocity metrics.",
            priority=Priority.HIGH,
            tags=["work", "planning"],
            theme=StickyTheme.MINT,
            tasks=[
                TaskItem("t3", "Export Jira velocity chart", completed=True),
                TaskItem("t4", "Confirm release dates", completed=True),
            ],
            alarm=AlarmConfig(enabled=True, due_iso=base_due, recurrence=Recurrence.WEEKLY),
            is_open=False,
            is_archived=False,
            updated_at="2026-12-07T12:00:00",
        ),
        note_factory(
            title="Weekend Errands",
            body_text="Pick up coffee beans and hardware supplies.",
            priority=Priority.LOW,
            tags=["personal"],
            theme=StickyTheme.SKY,
            tasks=[
                TaskItem("t5", "Buy Ethiopian whole beans", completed=False),
            ],
            alarm=AlarmConfig(enabled=False),
            is_open=True,
            is_archived=False,
            updated_at="2026-12-07T14:00:00",
        ),
        note_factory(
            title="Completed Tax Filing",
            body_text="Archived receipts and confirmation PDF.",
            priority=Priority.MEDIUM,
            tags=["finance", "personal"],
            theme=StickyTheme.LAVENDER,
            tasks=[
                TaskItem("t6", "Upload confirmation receipt", completed=True),
            ],
            alarm=AlarmConfig(enabled=True, due_iso=base_due, recurrence=Recurrence.DAILY),
            is_open=False,
            is_archived=True,
            updated_at="2026-12-06T09:00:00",
        ),
    ]
