"""Strongly-typed domain models for Desktop Sticky Notes with Task Tracking."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime
from enum import Enum
from typing import Any
import uuid


def utc_now_iso() -> str:
    """Return current local ISO-8601 timestamp with second precision."""
    return datetime.now().isoformat(timespec="seconds")


def generate_id(prefix: str = "") -> str:
    """Generate a compact unique identifier."""
    token = uuid.uuid4().hex[:12]
    return f"{prefix}{token}" if prefix else token


class Priority(str, Enum):
    """Task/note priority levels."""

    URGENT = "URGENT"
    HIGH = "HIGH"
    MEDIUM = "MEDIUM"
    LOW = "LOW"

    @classmethod
    def from_value(cls, value: Any) -> Priority:
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            upper = value.strip().upper()
            for member in cls:
                if member.value == upper:
                    return member
        return cls.MEDIUM


class Recurrence(str, Enum):
    """Alarm recurrence schedule."""

    NONE = "NONE"
    DAILY = "DAILY"
    WEEKLY = "WEEKLY"

    @classmethod
    def from_value(cls, value: Any) -> Recurrence:
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            upper = value.strip().upper()
            for member in cls:
                if member.value == upper:
                    return member
        return cls.NONE


class StickyTheme(str, Enum):
    """Curated sticky note color palettes."""

    CANARY = "CANARY"
    MINT = "MINT"
    SKY = "SKY"
    CORAL = "CORAL"
    LAVENDER = "LAVENDER"

    @classmethod
    def from_value(cls, value: Any) -> StickyTheme:
        if isinstance(value, cls):
            return value
        if isinstance(value, str):
            upper = value.strip().upper()
            for member in cls:
                if member.value == upper:
                    return member
        return cls.CANARY


@dataclass
class TaskItem:
    """An individual checklist task embedded inside a sticky note."""

    task_id: str
    text: str
    completed: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "task_id": self.task_id,
            "text": self.text,
            "completed": bool(self.completed),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskItem:
        return cls(
            task_id=str(data.get("task_id") or generate_id("tsk_")),
            text=str(data.get("text", "")),
            completed=bool(data.get("completed", False)),
        )


@dataclass
class AlarmConfig:
    """Alarm schedule and snooze state for a sticky note."""

    enabled: bool = False
    due_iso: str = ""
    recurrence: Recurrence = Recurrence.NONE
    snoozed_until_iso: str = ""
    triggered: bool = False

    def to_dict(self) -> dict[str, Any]:
        return {
            "enabled": bool(self.enabled),
            "due_iso": self.due_iso,
            "recurrence": self.recurrence.value,
            "snoozed_until_iso": self.snoozed_until_iso,
            "triggered": bool(self.triggered),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> AlarmConfig:
        if not isinstance(data, dict):
            return cls()
        return cls(
            enabled=bool(data.get("enabled", False)),
            due_iso=str(data.get("due_iso", "")),
            recurrence=Recurrence.from_value(data.get("recurrence", Recurrence.NONE)),
            snoozed_until_iso=str(data.get("snoozed_until_iso", "")),
            triggered=bool(data.get("triggered", False)),
        )


@dataclass
class WindowGeometry:
    """Screen coordinates, size, pin/shade state, and opacity for a sticky window."""

    x: int = 120
    y: int = 120
    width: int = 300
    height: int = 340
    is_pinned: bool = True
    is_rolled_up: bool = False
    opacity: float = 0.96

    def to_dict(self) -> dict[str, Any]:
        clamped_opacity = max(0.5, min(1.0, float(self.opacity)))
        return {
            "x": int(self.x),
            "y": int(self.y),
            "width": max(220, int(self.width)),
            "height": max(200, int(self.height)),
            "is_pinned": bool(self.is_pinned),
            "is_rolled_up": bool(self.is_rolled_up),
            "opacity": round(clamped_opacity, 2),
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any] | None) -> WindowGeometry:
        if not isinstance(data, dict):
            return cls()
        raw_opacity = float(data.get("opacity", 0.96))
        clamped_opacity = max(0.5, min(1.0, raw_opacity))
        return cls(
            x=int(data.get("x", 120)),
            y=int(data.get("y", 120)),
            width=max(220, int(data.get("width", 300))),
            height=max(200, int(data.get("height", 340))),
            is_pinned=bool(data.get("is_pinned", True)),
            is_rolled_up=bool(data.get("is_rolled_up", False)),
            opacity=round(clamped_opacity, 2),
        )


@dataclass
class StickyNote:
    """Complete domain entity representing a persistent desktop sticky note."""

    note_id: str
    title: str = "Quick Note"
    body_text: str = ""
    tasks: list[TaskItem] = field(default_factory=list)
    priority: Priority = Priority.MEDIUM
    tags: list[str] = field(default_factory=list)
    theme: StickyTheme = StickyTheme.CANARY
    geometry: WindowGeometry = field(default_factory=WindowGeometry)
    alarm: AlarmConfig = field(default_factory=AlarmConfig)
    is_open: bool = True
    is_archived: bool = False
    created_at: str = ""
    updated_at: str = ""

    def __post_init__(self) -> None:
        now = utc_now_iso()
        if not self.created_at:
            self.created_at = now
        if not self.updated_at:
            self.updated_at = self.created_at
        self.tags = self._normalize_tags(self.tags)

    @staticmethod
    def _normalize_tags(raw_tags: list[str]) -> list[str]:
        normalized: list[str] = []
        seen: set[str] = set()
        for raw in raw_tags:
            cleaned = str(raw).strip().lstrip("#").lower()
            if cleaned and cleaned not in seen:
                seen.add(cleaned)
                normalized.append(cleaned)
        return normalized

    @property
    def completed_task_count(self) -> int:
        return sum(1 for task in self.tasks if task.completed)

    @property
    def total_task_count(self) -> int:
        return len(self.tasks)

    @property
    def task_progress_ratio(self) -> float:
        total = self.total_task_count
        if total == 0:
            return 0.0
        return self.completed_task_count / total

    def touch(self) -> None:
        """Update the last-modified timestamp."""
        self.updated_at = utc_now_iso()

    def to_dict(self) -> dict[str, Any]:
        return {
            "note_id": self.note_id,
            "title": self.title,
            "body_text": self.body_text,
            "tasks": [task.to_dict() for task in self.tasks],
            "priority": self.priority.value,
            "tags": list(self.tags),
            "theme": self.theme.value,
            "geometry": self.geometry.to_dict(),
            "alarm": self.alarm.to_dict(),
            "is_open": bool(self.is_open),
            "is_archived": bool(self.is_archived),
            "created_at": self.created_at,
            "updated_at": self.updated_at,
        }

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> StickyNote:
        raw_tasks = data.get("tasks", [])
        tasks = [
            TaskItem.from_dict(item)
            for item in raw_tasks
            if isinstance(item, dict)
        ]
        raw_tags = data.get("tags", [])
        tags = [str(tag) for tag in raw_tags] if isinstance(raw_tags, list) else []
        return cls(
            note_id=str(data.get("note_id") or generate_id("note_")),
            title=str(data.get("title", "Quick Note")),
            body_text=str(data.get("body_text", "")),
            tasks=tasks,
            priority=Priority.from_value(data.get("priority", Priority.MEDIUM)),
            tags=tags,
            theme=StickyTheme.from_value(data.get("theme", StickyTheme.CANARY)),
            geometry=WindowGeometry.from_dict(data.get("geometry")),
            alarm=AlarmConfig.from_dict(data.get("alarm")),
            is_open=bool(data.get("is_open", True)),
            is_archived=bool(data.get("is_archived", False)),
            created_at=str(data.get("created_at", "")),
            updated_at=str(data.get("updated_at", "")),
        )
