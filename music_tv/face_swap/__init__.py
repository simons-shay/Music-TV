"""Face-swap providers.

A provider is a class that takes the settings and has a swap(cover_path, track)
method. It returns the new image as bytes, or None when the cover has no faces
worth swapping. To add one, write the class in this folder and choose it in
load_face_swap().
"""

import os


def load_face_swap(settings):
    """Return the chosen provider, or None when face swapping is off."""
    name = settings.face_swap_provider
    if name == "none":
        return None
    if name == "openai":
        if not os.getenv("OPENAI_API_KEY"):
            print("[Setup] Face swapping is off: OPENAI_API_KEY isn't in .env")
            return None
        from .openai_provider import OpenAIFaceSwap

        return OpenAIFaceSwap(settings)
    raise SystemExit(f"Unknown face_swap provider '{name}'. Choose from: none, openai")
