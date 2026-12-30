"""Build small WebP variants without changing full-size sources. Pillow 12.2.0."""
import json
from pathlib import Path

from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
IMAGES = ROOT / "assets/images"


def build(src, sizes):
    with Image.open(src) as image:
        if image.width != image.height * 2 or image.width <= max(sizes):
            raise ValueError(f"Expected a larger, 2:1 source: {src}")
        for width in sizes:
            dest = IMAGES / "responsive" / str(width) / src.name
            dest.parent.mkdir(parents=True, exist_ok=True)
            image.resize((width, width // 2), Image.Resampling.LANCZOS).save(
                dest, format="WEBP", quality=82, method=5
            )


if __name__ == "__main__":
    covers = json.loads((ROOT / "_data/article_covers.json").read_text(encoding="utf-8"))
    for entry in covers.values():
        src = IMAGES / "articles" / Path(entry["src"]).name
        if entry["src"] != "/" + src.relative_to(ROOT).as_posix():
            raise ValueError(f"Unexpected article image path: {entry['src']}")
        build(src, (480, 768))
    build(IMAGES / "brand/nhan-xe.webp", (512,))
