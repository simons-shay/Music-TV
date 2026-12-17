import asyncio
import platform
import subprocess
import tempfile
import wave
from pathlib import Path

from shazamio import Shazam

from ..albums import resolve_studio_album
from ..track import Track

SECONDS = 5


class MicrophoneSource:
    """Recognizes whatever is playing in the room, from any service or a record player."""

    def __init__(self, settings):
        self.device = settings.mic_device

    def get_track(self):
        print("[Mic] Listening to room audio...")
        try:
            with tempfile.TemporaryDirectory() as folder:
                clip = Path(folder) / "room_audio.wav"
                self._record(clip)
                result = asyncio.run(Shazam().recognize(str(clip)))
        except Exception as e:
            print(f"[Mic Error] {e}")
            return None
        track = parse_shazam(result)
        return resolve_studio_album(track) if track else None

    def _record(self, path):
        if platform.system() == "Linux":
            subprocess.run(
                ["arecord", "-D", self.device, "-d", str(SECONDS), "-f", "cd", str(path)],
                stderr=subprocess.DEVNULL,
                check=True,
            )
            return

        import sounddevice

        rate = 44100
        with sounddevice.RawInputStream(samplerate=rate, channels=1, dtype="int16") as stream:
            audio, _ = stream.read(SECONDS * rate)
        with wave.open(str(path), "wb") as f:
            f.setnchannels(1)
            f.setsampwidth(2)
            f.setframerate(rate)
            f.writeframes(bytes(audio))


def parse_shazam(result):
    song = result.get("track")
    if not song:
        return None
    album = song["title"]
    for section in song.get("sections", []):
        if section.get("type") == "SONG":
            for item in section.get("metadata", []):
                if item.get("title") == "Album" and item.get("text"):
                    album = item["text"]
    images = song.get("images", {})
    return Track(
        artist=song["subtitle"],
        album=album,
        title=song["title"],
        cover_url=images.get("coverarthq") or images.get("coverart"),
    )
