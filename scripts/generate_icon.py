"""Programmatic multi-resolution Windows icon generator for Desktop Sticky Notes.

Draws a crisp Obsidian-Charcoal (#18181B) & Canary-Gold / Terracotta (#F59E0B / #EA580C)
folded-corner sticky note with an Emerald checkmark badge and saves it to assets/app_icon.ico.
"""

from __future__ import annotations

from pathlib import Path
from PIL import Image, ImageDraw


BG_CHARCOAL = (24, 24, 27, 255)        # #18181B
NOTE_GOLD = (254, 243, 199, 255)       # #FEF3C7
HEADER_AMBER = (245, 158, 11, 255)     # #F59E0B
FOLD_TERRACOTTA = (234, 88, 12, 255)   # #EA580C
LINE_DARK = (63, 63, 70, 255)          # #3F3F46
BADGE_EMERALD = (16, 185, 129, 255)    # #10B981
WHITE = (250, 250, 250, 255)           # #FAFAFA


def render_icon_frame(size: int = 256) -> Image.Image:
    """Render a high-resolution icon frame and downsample cleanly to `size`."""
    canvas_size = max(256, size * 2)
    img = Image.new("RGBA", (canvas_size, canvas_size), (0, 0, 0, 0))
    draw = ImageDraw.Draw(img)

    pad = int(canvas_size * 0.06)
    radius = int(canvas_size * 0.18)

    # Outer Obsidian-Charcoal rounded tile
    draw.rounded_rectangle(
        [pad, pad, canvas_size - pad, canvas_size - pad],
        radius=radius,
        fill=BG_CHARCOAL,
        outline=FOLD_TERRACOTTA,
        width=max(4, canvas_size // 42),
    )

    # Sticky note polygon with folded bottom-right corner
    nx0 = int(canvas_size * 0.18)
    ny0 = int(canvas_size * 0.18)
    nx1 = int(canvas_size * 0.80)
    ny1 = int(canvas_size * 0.82)
    fold = int(canvas_size * 0.16)
    header_h = int((ny1 - ny0) * 0.24)

    note_poly = [
        (nx0, ny0),
        (nx1, ny0),
        (nx1, ny1 - fold),
        (nx1 - fold, ny1),
        (nx0, ny1),
    ]
    draw.polygon(note_poly, fill=NOTE_GOLD)

    # Sticky header bar
    draw.rectangle([nx0, ny0, nx1, ny0 + header_h], fill=HEADER_AMBER)

    # Header accent pin dot
    pin_r = max(4, canvas_size // 36)
    pin_cx = (nx0 + nx1) // 2
    pin_cy = ny0 + header_h // 2
    draw.ellipse(
        [pin_cx - pin_r, pin_cy - pin_r, pin_cx + pin_r, pin_cy + pin_r],
        fill=BG_CHARCOAL,
    )

    # Folded corner triangle in Terracotta
    fold_poly = [
        (nx1 - fold, ny1 - fold),
        (nx1, ny1 - fold),
        (nx1 - fold, ny1),
    ]
    draw.polygon(fold_poly, fill=FOLD_TERRACOTTA)

    # Task lines on note body
    line_left = nx0 + int((nx1 - nx0) * 0.14)
    line_right_1 = nx1 - int((nx1 - nx0) * 0.16)
    line_right_2 = nx1 - int((nx1 - nx0) * 0.28)
    line_h = max(6, canvas_size // 32)
    y_start = ny0 + header_h + int((ny1 - ny0) * 0.14)
    spacing = int((ny1 - ny0) * 0.17)

    for idx, right_x in enumerate([line_right_1, line_right_1, line_right_2]):
        ly = y_start + idx * spacing
        draw.rounded_rectangle(
            [line_left, ly, right_x, ly + line_h],
            radius=line_h // 2,
            fill=LINE_DARK,
        )

    # Emerald checkmark badge overlapping bottom-right
    badge_r = int(canvas_size * 0.17)
    badge_cx = int(canvas_size * 0.76)
    badge_cy = int(canvas_size * 0.76)
    draw.ellipse(
        [badge_cx - badge_r, badge_cy - badge_r, badge_cx + badge_r, badge_cy + badge_r],
        fill=BADGE_EMERALD,
        outline=BG_CHARCOAL,
        width=max(4, canvas_size // 48),
    )

    # Crisp white checkmark inside badge
    check_w = max(6, canvas_size // 28)
    p1 = (badge_cx - int(badge_r * 0.42), badge_cy + int(badge_r * 0.04))
    p2 = (badge_cx - int(badge_r * 0.10), badge_cy + int(badge_r * 0.36))
    p3 = (badge_cx + int(badge_r * 0.45), badge_cy - int(badge_r * 0.28))
    draw.line([p1, p2, p3], fill=WHITE, width=check_w, joint="curve")

    if size != canvas_size:
        return img.resize((size, size), Image.Resampling.LANCZOS)
    return img


def generate_app_icon(output_path: Path | str | None = None) -> Path:
    """Generate multi-resolution app_icon.ico and return its Path."""
    project_root = Path(__file__).resolve().parent.parent
    target = Path(output_path) if output_path else project_root / "assets" / "app_icon.ico"
    target.parent.mkdir(parents=True, exist_ok=True)

    sizes = [(16, 16), (32, 32), (48, 48), (256, 256)]
    base_img = render_icon_frame(256)
    base_img.save(target, format="ICO", sizes=sizes)
    return target


if __name__ == "__main__":
    icon_path = generate_app_icon()
    print(f"Generated icon: {icon_path} ({icon_path.stat().st_size} bytes)")
