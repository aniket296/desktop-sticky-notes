"""Central searchable Master Manager Dashboard panel in Obsidian-Charcoal & Terracotta-Gold."""

from __future__ import annotations

import tkinter as tk
from tkinter import ttk
from typing import Callable, Optional

from src.core.search_filter import (
    compute_dashboard_metrics,
    extract_all_tags,
    filter_notes,
)
from src.gui.styles import DASHBOARD_THEME
from src.models.note_model import Priority, StickyNote


class ManagerPanel(tk.Frame):
    """Master dashboard for searching, filtering, and managing all sticky notes."""

    def __init__(
        self,
        parent: tk.Misc,
        on_new_note: Optional[Callable[[], None]] = None,
        on_show_all: Optional[Callable[[], None]] = None,
        on_hide_all: Optional[Callable[[], None]] = None,
        on_focus_note: Optional[Callable[[str], None]] = None,
        on_toggle_archive: Optional[Callable[[str], None]] = None,
        on_delete_note: Optional[Callable[[str], None]] = None,
    ) -> None:
        c = DASHBOARD_THEME
        super().__init__(parent, bg=c["bg_canvas"])

        self.on_new_note = on_new_note
        self.on_show_all = on_show_all
        self.on_hide_all = on_hide_all
        self.on_focus_note = on_focus_note
        self.on_toggle_archive = on_toggle_archive
        self.on_delete_note = on_delete_note

        self._all_notes: list[StickyNote] = []
        self._include_archived = False

        self.search_var = tk.StringVar(value="")
        self.priority_var = tk.StringVar(value="ALL")
        self.tag_var = tk.StringVar(value="ALL")
        self.status_var = tk.StringVar(value="Ready")

        self._kpi_labels: dict[str, tk.Label] = {}
        self._build_ui()

    def _build_ui(self) -> None:
        c = DASHBOARD_THEME

        # --- Top Header & Action Strip ---
        top_bar = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=12)
        top_bar.pack(fill="x")

        title_col = tk.Frame(top_bar, bg=c["bg_canvas"])
        title_col.pack(side="left")
        tk.Label(
            title_col,
            text="Desktop Sticky Notes",
            font=("Segoe UI", 16, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_primary"],
        ).pack(anchor="w")
        tk.Label(
            title_col,
            text="Master Manager Dashboard • Persistent Task & Alarm Suite",
            font=("Segoe UI", 9),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
        ).pack(anchor="w")

        actions_col = tk.Frame(top_bar, bg=c["bg_canvas"])
        actions_col.pack(side="right")

        ttk.Button(
            actions_col,
            text="+ New Sticky Note",
            command=self._handle_new_note,
            style="Accent.TButton",
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            actions_col,
            text="Show All Open",
            command=self._handle_show_all,
            style="Secondary.TButton",
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            actions_col,
            text="Hide All",
            command=self._handle_hide_all,
            style="Secondary.TButton",
        ).pack(side="left", padx=(0, 6))

        self._archive_toggle_btn = ttk.Button(
            actions_col,
            text="Show Archived",
            command=self.toggle_archive_view,
            style="Secondary.TButton",
        )
        self._archive_toggle_btn.pack(side="left")

        # --- Live KPI Bar ---
        kpi_bar = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=4)
        kpi_bar.pack(fill="x")

        kpi_specs = (
            ("open_notes", "Open Notes", c["accent_amber"]),
            ("tasks_done", "Tasks Done", c["accent_emerald"]),
            ("urgent_notes", "Urgent Notes", c["accent_danger"]),
            ("active_alarms", "Active Alarms", c["accent_primary"]),
        )
        for idx, (key, title, accent) in enumerate(kpi_specs):
            card = tk.Frame(
                kpi_bar,
                bg=c["bg_surface"],
                padx=14,
                pady=10,
                highlightthickness=1,
                highlightbackground=c["border"],
            )
            card.grid(row=0, column=idx, sticky="nsew", padx=(0 if idx == 0 else 8, 0))
            kpi_bar.columnconfigure(idx, weight=1)

            tk.Label(
                card,
                text=title.upper(),
                font=("Segoe UI", 8, "bold"),
                bg=c["bg_surface"],
                fg=c["text_muted"],
                anchor="w",
            ).pack(fill="x")

            val_lbl = tk.Label(
                card,
                text="0",
                font=("Segoe UI", 16, "bold"),
                bg=c["bg_surface"],
                fg=accent,
                anchor="w",
            )
            val_lbl.pack(fill="x", pady=(2, 0))
            self._kpi_labels[key] = val_lbl

        # --- Filter Bar ---
        filter_bar = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=10)
        filter_bar.pack(fill="x")

        tk.Label(
            filter_bar,
            text="Search:",
            font=("Segoe UI", 9, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
        ).pack(side="left", padx=(0, 6))

        search_entry = tk.Entry(
            filter_bar,
            textvariable=self.search_var,
            font=("Segoe UI", 10),
            bg=c["bg_surface"],
            fg=c["text_primary"],
            insertbackground=c["text_primary"],
            relief="flat",
            highlightthickness=1,
            highlightbackground=c["border"],
            highlightcolor=c["accent_primary"],
        )
        search_entry.pack(side="left", fill="x", expand=True, ipady=4, padx=(0, 12))
        self.search_var.trace_add("write", lambda *_: self.refresh_table())

        tk.Label(
            filter_bar,
            text="Priority:",
            font=("Segoe UI", 9, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
        ).pack(side="left", padx=(0, 6))

        self._priority_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.priority_var,
            values=["ALL", Priority.URGENT.value, Priority.HIGH.value, Priority.MEDIUM.value, Priority.LOW.value],
            state="readonly",
            style="Dark.TCombobox",
            width=11,
        )
        self._priority_combo.pack(side="left", padx=(0, 12))
        self._priority_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())

        tk.Label(
            filter_bar,
            text="#Tag:",
            font=("Segoe UI", 9, "bold"),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
        ).pack(side="left", padx=(0, 6))

        self._tag_combo = ttk.Combobox(
            filter_bar,
            textvariable=self.tag_var,
            values=["ALL"],
            state="readonly",
            style="Dark.TCombobox",
            width=14,
        )
        self._tag_combo.pack(side="left")
        self._tag_combo.bind("<<ComboboxSelected>>", lambda _e: self.refresh_table())

        # --- Notes Treeview ---
        tree_frame = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=4)
        tree_frame.pack(fill="both", expand=True)

        columns = ("title", "priority", "tasks", "alarm", "tags", "state")
        self.tree = ttk.Treeview(
            tree_frame,
            columns=columns,
            show="headings",
            style="Notes.Treeview",
            selectmode="browse",
        )
        headings = {
            "title": ("Title", 220, "w"),
            "priority": ("Priority", 90, "center"),
            "tasks": ("Tasks (Done/Total)", 125, "center"),
            "alarm": ("Alarm", 150, "center"),
            "tags": ("Tags", 150, "w"),
            "state": ("State", 90, "center"),
        }
        for col, (text, width, anchor) in headings.items():
            self.tree.heading(col, text=text)
            self.tree.column(col, width=width, anchor=anchor, minwidth=70)

        v_scroll = ttk.Scrollbar(
            tree_frame,
            orient="vertical",
            command=self.tree.yview,
            style="Dark.Vertical.TScrollbar",
        )
        self.tree.configure(yscrollcommand=v_scroll.set)
        self.tree.pack(side="left", fill="both", expand=True)
        v_scroll.pack(side="right", fill="y")
        self.tree.bind("<Double-1>", self._on_tree_double_click)

        # --- Bottom Action Toolbar & Status Bar ---
        bottom_bar = tk.Frame(self, bg=c["bg_canvas"], padx=16, pady=10)
        bottom_bar.pack(fill="x")

        ttk.Button(
            bottom_bar,
            text="Pop Out / Focus",
            command=self._handle_focus_selected,
            style="Accent.TButton",
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            bottom_bar,
            text="Archive / Restore",
            command=self._handle_archive_selected,
            style="Secondary.TButton",
        ).pack(side="left", padx=(0, 6))

        ttk.Button(
            bottom_bar,
            text="Delete Permanently",
            command=self._handle_delete_selected,
            style="Danger.TButton",
        ).pack(side="left")

        tk.Label(
            bottom_bar,
            textvariable=self.status_var,
            font=("Segoe UI", 9),
            bg=c["bg_canvas"],
            fg=c["text_muted"],
            anchor="e",
        ).pack(side="right", fill="x", expand=True)

    def set_notes(self, notes: list[StickyNote]) -> None:
        """Update dataset, refresh KPIs, tag options, and filtered table rows."""
        self._all_notes = list(notes)
        self._refresh_kpis()
        self._refresh_tag_dropdown()
        self.refresh_table()

    def set_status(self, message: str) -> None:
        self.status_var.set(message)

    def toggle_archive_view(self) -> bool:
        self._include_archived = not self._include_archived
        self._archive_toggle_btn.configure(
            text="Hide Archived" if self._include_archived else "Show Archived"
        )
        self.refresh_table()
        return self._include_archived

    def get_selected_note_id(self) -> Optional[str]:
        selected = self.tree.selection()
        return selected[0] if selected else None

    def _refresh_kpis(self) -> None:
        metrics = compute_dashboard_metrics(self._all_notes)
        self._kpi_labels["open_notes"].configure(text=str(metrics.open_notes))
        self._kpi_labels["tasks_done"].configure(
            text=f"{metrics.completed_tasks}/{metrics.total_tasks}"
        )
        self._kpi_labels["urgent_notes"].configure(text=str(metrics.urgent_notes))
        self._kpi_labels["active_alarms"].configure(text=str(metrics.active_alarms))

    def _refresh_tag_dropdown(self) -> None:
        tags = extract_all_tags(self._all_notes)
        values = ["ALL"] + [f"#{tag}" for tag, _count in tags]
        self._tag_combo.configure(values=values)
        if self.tag_var.get() not in values:
            self.tag_var.set("ALL")

    def refresh_table(self) -> list[StickyNote]:
        """Apply current search/priority/tag filters and populate the Treeview."""
        selected_priority: Optional[Priority] = None
        if self.priority_var.get() != "ALL":
            selected_priority = Priority.from_value(self.priority_var.get())

        selected_tag: Optional[str] = None
        if self.tag_var.get() != "ALL":
            selected_tag = self.tag_var.get()

        filtered = filter_notes(
            self._all_notes,
            query=self.search_var.get(),
            priority=selected_priority,
            tag=selected_tag,
            include_archived=self._include_archived,
        )

        previously_selected = self.get_selected_note_id()
        for row_id in self.tree.get_children():
            self.tree.delete(row_id)

        for note in filtered:
            state = "ARCHIVED" if note.is_archived else ("VISIBLE" if note.is_open else "HIDDEN")
            alarm_text = (
                (note.alarm.snoozed_until_iso or note.alarm.due_iso).replace("T", " ")[:16]
                if note.alarm.enabled
                else "—"
            )
            tags_text = " ".join(f"#{t}" for t in note.tags) if note.tags else "—"
            tasks_text = f"{note.completed_task_count}/{note.total_task_count}"

            self.tree.insert(
                "",
                "end",
                iid=note.note_id,
                values=(
                    note.title,
                    note.priority.value,
                    tasks_text,
                    alarm_text,
                    tags_text,
                    state,
                ),
            )

        if previously_selected and self.tree.exists(previously_selected):
            self.tree.selection_set(previously_selected)

        return filtered

    def _on_tree_double_click(self, _event: tk.Event) -> None:
        self._handle_focus_selected()

    def _handle_new_note(self) -> None:
        if self.on_new_note is not None:
            self.on_new_note()

    def _handle_show_all(self) -> None:
        if self.on_show_all is not None:
            self.on_show_all()

    def _handle_hide_all(self) -> None:
        if self.on_hide_all is not None:
            self.on_hide_all()

    def _handle_focus_selected(self) -> None:
        note_id = self.get_selected_note_id()
        if note_id and self.on_focus_note is not None:
            self.on_focus_note(note_id)

    def _handle_archive_selected(self) -> None:
        note_id = self.get_selected_note_id()
        if note_id and self.on_toggle_archive is not None:
            self.on_toggle_archive(note_id)

    def _handle_delete_selected(self) -> None:
        note_id = self.get_selected_note_id()
        if note_id and self.on_delete_note is not None:
            self.on_delete_note(note_id)
