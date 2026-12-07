"""Visual identity, Obsidian-Charcoal & Terracotta-Gold dashboard theme, and 5 sticky palettes."""

from __future__ import annotations

from dataclasses import dataclass
import tkinter as tk
from tkinter import ttk

from src.models.note_model import Priority, StickyTheme


# Obsidian-Charcoal & Warm Terracotta-Gold Master Dashboard Theme
DASHBOARD_THEME = {
    "bg_canvas": "#18181B",       # Obsidian Charcoal
    "bg_surface": "#27272A",      # Zinc Slate
    "bg_surface_alt": "#323238",  # Elevated hover/input surface
    "border": "#3F3F46",          # Crisp slate divider
    "accent_primary": "#EA580C",  # Warm Terracotta
    "accent_hover": "#C2410C",    # Deep Terracotta hover
    "accent_amber": "#F59E0B",    # Amber Gold highlight/warning
    "accent_emerald": "#10B981",  # Emerald completed/success
    "accent_danger": "#E11D48",   # Rose crimson destructive action
    "text_primary": "#FAFAFA",    # Crisp off-white
    "text_muted": "#A1A1AA",      # Muted zinc
    "selection_bg": "#431407",    # Deep terracotta tint for selected row
}


PRIORITY_COLORS: dict[Priority, tuple[str, str]] = {
    Priority.URGENT: ("#E11D48", "#FFFFFF"),
    Priority.HIGH: ("#EA580C", "#FFFFFF"),
    Priority.MEDIUM: ("#F59E0B", "#18181B"),
    Priority.LOW: ("#10B981", "#FFFFFF"),
}


@dataclass(frozen=True)
class StickyPalette:
    """Color-matched palette for a floating sticky note widget."""

    theme: StickyTheme
    label: str
    header_bg: str
    header_fg: str
    body_bg: str
    body_fg: str
    muted_fg: str
    border: str
    input_bg: str
    hover_bg: str
    progress_fill: str
    progress_track: str


STICKY_PALETTES: dict[StickyTheme, StickyPalette] = {
    StickyTheme.CANARY: StickyPalette(
        theme=StickyTheme.CANARY,
        label="Canary Gold",
        header_bg="#F59E0B",
        header_fg="#1C1917",
        body_bg="#FEF3C7",
        body_fg="#1C1917",
        muted_fg="#78350F",
        border="#D97706",
        input_bg="#FFFBEB",
        hover_bg="#FDE68A",
        progress_fill="#EA580C",
        progress_track="#FDE68A",
    ),
    StickyTheme.MINT: StickyPalette(
        theme=StickyTheme.MINT,
        label="Sage Mint",
        header_bg="#10B981",
        header_fg="#022C22",
        body_bg="#D1FAE5",
        body_fg="#064E3B",
        muted_fg="#047857",
        border="#059669",
        input_bg="#ECFDF5",
        hover_bg="#A7F3D0",
        progress_fill="#047857",
        progress_track="#A7F3D0",
    ),
    StickyTheme.SKY: StickyPalette(
        theme=StickyTheme.SKY,
        label="Glacier Sky",
        header_bg="#0284C7",
        header_fg="#F0F9FF",
        body_bg="#E0F2FE",
        body_fg="#0C4A6E",
        muted_fg="#0369A1",
        border="#0369A1",
        input_bg="#F0F9FF",
        hover_bg="#BAE6FD",
        progress_fill="#0284C7",
        progress_track="#BAE6FD",
    ),
    StickyTheme.CORAL: StickyPalette(
        theme=StickyTheme.CORAL,
        label="Warm Coral",
        header_bg="#E11D48",
        header_fg="#FFF1F2",
        body_bg="#FFE4E6",
        body_fg="#4C0519",
        muted_fg="#9F1239",
        border="#BE123C",
        input_bg="#FFF1F2",
        hover_bg="#FECDD3",
        progress_fill="#BE123C",
        progress_track="#FECDD3",
    ),
    StickyTheme.LAVENDER: StickyPalette(
        theme=StickyTheme.LAVENDER,
        label="Soft Lavender",
        header_bg="#7C3AED",
        header_fg="#F5F3FF",
        body_bg="#EDE9FE",
        body_fg="#2E1065",
        muted_fg="#5B21B6",
        border="#6D28D9",
        input_bg="#F5F3FF",
        hover_bg="#DDD6FE",
        progress_fill="#6D28D9",
        progress_track="#DDD6FE",
    ),
}


def get_sticky_palette(theme: StickyTheme) -> StickyPalette:
    """Return the StickyPalette for a given StickyTheme."""
    return STICKY_PALETTES.get(theme, STICKY_PALETTES[StickyTheme.CANARY])


def configure_dashboard_ttk_styles(root: tk.Misc) -> ttk.Style:
    """Configure TTK widgets for the Obsidian-Charcoal & Warm Terracotta-Gold dashboard."""
    style = ttk.Style(root)
    try:
        style.theme_use("clam")
    except tk.TclError:
        pass

    c = DASHBOARD_THEME
    style.configure(
        "Dashboard.TFrame",
        background=c["bg_canvas"],
    )
    style.configure(
        "Card.TFrame",
        background=c["bg_surface"],
    )
    style.configure(
        "Dashboard.TLabel",
        background=c["bg_canvas"],
        foreground=c["text_primary"],
        font=("Segoe UI", 10),
    )
    style.configure(
        "Muted.TLabel",
        background=c["bg_canvas"],
        foreground=c["text_muted"],
        font=("Segoe UI", 9),
    )
    style.configure(
        "Accent.TButton",
        background=c["accent_primary"],
        foreground=c["text_primary"],
        font=("Segoe UI", 9, "bold"),
        borderwidth=0,
        focusthickness=0,
        padding=(12, 6),
    )
    style.map(
        "Accent.TButton",
        background=[("active", c["accent_hover"]), ("pressed", c["accent_hover"])],
    )
    style.configure(
        "Secondary.TButton",
        background=c["bg_surface"],
        foreground=c["text_primary"],
        font=("Segoe UI", 9),
        borderwidth=1,
        bordercolor=c["border"],
        padding=(10, 6),
    )
    style.map(
        "Secondary.TButton",
        background=[("active", c["bg_surface_alt"]), ("pressed", c["bg_surface_alt"])],
    )
    style.configure(
        "Danger.TButton",
        background=c["accent_danger"],
        foreground=c["text_primary"],
        font=("Segoe UI", 9, "bold"),
        borderwidth=0,
        padding=(10, 6),
    )
    style.map(
        "Danger.TButton",
        background=[("active", "#BE123C"), ("pressed", "#9F1239")],
    )
    style.configure(
        "Dark.TCombobox",
        fieldbackground=c["bg_surface"],
        background=c["bg_surface_alt"],
        foreground=c["text_primary"],
        arrowcolor=c["accent_amber"],
        bordercolor=c["border"],
        lightcolor=c["border"],
        darkcolor=c["border"],
    )
    style.map(
        "Dark.TCombobox",
        fieldbackground=[("readonly", c["bg_surface"])],
        foreground=[("readonly", c["text_primary"])],
        selectbackground=[("readonly", c["bg_surface"])],
        selectforeground=[("readonly", c["text_primary"])],
    )
    style.configure(
        "Notes.Treeview",
        background=c["bg_surface"],
        foreground=c["text_primary"],
        fieldbackground=c["bg_surface"],
        bordercolor=c["border"],
        borderwidth=1,
        rowheight=30,
        font=("Segoe UI", 9),
    )
    style.map(
        "Notes.Treeview",
        background=[("selected", c["accent_primary"])],
        foreground=[("selected", c["text_primary"])],
    )
    style.configure(
        "Notes.Treeview.Heading",
        background=c["bg_canvas"],
        foreground=c["accent_amber"],
        relief="flat",
        font=("Segoe UI", 9, "bold"),
        padding=(6, 6),
    )
    style.map(
        "Notes.Treeview.Heading",
        background=[("active", c["bg_surface_alt"])],
    )
    style.configure(
        "Dark.Vertical.TScrollbar",
        background=c["bg_surface_alt"],
        troughcolor=c["bg_canvas"],
        bordercolor=c["bg_canvas"],
        arrowcolor=c["text_muted"],
    )
    return style
