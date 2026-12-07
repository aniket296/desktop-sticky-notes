"""Interactive embedded task checklist widget for floating sticky notes."""

from __future__ import annotations

import tkinter as tk
from tkinter import font as tkfont
from typing import Callable, Optional

from src.gui.styles import StickyPalette, get_sticky_palette
from src.models.note_model import StickyNote, TaskItem, generate_id


class TaskListComponent(tk.Frame):
    """Embeddable checklist widget with live progress bar and inline add/toggle/delete."""

    PLACEHOLDER_TEXT = "+ Add task..."

    def __init__(
        self,
        parent: tk.Misc,
        note: StickyNote,
        on_tasks_changed: Optional[Callable[[], None]] = None,
    ) -> None:
        self.note = note
        self.on_tasks_changed = on_tasks_changed
        self.palette: StickyPalette = get_sticky_palette(note.theme)

        super().__init__(parent, bg=self.palette.body_bg, bd=0, highlightthickness=0)

        self._font_normal = tkfont.Font(family="Segoe UI", size=9)
        self._font_strike = tkfont.Font(family="Segoe UI", size=9, overstrike=True)
        self._font_header = tkfont.Font(family="Segoe UI", size=8, weight="bold")
        self._has_placeholder = True

        self._build_ui()
        self.refresh_tasks()

    def _build_ui(self) -> None:
        # Progress header row
        self._header_frame = tk.Frame(self, bg=self.palette.body_bg)
        self._header_frame.pack(fill="x", padx=6, pady=(4, 2))

        self._progress_label = tk.Label(
            self._header_frame,
            text="Tasks: 0/0",
            font=self._font_header,
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg,
            anchor="w",
        )
        self._progress_label.pack(side="left")

        self._progress_canvas = tk.Canvas(
            self._header_frame,
            height=6,
            bg=self.palette.progress_track,
            bd=0,
            highlightthickness=0,
        )
        self._progress_canvas.pack(side="right", fill="x", expand=True, padx=(8, 0), pady=4)
        self._progress_canvas.bind("<Configure>", lambda _e: self._draw_progress_bar())

        # Scrollable task rows area
        self._list_container = tk.Frame(self, bg=self.palette.body_bg)
        self._list_container.pack(fill="both", expand=True, padx=4, pady=(0, 2))

        self._canvas = tk.Canvas(
            self._list_container,
            bg=self.palette.body_bg,
            bd=0,
            highlightthickness=0,
            height=92,
        )
        self._scrollbar = tk.Scrollbar(
            self._list_container,
            orient="vertical",
            command=self._canvas.yview,
            width=10,
        )
        self._rows_frame = tk.Frame(self._canvas, bg=self.palette.body_bg)
        self._rows_frame.bind(
            "<Configure>",
            lambda _e: self._canvas.configure(scrollregion=self._canvas.bbox("all")),
        )
        self._canvas_window = self._canvas.create_window(
            (0, 0),
            window=self._rows_frame,
            anchor="nw",
        )
        self._canvas.configure(yscrollcommand=self._scrollbar.set)
        self._canvas.bind(
            "<Configure>",
            lambda e: self._canvas.itemconfigure(self._canvas_window, width=e.width),
        )

        self._canvas.pack(side="left", fill="both", expand=True)
        self._scrollbar.pack(side="right", fill="y")

        # Inline add-task bar
        self._input_frame = tk.Frame(self, bg=self.palette.body_bg)
        self._input_frame.pack(fill="x", padx=6, pady=(2, 4))

        self._entry = tk.Entry(
            self._input_frame,
            font=self._font_normal,
            bg=self.palette.input_bg,
            fg=self.palette.muted_fg,
            insertbackground=self.palette.body_fg,
            relief="flat",
            highlightthickness=1,
            highlightbackground=self.palette.border,
            highlightcolor=self.palette.header_bg,
        )
        self._entry.pack(side="left", fill="x", expand=True, ipady=2)
        self._entry.insert(0, self.PLACEHOLDER_TEXT)
        self._entry.bind("<FocusIn>", self._on_entry_focus_in)
        self._entry.bind("<FocusOut>", self._on_entry_focus_out)
        self._entry.bind("<Return>", self._on_add_task_event)

        self._add_btn = tk.Button(
            self._input_frame,
            text="+",
            command=self.add_task_from_entry,
            font=self._font_header,
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            activebackground=self.palette.border,
            activeforeground=self.palette.header_fg,
            relief="flat",
            bd=0,
            width=2,
            cursor="hand2",
        )
        self._add_btn.pack(side="right", padx=(4, 0))

    def apply_palette(self, palette: StickyPalette) -> None:
        """Dynamically re-theme the checklist widget to match its parent sticky note."""
        self.palette = palette
        self.configure(bg=palette.body_bg)
        self._header_frame.configure(bg=palette.body_bg)
        self._progress_label.configure(bg=palette.body_bg, fg=palette.muted_fg)
        self._progress_canvas.configure(bg=palette.progress_track)
        self._list_container.configure(bg=palette.body_bg)
        self._canvas.configure(bg=palette.body_bg)
        self._rows_frame.configure(bg=palette.body_bg)
        self._input_frame.configure(bg=palette.body_bg)
        self._entry.configure(
            bg=palette.input_bg,
            fg=palette.muted_fg if self._has_placeholder else palette.body_fg,
            insertbackground=palette.body_fg,
            highlightbackground=palette.border,
            highlightcolor=palette.header_bg,
        )
        self._add_btn.configure(
            bg=palette.header_bg,
            fg=palette.header_fg,
            activebackground=palette.border,
            activeforeground=palette.header_fg,
        )
        self.refresh_tasks()

    def refresh_tasks(self) -> None:
        """Re-render all task rows and update the progress indicator."""
        for child in self._rows_frame.winfo_children():
            child.destroy()

        done = self.note.completed_task_count
        total = self.note.total_task_count
        self._progress_label.configure(text=f"Tasks: {done}/{total}")
        self._draw_progress_bar()

        if not self.note.tasks:
            empty_lbl = tk.Label(
                self._rows_frame,
                text="No tasks yet — add one below.",
                font=("Segoe UI", 8, "italic"),
                bg=self.palette.body_bg,
                fg=self.palette.muted_fg,
                anchor="w",
            )
            empty_lbl.pack(fill="x", padx=4, pady=4)
            return

        for task in self.note.tasks:
            self._render_task_row(task)

    def _render_task_row(self, task: TaskItem) -> None:
        row = tk.Frame(self._rows_frame, bg=self.palette.body_bg)
        row.pack(fill="x", padx=2, pady=1)

        glyph = "☑" if task.completed else "☐"
        toggle_btn = tk.Button(
            row,
            text=glyph,
            command=lambda tid=task.task_id: self.toggle_task(tid),
            font=("Segoe UI", 10),
            bg=self.palette.body_bg,
            fg=self.palette.header_bg if task.completed else self.palette.body_fg,
            activebackground=self.palette.hover_bg,
            relief="flat",
            bd=0,
            padx=2,
            cursor="hand2",
        )
        toggle_btn.pack(side="left")

        text_lbl = tk.Label(
            row,
            text=task.text,
            font=self._font_strike if task.completed else self._font_normal,
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg if task.completed else self.palette.body_fg,
            anchor="w",
            justify="left",
            wraplength=200,
            cursor="hand2",
        )
        text_lbl.pack(side="left", fill="x", expand=True, padx=(2, 2))
        text_lbl.bind("<Button-1>", lambda _e, tid=task.task_id: self.toggle_task(tid))

        del_btn = tk.Button(
            row,
            text="×",
            command=lambda tid=task.task_id: self.delete_task(tid),
            font=("Segoe UI", 9, "bold"),
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg,
            activebackground=self.palette.hover_bg,
            activeforeground=self.palette.body_fg,
            relief="flat",
            bd=0,
            padx=4,
            cursor="hand2",
        )
        del_btn.pack(side="right")

    def _draw_progress_bar(self) -> None:
        self._progress_canvas.delete("all")
        width = self._progress_canvas.winfo_width()
        height = self._progress_canvas.winfo_height()
        if width <= 1:
            width = 120
        if height <= 1:
            height = 6
        ratio = self.note.task_progress_ratio
        fill_w = int(width * ratio)
        if fill_w > 0:
            self._progress_canvas.create_rectangle(
                0,
                0,
                fill_w,
                height,
                fill=self.palette.progress_fill,
                outline="",
            )

    def add_task(self, text: str) -> Optional[TaskItem]:
        """Programmatically append a task item and notify listeners."""
        cleaned = text.strip()
        if not cleaned or cleaned == self.PLACEHOLDER_TEXT:
            return None
        item = TaskItem(task_id=generate_id("tsk_"), text=cleaned, completed=False)
        self.note.tasks.append(item)
        self.note.touch()
        self.refresh_tasks()
        self._notify_change()
        return item

    def add_task_from_entry(self) -> None:
        if self._has_placeholder:
            return
        raw = self._entry.get()
        if self.add_task(raw) is not None:
            self._entry.delete(0, tk.END)

    def toggle_task(self, task_id: str) -> bool:
        """Toggle completion status for the matching task_id."""
        for task in self.note.tasks:
            if task.task_id == task_id:
                task.completed = not task.completed
                self.note.touch()
                self.refresh_tasks()
                self._notify_change()
                return True
        return False

    def delete_task(self, task_id: str) -> bool:
        """Remove a task by task_id."""
        before = len(self.note.tasks)
        self.note.tasks = [t for t in self.note.tasks if t.task_id != task_id]
        if len(self.note.tasks) != before:
            self.note.touch()
            self.refresh_tasks()
            self._notify_change()
            return True
        return False

    def _on_add_task_event(self, _event: tk.Event) -> str:
        self.add_task_from_entry()
        return "break"

    def _on_entry_focus_in(self, _event: tk.Event) -> None:
        if self._has_placeholder:
            self._entry.delete(0, tk.END)
            self._entry.configure(fg=self.palette.body_fg)
            self._has_placeholder = False

    def _on_entry_focus_out(self, _event: tk.Event) -> None:
        if not self._entry.get().strip():
            self._entry.delete(0, tk.END)
            self._entry.insert(0, self.PLACEHOLDER_TEXT)
            self._entry.configure(fg=self.palette.muted_fg)
            self._has_placeholder = True

    def _notify_change(self) -> None:
        if self.on_tasks_changed is not None:
            self.on_tasks_changed()
