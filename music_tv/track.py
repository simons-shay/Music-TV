from dataclasses import dataclass


@dataclass(frozen=True)
class Track:
    """What every music source returns."""

    artist: str
    album: str
    title: str = ""
    cover_url: str | None = None
