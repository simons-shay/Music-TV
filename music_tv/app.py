"""The main loop: find out what's playing, show its artwork, sleep when it's quiet."""

import io
import shutil
import time

from . import artwork, display
from .config import load_settings
from .face_swap import load_face_swap
from .sources import load_sources

CHECK_EVERY_SECONDS = 5


def show_track(track, face_swap):
    """Put the track's artwork on the TV. Returns False if its cover couldn't be fetched."""
    saved = artwork.saved_art_path(track.artist, track.album)
    if saved.exists():
        print(f"[Cache] Reusing artwork for '{track.artist} - {track.album}'.")
        shutil.copyfile(saved, artwork.CURRENT_IMAGE)
        display.show_image()
        return True

    cover = artwork.download_cover(track)
    if not cover:
        print(f"[Artwork] No cover found for '{track.artist} - {track.album}'.")
        return False

    # Show the plain cover right away, since a face swap can take a while.
    artwork.render_frame(cover, artwork.CURRENT_IMAGE)
    display.show_image()
    if not face_swap:
        return True

    try:
        swapped = face_swap.swap(cover, track)
    except Exception as e:
        print(f"[Face Swap Error] {e}")
        return True
    if swapped:
        artwork.render_frame(io.BytesIO(swapped), artwork.CURRENT_IMAGE)
        display.show_image()
    # Saved either way, so the AI is asked about each album only once.
    saved.parent.mkdir(exist_ok=True)
    shutil.copyfile(artwork.CURRENT_IMAGE, saved)
    return True


class MusicTV:
    def __init__(self, sources, face_swap, idle_minutes):
        self.sources = sources
        self.face_swap = face_swap
        self.idle_seconds = idle_minutes * 60
        self.current = None
        self.tv_on = True
        self.last_heard = time.monotonic()

    def find_track(self):
        for source in self.sources:
            track = source.get_track()
            if track:
                return track
        return None

    def step(self):
        track = self.find_track()
        if not track:
            if self.tv_on and time.monotonic() - self.last_heard >= self.idle_seconds:
                display.set_tv_power(False)
                self.tv_on = False
                self.current = None
            return

        self.last_heard = time.monotonic()
        if not self.tv_on:
            display.set_tv_power(True)
            self.tv_on = True

        album = (track.artist, track.album)
        if album != self.current:
            print(f"\n[Music TV] Now playing: {track.artist} - {track.album}")
            # trash_current.py reads this file to know what is on screen.
            artwork.TRACKING_FILE.write_text(f"{track.artist}\n{track.album}", encoding="utf-8")
            if show_track(track, self.face_swap):
                self.current = album


def main():
    settings = load_settings()
    app = MusicTV(load_sources(settings), load_face_swap(settings), settings.idle_minutes)
    print("Music TV is running. Press Ctrl+C to stop.")
    try:
        while True:
            try:
                app.step()
            except Exception as e:
                print(f"[Error] {e}")
            time.sleep(CHECK_EVERY_SECONDS)
    except KeyboardInterrupt:
        print("\nStopped.")
