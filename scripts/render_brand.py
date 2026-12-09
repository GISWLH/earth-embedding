"""Render the pixel-art logo, README banner and diagrams into docs/assets/brand/.

Needs only NumPy and Pillow. Every scene is written as a crisp SVG (one rectangle path
per colour, ``shape-rendering="crispEdges"``) in a light and a dark variant::

    python scripts/render_brand.py                 # all scenes
    python scripts/render_brand.py --only banner,logo
"""

from __future__ import annotations

import argparse
import sys
from pathlib import Path

from PIL import Image

sys.path.insert(0, str(Path(__file__).resolve().parent / "brand"))

from art import SCENES, icon  # noqa: E402
from pixelkit import DARK, LIGHT, Canvas  # noqa: E402

SCALE = 4
ICONS = {"icon-image": "image", "icon-pin": "pin", "icon-stack": "stack"}
# One mid-tone outline keeps the small table icons legible on light and dark pages.
ICON_THEME = {**LIGHT, "spriteline": "#3d6266"}


def social_preview(path: Path) -> None:
    """1280 x 640 card for GitHub's social preview (Settings -> Social preview)."""
    art = SCENES["banner-mobile"]().save_png(path, LIGHT, scale=3)
    card = Image.new("RGBA", (1280, 640), (255, 255, 255, 255))
    card.alpha_composite(art, ((1280 - art.width) // 2, (640 - art.height) // 2))
    card.convert("RGB").save(path, optimize=True)


def main() -> None:
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--only", help="Comma-separated scene names, e.g. banner,logo")
    parser.add_argument("--out", type=Path, default=Path("docs/assets/brand"))
    args = parser.parse_args()
    names = args.only.split(",") if args.only else [*SCENES, *ICONS, "png"]
    args.out.mkdir(parents=True, exist_ok=True)
    for name in names:
        if name in SCENES:
            canvas = SCENES[name]()
            canvas.save_svg(args.out / f"{name}.svg", LIGHT, SCALE, title="earth-embedding")
            canvas.save_svg(args.out / f"{name}-dark.svg", DARK, SCALE, title="earth-embedding")
        elif name in ICONS:
            canvas = Canvas(11, 11)
            icon(canvas, ICONS[name], 0, 0)
            canvas.save_svg(args.out / f"{name}.svg", ICON_THEME, 2)
        elif name == "png":
            SCENES["logo"]().save_png(args.out / "logo.png", LIGHT, scale=8)
            SCENES["banner"]().save_png(args.out / "banner.png", LIGHT, scale=SCALE)
            social_preview(args.out / "social-preview.png")
        else:
            raise SystemExit(f"Unknown scene {name!r}; choose from {', '.join(SCENES)}")
        print(f"wrote {name}")


if __name__ == "__main__":
    main()
