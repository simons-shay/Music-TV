import base64
import io
from types import SimpleNamespace

import pytest
from PIL import Image

import trash_current
from music_tv import albums, app, artwork, config, display
from music_tv.face_swap import load_face_swap, openai_provider
from music_tv.sources import lastfm, load_sources, microphone, spotify
from music_tv.track import Track

KEYS = ("SPOTIFY_CLIENT_ID", "SPOTIFY_CLIENT_SECRET", "CLIENT_ID", "CLIENT_SECRET",
        "OPENAI_API_KEY", "LASTFM_API_KEY")
TRACK = Track("Miles Davis", "Kind of Blue", "So What", "http://example.test/cover.jpg")


def jpeg(color="red", size=(640, 640)):
    data = io.BytesIO()
    Image.new("RGB", size, color).save(data, "JPEG")
    return data.getvalue()


class Response:
    def __init__(self, data=None, content=b""):
        self.data, self.content = data, content

    def json(self):
        return self.data

    def raise_for_status(self):
        pass


@pytest.fixture(autouse=True)
def sandbox(tmp_path, monkeypatch):
    """Keep every test off the network, the real TV and the real folders."""
    for key in KEYS:
        monkeypatch.delenv(key, raising=False)
    monkeypatch.setattr(artwork, "CURRENT_IMAGE", tmp_path / "current.jpg")
    monkeypatch.setattr(artwork, "TRACKING_FILE", tmp_path / "last.txt")
    monkeypatch.setattr(artwork, "SAVED_ART_DIR", tmp_path / "saved")
    monkeypatch.setattr(artwork, "COVERS_DIR", tmp_path / "covers")
    monkeypatch.setattr(artwork.requests, "get", lambda *a, **k: Response(content=jpeg()))
    shown = []
    monkeypatch.setattr(display, "show_image", lambda: shown.append("image"))
    monkeypatch.setattr(display, "set_tv_power", lambda on: shown.append(on))
    return shown


def test_example_settings_match_defaults_that_need_no_keys():
    settings = config.load_settings(config.ROOT / "settings.example.toml")
    assert settings.face_swap_provider == "none"
    assert settings.people == ["Person1", "Person2"]


def test_unknown_setting_is_reported(tmp_path):
    path = tmp_path / "settings.toml"
    path.write_text("sorces = []")
    with pytest.raises(SystemExit, match="sorces"):
        config.load_settings(path)


def test_starts_without_any_keys():
    sources = load_sources(config.Settings())
    assert [type(s) for s in sources] == [microphone.MicrophoneSource]
    assert load_face_swap(config.Settings()) is None
    assert load_face_swap(config.Settings(face_swap_provider="openai")) is None


def test_old_and_new_spotify_names_both_work(monkeypatch):
    monkeypatch.setenv("CLIENT_ID", "old")
    assert config.spotify_credentials()[0] == "old"
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "new")
    assert config.spotify_credentials()[0] == "new"


def spotify_source(monkeypatch, playback, devices=()):
    monkeypatch.setenv("SPOTIFY_CLIENT_ID", "x")
    monkeypatch.setenv("SPOTIFY_CLIENT_SECRET", "x")
    source = spotify.SpotifySource(config.Settings(allowed_devices=list(devices)))
    source.clients = {"me": SimpleNamespace(current_playback=lambda: playback)}
    return source


def test_spotify_track_and_speaker_filter(monkeypatch):
    playback = {"is_playing": True, "device": {"name": "Kitchen"}, "item": {
        "name": "So What", "artists": [{"name": "Miles Davis"}],
        "album": {"name": "Kind of Blue", "images": [{"url": "u"}]}}}
    assert spotify_source(monkeypatch, playback).get_track().album == "Kind of Blue"
    assert spotify_source(monkeypatch, playback, ["Kitchen"]).get_track()
    assert spotify_source(monkeypatch, playback, ["Bedroom"]).get_track() is None
    podcast = {**playback, "item": {"name": "Episode"}}
    assert spotify_source(monkeypatch, podcast).get_track() is None


def test_lastfm_only_reports_the_live_track(monkeypatch):
    monkeypatch.setenv("LASTFM_API_KEY", "x")
    monkeypatch.setattr(lastfm, "resolve_studio_album", lambda track: track)
    source = lastfm.LastfmSource(config.Settings(lastfm_user="me"))
    song = {"artist": {"#text": "Miles Davis"}, "album": {"#text": "Kind of Blue"},
            "name": "So What", "image": [{"#text": "small"}, {"#text": "large"}]}
    feed = {"recenttracks": {"track": [song]}}
    monkeypatch.setattr(lastfm.requests, "get", lambda *a, **k: Response(feed))
    assert source.get_track() is None
    song["@attr"] = {"nowplaying": "true"}
    assert source.get_track() == Track("Miles Davis", "Kind of Blue", "So What", "large")


def test_shazam_result():
    result = {"track": {"title": "So What", "subtitle": "Miles Davis",
                        "images": {"coverart": "c"}, "sections": [
                            {"type": "SONG", "metadata": [{"title": "Album", "text": "Kind of Blue"}]}]}}
    assert microphone.parse_shazam(result) == Track("Miles Davis", "Kind of Blue", "So What", "c")
    assert microphone.parse_shazam({"matches": []}) is None


def test_compilation_becomes_studio_album(monkeypatch):
    results = {"results": [
        {"artistName": "Other", "collectionName": "Wrong", "artworkUrl100": "w"},
        {"artistName": "Miles Davis", "collectionName": "The Best of Miles", "artworkUrl100": "b"},
        {"artistName": "Miles Davis", "collectionName": "Kind of Blue",
         "artworkUrl100": "http://a/100x100bb.jpg"}]}
    monkeypatch.setattr(albums.requests, "get", lambda *a, **k: Response(results))
    found = albums.resolve_studio_album(Track("Miles Davis", "The Best of Miles", "So What"))
    assert (found.album, found.cover_url) == ("Kind of Blue", "http://a/1000x1000bb.jpg")


def test_frame_is_full_hd():
    assert app.show_track(TRACK, None)
    with Image.open(artwork.CURRENT_IMAGE) as frame:
        assert frame.size == (1920, 1080)


def test_face_swap_is_cached_and_can_be_thrown_away(sandbox):
    calls = []
    swapper = SimpleNamespace(swap=lambda cover, track: calls.append(1) or jpeg("blue"))
    app.show_track(TRACK, swapper)
    app.show_track(TRACK, swapper)
    assert len(calls) == 1
    artwork.TRACKING_FILE.write_text("Miles Davis\nKind of Blue")
    trash_current.main()
    assert not artwork.saved_art_path("Miles Davis", "Kind of Blue").exists()
    with Image.open(artwork.CURRENT_IMAGE) as frame:
        red, _, blue = frame.getpixel((960, 540))
    assert red > blue


def test_failed_face_swap_keeps_the_plain_cover():
    def fail(cover, track):
        raise RuntimeError("refused")

    assert app.show_track(TRACK, SimpleNamespace(swap=fail))
    assert artwork.CURRENT_IMAGE.exists()


def test_tv_sleeps_when_quiet_and_wakes_for_music(sandbox, monkeypatch):
    playing = [None]
    clock = [0]
    monkeypatch.setattr(app.time, "monotonic", lambda: clock[0])
    tv = app.MusicTV([SimpleNamespace(get_track=lambda: playing[0])], None, idle_minutes=5)
    clock[0] = 299
    tv.step()
    assert sandbox == []
    clock[0] = 300
    tv.step()
    tv.step()
    assert sandbox == [False]
    playing[0] = TRACK
    tv.step()
    tv.step()
    assert sandbox == [False, True, "image"]


def test_openai_request_maps_photos_to_people(tmp_path, monkeypatch):
    for name in ("Ann.jpg", "Ann2.jpg", "Bob.jpg"):
        (tmp_path / name).write_bytes(jpeg())
    cover = tmp_path / "cover.jpg"
    cover.write_bytes(jpeg())
    monkeypatch.setenv("OPENAI_API_KEY", "x")
    monkeypatch.setattr(openai_provider, "FACES_DIR", tmp_path)
    monkeypatch.setattr(openai_provider.random, "sample", lambda people, n: people[:n])
    swapper = load_face_swap(config.Settings(face_swap_provider="openai", people=["Ann", "Bob", "Cy"]))
    chats, edits = [], []

    def chat(**kwargs):
        chats.append(kwargs)
        text = "EDIT_2" if len(chats) == 1 else "the prompt"
        return SimpleNamespace(choices=[SimpleNamespace(message=SimpleNamespace(content=text))])

    def edit(**kwargs):
        edits.append(kwargs)
        return SimpleNamespace(data=[SimpleNamespace(b64_json=base64.b64encode(b"new").decode())])

    swapper.client = SimpleNamespace(
        chat=SimpleNamespace(completions=SimpleNamespace(create=chat)), images=SimpleNamespace(edit=edit))
    assert swapper.swap(cover, TRACK) == b"new"
    assert [p.name for p in edits[0]["image"]] == ["cover.jpg", "Ann.jpg", "Ann2.jpg", "Bob.jpg"]
    guide = chats[1]["messages"][0]["content"]
    assert "Ann is strictly defined ONLY by: Image 1, Image 2" in guide
    assert "Bob is strictly defined ONLY by: Image 3" in guide
