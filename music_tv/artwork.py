"""Where artwork lives on disk, and how the TV frame is drawn."""

from pathlib import Path

import requests
from PIL import Image, ImageEnhance, ImageFilter

from .config import ROOT

CURRENT_IMAGE = ROOT / "current_artist.jpg"
TRACKING_FILE = ROOT / "last_artist.txt"
SAVED_ART_DIR = ROOT / "saved_art"
COVERS_DIR = ROOT / "original_covers"
FRAME_SIZE = (1920, 1080)


def safe_name(text):
    return "".join(c for c in text if c.isalnum() or c in " _-").strip()


def saved_art_path(artist, album):
    return SAVED_ART_DIR / f"{safe_name(artist)}_{safe_name(album)}.jpg"


def cover_path(artist, album):
    return COVERS_DIR / f"{safe_name(artist)}_{safe_name(album)}.jpg"


def download_cover(track):
    """Download the track's cover once. Returns its path, or None if unavailable."""
    path = cover_path(track.artist, track.album)
    if path.exists():
        return path
    if not track.cover_url:
        return None
    try:
        response = requests.get(track.cover_url, timeout=10)
        response.raise_for_status()
    except requests.RequestException as e:
        print(f"[Download Error] {e}")
        return None
    path.parent.mkdir(exist_ok=True)
    path.write_bytes(response.content)
    return path


def render_frame(cover, output_path, size=FRAME_SIZE):
    """Draw the cover centered over a blurred, dimmed copy of itself that fills the screen."""
    width, height = size
    with Image.open(cover) as source:
        art = source.convert("RGB")

    scale = max(width / art.width, height / art.height)
    background = art.resize(
        (round(art.width * scale), round(art.height * scale)), Image.Resampling.LANCZOS
    )
    left = (background.width - width) // 2
    top = (background.height - height) // 2
    background = background.crop((left, top, left + width, top + height))
    background = background.filter(ImageFilter.GaussianBlur(radius=60))
    background = ImageEnhance.Brightness(background).enhance(0.70)

    side = int(height * 0.82)
    center = art.resize((side, side), Image.Resampling.LANCZOS)
    background.paste(center, ((width - side) // 2, (height - side) // 2))

    Path(output_path).parent.mkdir(exist_ok=True)
    background.save(output_path, "JPEG", quality=95)
