"""Settings come from settings.toml, secrets come from .env."""

import os
import tomllib
from dataclasses import dataclass, field
from pathlib import Path

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent.parent
SETTINGS_PATH = ROOT / "settings.toml"

load_dotenv(ROOT / ".env")


@dataclass
class Settings:
    sources: list[str] = field(default_factory=lambda: ["spotify", "microphone"])
    idle_minutes: float = 5
    spotify_users: list[str] = field(default_factory=lambda: ["me"])
    allowed_devices: list[str] = field(default_factory=list)
    lastfm_user: str = ""
    mic_device: str = "plughw:1,0"
    face_swap_provider: str = "none"
    people: list[str] = field(default_factory=list)
    vision_model: str = "gpt-4o-mini"
    image_model: str = "gpt-image-1.5"


def load_settings(path=SETTINGS_PATH):
    """Read settings.toml. Anything left out (or a missing file) uses the defaults."""
    if not Path(path).exists():
        return Settings()
    with open(path, "rb") as f:
        data = tomllib.load(f)

    face_swap = data.pop("face_swap", {})
    if "provider" in face_swap:
        face_swap["face_swap_provider"] = face_swap.pop("provider")
    try:
        return Settings(**data, **face_swap)
    except TypeError as e:
        raise SystemExit(f"settings.toml has a setting Music TV doesn't know: {e}") from e


def spotify_credentials():
    """Return (client_id, client_secret, redirect_uri). The first two may be None."""
    # CLIENT_ID and CLIENT_SECRET are the names used by older .env files.
    return (
        os.getenv("SPOTIFY_CLIENT_ID") or os.getenv("CLIENT_ID"),
        os.getenv("SPOTIFY_CLIENT_SECRET") or os.getenv("CLIENT_SECRET"),
        os.getenv("REDIRECT_URI", "http://127.0.0.1:8080"),
    )
