<div align="center">

# 📌 Desktop Sticky Notes with Task Tracking

**A lightweight, persistent Windows 10/11 desktop widget suite for floating sticky notes, interactive task checklists, recurring alarms, and zero-bloat productivity.**

[![Platform](https://img.shields.io/badge/Platform-Windows%2010%20%2F%2011-0284C7?style=for-the-badge&logo=windows)](https://github.com/aniket296/desktop-sticky-notes)
[![Python](https://img.shields.io/badge/Python-3.11%2B-F59E0B?style=for-the-badge&logo=python&logoColor=18181B)](https://www.python.org/)
[![Storage](https://img.shields.io/badge/Persistence-Atomic%20Local%20JSON-10B981?style=for-the-badge)](https://github.com/aniket296/desktop-sticky-notes)
[![Tray](https://img.shields.io/badge/System%20Tray-pystray%20Daemon-EA580C?style=for-the-badge)](https://github.com/aniket296/desktop-sticky-notes)
[![Packaging](https://img.shields.io/badge/Packaging-PyInstaller%20%26%20Inno%20Setup-7C3AED?style=for-the-badge)](https://github.com/aniket296/desktop-sticky-notes)
[![License: MIT](https://img.shields.io/badge/License-MIT-FAFAFA?style=for-the-badge)](LICENSE)

</div>

---

## Why This Exists (Real-World Impact)

Browser-based task managers eat gigabytes of RAM, bury your urgent checklist behind 40 open tabs, and force constant context switching. **Desktop Sticky Notes with Task Tracking** keeps your active priorities, checklists, and timed reminders pinned directly on your Windows desktop:

- **Developers** can pin release checklists, hotfix notes, and terminal reminders right above their IDE without losing focus.
- **Students & Researchers** can track assignment subtasks with live progress bars and daily study alarms.
- **Daily Multitaskers** get 100% offline, instant-launch persistence with atomic local JSON storage and automatic rolling backup recovery—no accounts, no cloud lock-in, and zero browser bloat.

---

## Key Features

### 🗒️ Floating Sticky Note Widgets
- **Always-on-Top Pin (`📌`)**: Toggle `-topmost` per sticky note so critical notes stay visible above active windows.
- **Roll-Up Shade Mode (`▲ / ▼`)**: Collapse any sticky note into a sleek `34px` header bar when you need screen space, and expand it back in one click.
- **Per-Note Opacity (`50%–100%`)**: Smooth transparency slider in every note footer.
- **Exact Geometry Persistence**: Drag by the header grip (`⋮⋮`) or resize from the bottom-right corner (`↘`); every `(x, y, width, height)` coordinate is saved automatically with a `400ms` debounce.
- **5 Curated Color Palettes**: Instant one-click swatch switching between **Canary Gold**, **Sage Mint**, **Glacier Sky**, **Warm Coral**, and **Soft Lavender**.

### ✅ Embedded Interactive Task Checklists
- Inline `+ Add task...` input with `Enter` key submission.
- One-click checkbox toggle with strikethrough styling for completed tasks and `×` delete controls.
- Live `Tasks: X/Y` counter and color-matched progress bar inside every sticky note.

### 🔔 Recurring Alarms, Snooze & Native Windows Chimes
- Schedule one-time (`NONE`), `DAILY`, or `WEEKLY` alarms with quick presets (`+15 min`, `+1 hour`, `Tomorrow 9:00 AM`).
- Background daemon scheduler triggers a topmost **Alarm Alert Popup** accompanied by a pleasant multi-tone Windows `winsound` chime.
- One-click `Snooze 5m`, `Snooze 15m`, `Snooze 1h`, `Open Note`, or `Dismiss` (automatically advancing `DAILY` / `WEEKLY` schedules).

### 🧭 Master Manager Dashboard & Windows System Tray
- **Obsidian-Charcoal & Warm Terracotta-Gold** dashboard (`#18181B`, `#27272A`, `#EA580C`, `#F59E0B`, `#10B981`).
- Live KPI cards: **Open Notes**, **Tasks Done (`X/Y`)**, **Urgent Notes**, and **Active Alarms**.
- Instant search across titles, body text, embedded task descriptions, priority levels (`URGENT`, `HIGH`, `MEDIUM`, `LOW`), and `#tags`.
- Closing the Manager Dashboard minimizes cleanly to the **Windows System Tray** (`pystray`) while keeping your floating stickies active.

### 🛡️ Atomic Local JSON Persistence & Rolling Backups
- Writes to `~/.desktop_sticky_notes/notes.json` using write-to-temp → `fsync()` → rolling `.bak` rotation → atomic `os.replace()`.
- Automatic self-healing recovery from the latest valid backup in `~/.desktop_sticky_notes/backups/` if the primary file is ever corrupted.

---

## Architecture & Directory Layout

```text
desktop-sticky-notes/
├── .env.example                    # Isolated runtime configuration defaults
├── pyproject.toml                  # Project metadata, runtime & dev dependencies
├── requirements.txt                # Core runtime dependencies (Pillow, pystray, python-dotenv)
├── run_local.bat                   # One-click Windows local setup & launcher
├── build_windows.spec              # PyInstaller spec for standalone DesktopStickyNotes.exe
├── assets/
│   └── app_icon.ico                # Multi-resolution (16/32/48/256px) Windows icon
├── installer/
│   └── setup.iss                   # Inno Setup 6 Windows installer definition
├── scripts/
│   ├── generate_icon.py            # Programmatic Pillow icon generator
│   ├── build_exe.bat               # Tests + icon + PyInstaller build pipeline
│   └── build_installer.bat         # Automated exe + Inno Setup build with fallback
├── src/
│   ├── main.py                     # Windows DPI-aware entrypoint
│   ├── core/
│   │   ├── json_store.py           # Atomic JSON repository, rolling backups & starter seeder
│   │   ├── alarm_scheduler.py      # Background daemon scheduler with snooze & recurrence
│   │   └── search_filter.py        # Multi-field search, priority/#tag filters & KPI metrics
│   ├── gui/
│   │   ├── app.py                  # Multi-window coordinator & debounced auto-save
│   │   ├── styles.py               # Obsidian-Charcoal dashboard theme & 5 sticky palettes
│   │   ├── tray_manager.py         # pystray Windows System Tray daemon
│   │   └── components/
│   │       ├── sticky_window.py    # Frameless floating sticky widget (pin/shade/opacity)
│   │       ├── task_list.py        # Interactive embedded checklist with progress bar
│   │       ├── alarm_dialog.py     # Alarm editor dialog & topmost alert/snooze popup
│   │       └── manager_panel.py    # Central searchable Master Manager Dashboard
│   ├── models/
│   │   └── note_model.py           # Strongly-typed dataclasses & enums
│   └── utils/
│       ├── config.py               # .env loader & app data directory manager
│       ├── sound_alert.py          # Windows winsound notification chime helper
│       └── logger.py               # Rotating file logger & GUI status queue handler
└── tests/
    ├── conftest.py                 # Isolated temporary store & StickyNote factories
    ├── test_json_store_and_models.py
    ├── test_alarm_scheduler.py
    └── test_search_and_tasks.py
```

---

## Quickstart Guide

### Option 1: Windows Installer (`DesktopStickyNotes_Setup.exe`)
1. Download `DesktopStickyNotes_Setup.exe` from the repository's **GitHub Releases** page (or build it locally via Option 4).
2. Run the installer to add Start Menu & optional Desktop shortcuts and launch immediately.
3. Uninstall anytime via standard Windows **Settings → Apps**.

### Option 2: One-Click Local Source Launcher (`run_local.bat`)
Double-click `run_local.bat` in the repository root (or run from Command Prompt):
```bat
run_local.bat
```
It automatically creates `.venv`, installs `requirements.txt`, generates `assets\app_icon.ico` if missing, and launches the app.

### Option 3: Developer Terminal Setup (`venv` + `pip install -e .`)
```powershell
git clone https://github.com/aniket296/desktop-sticky-notes.git
cd desktop-sticky-notes
python -m venv .venv
.\.venv\Scripts\Activate.ps1
pip install -e ".[dev]"
python -m src.main
```

### Option 4: Rebuilding the Standalone `.exe` & Windows Installer
Build the standalone `dist\DesktopStickyNotes.exe` (runs `pytest` first):
```bat
scripts\build_exe.bat
```
Build both the standalone `.exe` and the Inno Setup installer (`dist_installer\DesktopStickyNotes_Setup.exe`):
```bat
scripts\build_installer.bat
```
> **Note:** If Inno Setup 6 (`ISCC.exe`) is not installed, `scripts\build_installer.bat` exits cleanly after confirming `dist\DesktopStickyNotes.exe` is ready and prints the download link for Inno Setup 6 (`https://jrsoftware.org/isdl.php`).

---

## Tech Stack

| Layer | Technology | Purpose |
| :--- | :--- | :--- |
| **Language** | Python 3.11+ | Strongly-typed dataclasses, threading, atomic I/O |
| **Desktop GUI** | Tkinter / TTK | Native lightweight floating windows & dashboard |
| **System Tray** | `pystray` | Background Windows System Tray daemon & quick menu |
| **Imaging / Icons** | `Pillow` | Multi-resolution `.ico` generation & tray icon rendering |
| **Audio Alerts** | `winsound` | Native Windows multi-tone reminder chimes |
| **Configuration** | `python-dotenv` | `.env` configuration defaults & local data paths |
| **Testing** | `pytest` | Automated unit tests for persistence, alarms & search |
| **Packaging** | `PyInstaller` & `Inno Setup 6` | Standalone `.exe` & native Windows setup wizard |

---

## Running Tests

Execute the full automated test suite from the project root:

```powershell
.\.venv\Scripts\python.exe -m pytest -v
```
