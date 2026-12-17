"""Throw away a bad face swap and go back to the plain cover."""

from music_tv import artwork, display


def main():
    try:
        artist, album = artwork.TRACKING_FILE.read_text(encoding="utf-8").split("\n", 1)
    except (FileNotFoundError, ValueError):
        raise SystemExit("Nothing has been shown yet.") from None

    artwork.saved_art_path(artist, album).unlink(missing_ok=True)
    cover = artwork.cover_path(artist, album)
    if not cover.exists():
        raise SystemExit(f"Removed the saved artwork, but there is no original cover for {album}.")
    artwork.render_frame(cover, artwork.CURRENT_IMAGE)
    display.show_image()
    print(f"Showing the plain cover for {artist} - {album}.")


if __name__ == "__main__":
    main()
