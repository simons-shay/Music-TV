"""Sign a Spotify user in, so Music TV can see what they're playing."""

from music_tv.sources.errors import SourceNotConfigured
from music_tv.sources.spotify import user_auth


def main():
    name = input("Name of the person signing in (as listed in settings.toml): ").strip().lower()
    try:
        # Opens a browser, or prints a link to copy if there isn't one.
        user_auth(name).get_access_token(as_dict=False)
    except SourceNotConfigured as e:
        raise SystemExit(e) from e
    print(f"Signed in {name}.")


if __name__ == "__main__":
    main()
