"""Music sources.

A source is a class that takes the settings and has a get_track() method, which
returns a Track, or None when nothing is playing. To add one, write the class in
this folder and add it to SOURCES.
"""

from .errors import SourceNotConfigured
from .lastfm import LastfmSource
from .microphone import MicrophoneSource
from .spotify import SpotifySource

SOURCES = {
    "spotify": SpotifySource,
    "lastfm": LastfmSource,
    "microphone": MicrophoneSource,
}


def load_sources(settings):
    """Build the chosen sources in order, skipping any that aren't set up yet."""
    sources = []
    for name in settings.sources:
        if name not in SOURCES:
            raise SystemExit(f"Unknown source '{name}'. Choose from: {', '.join(SOURCES)}")
        try:
            sources.append(SOURCES[name](settings))
            print(f"[Setup] Using {name}.")
        except SourceNotConfigured as e:
            print(f"[Setup] Skipping {name}: {e}")
    if not sources:
        raise SystemExit("No music source is ready. Add \"microphone\" to sources in settings.toml.")
    return sources
