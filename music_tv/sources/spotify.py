import spotipy
from spotipy.oauth2 import SpotifyOAuth

from ..config import ROOT, spotify_credentials
from ..track import Track
from .errors import SourceNotConfigured

SCOPE = "user-read-currently-playing user-read-playback-state"


def user_auth(user):
    client_id, client_secret, redirect_uri = spotify_credentials()
    if not (client_id and client_secret):
        raise SourceNotConfigured("SPOTIFY_CLIENT_ID and SPOTIFY_CLIENT_SECRET aren't in .env")
    return SpotifyOAuth(
        client_id=client_id,
        client_secret=client_secret,
        redirect_uri=redirect_uri,
        scope=SCOPE,
        cache_path=str(ROOT / f".cache-{user}"),
    )


class SpotifySource:
    def __init__(self, settings):
        self.allowed_devices = settings.allowed_devices
        self.clients = {
            user: spotipy.Spotify(auth_manager=user_auth(user))
            for user in settings.spotify_users
        }

    def get_track(self):
        for user, client in self.clients.items():
            try:
                playback = client.current_playback()
            except Exception as e:
                print(f"[Spotify Error] {e}")
                continue

            if not (playback and playback.get("is_playing")):
                continue
            device = playback["device"]["name"]
            if self.allowed_devices and device not in self.allowed_devices:
                continue
            item = playback.get("item")
            if not item or "album" not in item:  # podcasts and ads have no album
                continue

            images = item["album"]["images"]
            print(f"[Spotify] {user} is listening on '{device}'.")
            return Track(
                artist=item["artists"][0]["name"],
                album=item["album"]["name"],
                title=item["name"],
                cover_url=images[0]["url"] if images else None,
            )
        return None
