"""Find the original studio album for a song, so compilations don't show up on the TV."""

from dataclasses import replace

import requests
import spotipy
from spotipy.oauth2 import SpotifyClientCredentials

from .config import spotify_credentials

BEST_OF_KEYWORDS = (
    "best of", "greatest", "hits", "essential", "anthology", "collection",
    "compilation", "singles", "discography", "retrospective", "the definitive",
)


def is_best_of_album(album):
    album = album.lower()
    return any(keyword in album for keyword in BEST_OF_KEYWORDS)


def _search_spotify(track):
    client_id, client_secret, _ = spotify_credentials()
    if not (client_id and client_secret):
        return
    auth = SpotifyClientCredentials(client_id=client_id, client_secret=client_secret)
    results = spotipy.Spotify(auth_manager=auth).search(
        q=f"track:{track.title} artist:{track.artist}", type="track", limit=10
    )
    for item in results["tracks"]["items"]:
        album = item["album"]
        if album["album_type"].lower() in ("album", "single") and album["images"]:
            yield album["name"], album["images"][0]["url"]


def _search_itunes(track):
    """Apple's public search. Needs no account or key."""
    response = requests.get(
        "https://itunes.apple.com/search",
        params={"term": f"{track.artist} {track.title}", "entity": "song", "limit": 10},
        timeout=10,
    )
    response.raise_for_status()
    for item in response.json()["results"]:
        same_artist = item.get("artistName", "").lower() == track.artist.lower()
        if same_artist and item.get("collectionName") and item.get("artworkUrl100"):
            large = item["artworkUrl100"].replace("100x100", "1000x1000")
            yield item["collectionName"], large


def resolve_studio_album(track):
    """Return the track with its studio album and cover, or unchanged if none is found."""
    if not track.title:
        return track
    for search in (_search_spotify, _search_itunes):
        try:
            for album, cover_url in search(track):
                if not is_best_of_album(album):
                    return replace(track, album=album, cover_url=cover_url)
        except Exception as e:
            print(f"[Album Lookup Error] {e}")
    return track
