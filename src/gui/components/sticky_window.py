"""Floating frameless desktop sticky note widget with pin, roll-up shade, and opacity."""

from __future__ import annotations

import tkinter as tk
from typing import Callable, Optional

from src.gui.components.task_list import TaskListComponent
from src.gui.styles import (
    DASHBOARD_THEME,
    PRIORITY_COLORS,
    STICKY_PALETTES,
    StickyPalette,
    get_sticky_palette,
)
from src.models.note_model import Priority, StickyNote, StickyTheme


class StickyWindow(tk.Toplevel):
    """Independent floating sticky note window with embedded tasks and geometry persistence."""

    ROLLED_HEIGHT = 34
    MIN_WIDTH = 240
    MIN_HEIGHT = 230

    def __init__(
        self,
        master: tk.Misc,
        note: StickyNote,
        on_note_changed: Optional[Callable[[StickyNote], None]] = None,
        on_hide_requested: Optional[Callable[[StickyNote], None]] = None,
        on_alarm_requested: Optional[Callable[[StickyNote], None]] = None,
    ) -> None:
        super().__init__(master)
        self.note = note
        self.on_note_changed = on_note_changed
        self.on_hide_requested = on_hide_requested
        self.on_alarm_requested = on_alarm_requested
        self.palette: StickyPalette = get_sticky_palette(note.theme)

        self._drag_offset_x = 0
        self._drag_offset_y = 0
        self._resize_start_x = 0
        self._resize_start_y = 0
        self._resize_start_w = note.geometry.width
        self._resize_start_h = note.geometry.height
        self._swatch_buttons: dict[StickyTheme, tk.Button] = {}
        self._syncing_ui = False

        self.overrideredirect(True)
        self.attributes("-topmost", bool(self.note.geometry.is_pinned))
        self.attributes("-alpha", max(0.5, min(1.0, float(self.note.geometry.opacity))))

        self._build_ui()
        self._apply_geometry()
        self.apply_theme(self.note.theme, notify=False)
        self.refresh_alarm_indicator()

    def _build_ui(self) -> None:
        # Outer border frame
        self._outer = tk.Frame(
            self,
            bg=self.palette.border,
            bd=0,
            highlightthickness=0,
        )
        self._outer.pack(fill="both", expand=True)

        self._inner = tk.Frame(
            self._outer,
            bg=self.palette.body_bg,
            bd=0,
            highlightthickness=0,
        )
        self._inner.pack(fill="both", expand=True, padx=2, pady=2)

        # --- Title Bar (34px) ---
        self._header = tk.Frame(
            self._inner,
            bg=self.palette.header_bg,
            height=self.ROLLED_HEIGHT - 4,
        )
        self._header.pack(fill="x", side="top")
        self._header.pack_propagate(False)

        self._drag_grip = tk.Label(
            self._header,
            text="⋮⋮",
            font=("Segoe UI", 10, "bold"),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            cursor="fleur",
            padx=4,
        )
        self._drag_grip.pack(side="left")

        self._title_var = tk.StringVar(value=self.note.title)
        self._title_entry = tk.Entry(
            self._header,
            textvariable=self._title_var,
            font=("Segoe UI", 10, "bold"),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            insertbackground=self.palette.header_fg,
            relief="flat",
            bd=0,
            highlightthickness=0,
        )
        self._title_entry.pack(side="left", fill="x", expand=True, padx=(2, 4))
        self._title_entry.bind("<KeyRelease>", self._on_title_changed)

        # Right-side header controls: Hide, Alarm, Roll-Up, Pin
        self._hide_btn = tk.Button(
            self._header,
            text="✕",
            command=self._handle_hide,
            font=("Segoe UI", 9, "bold"),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            relief="flat",
            bd=0,
            padx=4,
            cursor="hand2",
        )
        self._hide_btn.pack(side="right")

        self._alarm_btn = tk.Button(
            self._header,
            text="🔔",
            command=self._handle_alarm_click,
            font=("Segoe UI", 9),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            relief="flat",
            bd=0,
            padx=3,
            cursor="hand2",
        )
        self._alarm_btn.pack(side="right")

        self._rollup_btn = tk.Button(
            self._header,
            text="▼" if self.note.geometry.is_rolled_up else "▲",
            command=self.toggle_roll_up,
            font=("Segoe UI", 9, "bold"),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            relief="flat",
            bd=0,
            padx=3,
            cursor="hand2",
        )
        self._rollup_btn.pack(side="right")

        self._pin_btn = tk.Button(
            self._header,
            text="📌",
            command=self.toggle_pin,
            font=("Segoe UI", 9),
            bg=self.palette.header_bg,
            fg=self.palette.header_fg,
            relief="sunken" if self.note.geometry.is_pinned else "flat",
            bd=1 if self.note.geometry.is_pinned else 0,
            padx=3,
            cursor="hand2",
        )
        self._pin_btn.pack(side="right")

        # Bind drag handlers to header and drag grip
        for widget in (self._header, self._drag_grip):
            widget.bind("<ButtonPress-1>", self._start_drag)
            widget.bind("<B1-Motion>", self._perform_drag)
            widget.bind("<ButtonRelease-1>", self._finish_drag)

        # --- Collapsible Content Area ---
        self._content_frame = tk.Frame(self._inner, bg=self.palette.body_bg)
        if not self.note.geometry.is_rolled_up:
            self._content_frame.pack(fill="both", expand=True)

        # Metadata strip: Priority badge + 5 color swatches + #tags entry
        self._meta_frame = tk.Frame(self._content_frame, bg=self.palette.body_bg)
        self._meta_frame.pack(fill="x", padx=6, pady=(4, 2))

        self._priority_btn = tk.Button(
            self._meta_frame,
            text=self.note.priority.value,
            command=self.cycle_priority,
            font=("Segoe UI", 7, "bold"),
            relief="flat",
            bd=0,
            padx=6,
            pady=1,
            cursor="hand2",
        )
        self._priority_btn.pack(side="left")
        self._refresh_priority_badge()

        # 5 color swatch dots
        self._swatches_frame = tk.Frame(self._meta_frame, bg=self.palette.body_bg)
        self._swatches_frame.pack(side="right")
        for theme in StickyTheme:
            pal = STICKY_PALETTES[theme]
            btn = tk.Button(
                self._swatches_frame,
                text="●",
                command=lambda t=theme: self.apply_theme(t, notify=True),
                font=("Segoe UI", 9),
                bg=self.palette.body_bg,
                fg=pal.header_bg,
                activebackground=self.palette.body_bg,
                activeforeground=pal.header_bg,
                relief="flat",
                bd=0,
                padx=1,
                cursor="hand2",
            )
            btn.pack(side="left")
            self._swatch_buttons[theme] = btn

        # Inline #tags bar
        self._tags_frame = tk.Frame(self._content_frame, bg=self.palette.body_bg)
        self._tags_frame.pack(fill="x", padx=6, pady=(0, 3))

        self._tags_label = tk.Label(
            self._tags_frame,
            text="#",
            font=("Segoe UI", 8, "bold"),
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg,
        )
        self._tags_label.pack(side="left")

        self._tags_var = tk.StringVar(value=", ".join(self.note.tags))
        self._tags_entry = tk.Entry(
            self._tags_frame,
            textvariable=self._tags_var,
            font=("Segoe UI", 8),
            bg=self.palette.input_bg,
            fg=self.palette.body_fg,
            insertbackground=self.palette.body_fg,
            relief="flat",
            bd=0,
            highlightthickness=1,
            highlightbackground=self.palette.hover_bg,
            highlightcolor=self.palette.border,
        )
        self._tags_entry.pack(side="left", fill="x", expand=True, padx=(3, 0), ipady=1)
        self._tags_entry.bind("<FocusOut>", self._on_tags_changed)
        self._tags_entry.bind("<Return>", self._on_tags_changed)

        # Freeform body text area
        self._body_text = tk.Text(
            self._content_frame,
            height=4,
            wrap="word",
            font=("Segoe UI", 9),
            bg=self.palette.input_bg,
            fg=self.palette.body_fg,
            insertbackground=self.palette.body_fg,
            relief="flat",
            bd=0,
            padx=6,
            pady=4,
            highlightthickness=1,
            highlightbackground=self.palette.hover_bg,
            highlightcolor=self.palette.border,
        )
        self._body_text.pack(fill="both", expand=True, padx=6, pady=(0, 2))
        if self.note.body_text:
            self._body_text.insert("1.0", self.note.body_text)
        self._body_text.bind("<KeyRelease>", self._on_body_changed)

        # Embedded Task Checklist
        self.task_list = TaskListComponent(
            self._content_frame,
            note=self.note,
            on_tasks_changed=self._emit_note_changed,
        )
        self.task_list.pack(fill="both", expand=True)

        # --- Footer Bar: Opacity slider + Resize grip ---
        self._footer = tk.Frame(self._content_frame, bg=self.palette.body_bg, height=22)
        self._footer.pack(fill="x", side="bottom", padx=4, pady=(0, 2))

        self._opacity_label = tk.Label(
            self._footer,
            text=f"{int(round(self.note.geometry.opacity * 100))}%",
            font=("Segoe UI", 7),
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg,
            width=4,
            anchor="w",
        )
        self._opacity_label.pack(side="left")

        self._opacity_var = tk.DoubleVar(value=self.note.geometry.opacity * 100.0)
        self._opacity_scale = tk.Scale(
            self._footer,
            from_=50,
            to=100,
            orient="horizontal",
            variable=self._opacity_var,
            command=self._on_opacity_changed,
            showvalue=False,
            length=86,
            sliderlength=12,
            width=8,
            bg=self.palette.body_bg,
            fg=self.palette.body_fg,
            troughcolor=self.palette.hover_bg,
            activebackground=self.palette.header_bg,
            highlightthickness=0,
            bd=0,
        )
        self._opacity_scale.pack(side="left", padx=(2, 4))

        self._resize_grip = tk.Label(
            self._footer,
            text="↘",
            font=("Segoe UI", 10, "bold"),
            bg=self.palette.body_bg,
            fg=self.palette.muted_fg,
            cursor="size_nw_se",
            padx=3,
        )
        self._resize_grip.pack(side="right")
        self._resize_grip.bind("<ButtonPress-1>", self._start_resize)
        self._resize_grip.bind("<B1-Motion>", self._perform_resize)
        self._resize_grip.bind("<ButtonRelease-1>", self._finish_resize)

    def _apply_geometry(self) -> None:
        g = self.note.geometry
        height = self.ROLLED_HEIGHT if g.is_rolled_up else max(self.MIN_HEIGHT, g.height)
        width = max(self.MIN_WIDTH, g.width)
        self.geometry(f"{width}x{height}+{g.x}+{g.y}")

    def toggle_pin(self) -> bool:
        """Toggle Always-on-Top (-topmost) window attribute."""
        self.note.geometry.is_pinned = not self.note.geometry.is_pinned
        is_pinned = self.note.geometry.is_pinned
        self.attributes("-topmost", is_pinned)
        self._pin_btn.configure(
            relief="sunken" if is_pinned else "flat",
            bd=1 if is_pinned else 0,
        )
        self._emit_note_changed()
        return is_pinned

    def toggle_roll_up(self) -> bool:
        """Collapse to 34px title bar or expand back to saved full height."""
        self.note.geometry.is_rolled_up = not self.note.geometry.is_rolled_up
        rolled = self.note.geometry.is_rolled_up
        if rolled:
            self._content_frame.pack_forget()
            self._rollup_btn.configure(text="▼")
        else:
            self._content_frame.pack(fill="both", expand=True)
            self._rollup_btn.configure(text="▲")
        self._apply_geometry()
        self._emit_note_changed()
        return rolled

    def cycle_priority(self) -> Priority:
        """Cycle note priority: URGENT -> HIGH -> MEDIUM -> LOW -> URGENT."""
        order = [Priority.URGENT, Priority.HIGH, Priority.MEDIUM, Priority.LOW]
        next_idx = (order.index(self.note.priority) + 1) % len(order)
        self.note.priority = order[next_idx]
        self._refresh_priority_badge()
        self._emit_note_changed()
        return self.note.priority

    def _refresh_priority_badge(self) -> None:
        bg, fg = PRIORITY_COLORS[self.note.priority]
        self._priority_btn.configure(text=self.note.priority.value, bg=bg, fg=fg, activebackground=bg, activeforeground=fg)

    def apply_theme(self, theme: StickyTheme, notify: bool = True) -> None:
        """Switch the sticky note palette immediately and update child widgets."""
        self.note.theme = theme
        self.palette = get_sticky_palette(theme)
        p = self.palette

        self._outer.configure(bg=p.border)
        self._inner.configure(bg=p.body_bg)
        self._header.configure(bg=p.header_bg)
        self._drag_grip.configure(bg=p.header_bg, fg=p.header_fg)
        self._title_entry.configure(bg=p.header_bg, fg=p.header_fg, insertbackground=p.header_fg)
        for btn in (self._hide_btn, self._rollup_btn, self._pin_btn):
            btn.configure(
                bg=p.header_bg,
                fg=p.header_fg,
                activebackground=p.border,
                activeforeground=p.header_fg,
            )
        self.refresh_alarm_indicator()

        for frame in (self._content_frame, self._meta_frame, self._swatches_frame, self._tags_frame, self._footer):
            frame.configure(bg=p.body_bg)
        for theme_key, swatch_btn in self._swatch_buttons.items():
            swatch_btn.configure(
                bg=p.body_bg,
                activebackground=p.body_bg,
                relief="solid" if theme_key == theme else "flat",
                bd=1 if theme_key == theme else 0,
            )

        self._tags_label.configure(bg=p.body_bg, fg=p.muted_fg)
        self._tags_entry.configure(
            bg=p.input_bg,
            fg=p.body_fg,
            insertbackground=p.body_fg,
            highlightbackground=p.hover_bg,
            highlightcolor=p.border,
        )
        self._body_text.configure(
            bg=p.input_bg,
            fg=p.body_fg,
            insertbackground=p.body_fg,
            highlightbackground=p.hover_bg,
            highlightcolor=p.border,
        )
        self._opacity_label.configure(bg=p.body_bg, fg=p.muted_fg)
        self._opacity_scale.configure(
            bg=p.body_bg,
            fg=p.body_fg,
            troughcolor=p.hover_bg,
            activebackground=p.header_bg,
        )
        self._resize_grip.configure(bg=p.body_bg, fg=p.muted_fg)
        self.task_list.apply_palette(p)

        if notify:
            self._emit_note_changed()

    def refresh_alarm_indicator(self) -> None:
        """Highlight the alarm bell in amber/charcoal when an alarm is active."""
        if self.note.alarm.enabled:
            self._alarm_btn.configure(
                bg=DASHBOARD_THEME["bg_canvas"],
                fg=DASHBOARD_THEME["accent_amber"],
                activebackground=DASHBOARD_THEME["bg_surface"],
                activeforeground=DASHBOARD_THEME["accent_amber"],
            )
        else:
            self._alarm_btn.configure(
                bg=self.palette.header_bg,
                fg=self.palette.header_fg,
                activebackground=self.palette.border,
                activeforeground=self.palette.header_fg,
            )

    def set_opacity(self, opacity_fraction: float, notify: bool = True) -> None:
        clamped = max(0.5, min(1.0, float(opacity_fraction)))
        self.note.geometry.opacity = round(clamped, 2)
        self.attributes("-alpha", clamped)
        self._opacity_label.configure(text=f"{int(round(clamped * 100))}%")
        if notify:
            self._emit_note_changed()

    def _on_opacity_changed(self, value: str) -> None:
        try:
            pct = float(value)
        except ValueError:
            return
        self.set_opacity(pct / 100.0, notify=True)

    def _on_title_changed(self, _event: tk.Event) -> None:
        self.note.title = self._title_var.get().strip() or "Untitled Note"
        self._emit_note_changed()

    def _on_body_changed(self, _event: tk.Event) -> None:
        self.note.body_text = self._body_text.get("1.0", "end-1c")
        self._emit_note_changed()

    def _on_tags_changed(self, _event: tk.Event) -> None:
        raw = self._tags_var.get()
        parts = [part.strip().lstrip("#").lower() for part in raw.replace(" ", ",").split(",")]
        cleaned = list(dict.fromkeys(p for p in parts if p))
        self.note.tags = cleaned
        self._tags_var.set(", ".join(cleaned))
        self._emit_note_changed()

    def _handle_hide(self) -> None:
        self.note.is_open = False
        if self.on_hide_requested is not None:
            self.on_hide_requested(self.note)
        else:
            self.withdraw()

    def _handle_alarm_click(self) -> None:
        if self.on_alarm_requested is not None:
            self.on_alarm_requested(self.note)

    # --- Drag & Resize Handlers ---
    def _start_drag(self, event: tk.Event) -> None:
        self._drag_offset_x = event.x_root - self.winfo_x()
        self._drag_offset_y = event.y_root - self.winfo_y()

    def _perform_drag(self, event: tk.Event) -> None:
        new_x = event.x_root - self._drag_offset_x
        new_y = event.y_root - self._drag_offset_y
        self.geometry(f"+{new_x}+{new_y}")

    def _finish_drag(self, _event: tk.Event) -> None:
        self.note.geometry.x = self.winfo_x()
        self.note.geometry.y = self.winfo_y()
        self._emit_note_changed()

    def _start_resize(self, event: tk.Event) -> None:
        self._resize_start_x = event.x_root
        self._resize_start_y = event.y_root
        self._resize_start_w = self.winfo_width()
        self._resize_start_h = self.winfo_height()

    def _perform_resize(self, event: tk.Event) -> None:
        dx = event.x_root - self._resize_start_x
        dy = event.y_root - self._resize_start_y
        new_w = max(self.MIN_WIDTH, self._resize_start_w + dx)
        new_h = max(self.MIN_HEIGHT, self._resize_start_h + dy)
        self.geometry(f"{new_w}x{new_h}")

    def _finish_resize(self, _event: tk.Event) -> None:
        self.note.geometry.width = max(self.MIN_WIDTH, self.winfo_width())
        self.note.geometry.height = max(self.MIN_HEIGHT, self.winfo_height())
        self._emit_note_changed()

    def _emit_note_changed(self) -> None:
        self.note.touch()
        if self.on_note_changed is not None:
            self.on_note_changed(self.note)
