import os

import requests

from ..albums import resolve_studio_album
from ..track import Track
from .errors import SourceNotConfigured

# Last.fm sends this picture when it has no cover for a song.
PLACEHOLDER_IMAGE = "2a96cbd8b46e442fc41c2b86b821562f"


class LastfmSource:
    """Works with any player that scrobbles to Last.fm."""

    def __init__(self, settings):
        self.user = settings.lastfm_user
        self.api_key = os.getenv("LASTFM_API_KEY")
        if not self.user or not self.api_key:
            raise SourceNotConfigured("it needs lastfm_user in settings.toml and LASTFM_API_KEY in .env")
        self.last_seen = None
        self.last_result = None

    def get_track(self):
        try:
            response = requests.get(
                "https://ws.audioscrobbler.com/2.0/",
                params={
                    "method": "user.getrecenttracks",
                    "user": self.user,
                    "api_key": self.api_key,
                    "format": "json",
                    "limit": 1,
                },
                timeout=10,
            )
            data = response.json()
        except (requests.RequestException, ValueError) as e:
            # The request URL holds the API key, so print only the kind of error.
            print(f"[Last.fm Error] {type(e).__name__}")
            return None
        if "error" in data:
            print(f"[Last.fm Error] {data.get('message')}")
            return None

        tracks = data["recenttracks"]["track"]
        if isinstance(tracks, dict):
            tracks = [tracks]
        if not tracks or tracks[0].get("@attr", {}).get("nowplaying") != "true":
            return None

        now = tracks[0]
        images = [i["#text"] for i in now.get("image", []) if i["#text"]]
        cover = images[-1] if images and PLACEHOLDER_IMAGE not in images[-1] else None
        track = Track(
            artist=now["artist"]["#text"],
            album=now["album"]["#text"] or now["name"],
            title=now["name"],
            cover_url=cover,
        )
        # Look the album up once per song, not on every check.
        if track != self.last_seen:
            self.last_seen = track
            self.last_result = resolve_studio_album(track)
        return self.last_result
