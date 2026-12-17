# Music TV

An automated ambient artwork display for smart TVs. Music TV detects the song that's currently playing, finds the original studio album cover, and shows it full-screen on your TV, with an optional AI face-swap that puts your own photos onto the cover art.

## Example Output

Album covers with faces swapped from local reference photos:

| | |
| --- | --- |
| ![Combat Rock](docs/examples/combat-rock.jpg) | ![Queen II](docs/examples/queen-ii.jpg) |
| ![Kind of Blue](docs/examples/kind-of-blue.jpg) | ![Ballads](docs/examples/ballads.jpg) |
| ![Workin' with the Miles Davis Quintet](docs/examples/workin.jpg) | ![Duke Ellington & John Coltrane](docs/examples/ellington-coltrane.jpg) |

*Combat Rock* and *Queen II* came from an earlier version that stretched the cover across the whole screen. The current version keeps the cover square over a blurred background, like the others.

### Who was swapped in

| Album | Original artist | Swapped in |
| --- | --- | --- |
| *Combat Rock* | The Clash | Left to right: Myself, Roommate One, Roommate Two, a friend |
| *Kind of Blue* | Miles Davis | Roommate One |
| *Ballads* | John Coltrane | Myself |
| *Workin' with the Miles Davis Quintet* | Miles Davis Quintet | Myself |
| *Duke Ellington & John Coltrane* | Duke Ellington & John Coltrane | Roommate Two (left, piano), Roommate One (right, saxophone) |

## Features

- **Works with any music service:** Recognizes what's playing in the room through a microphone (Shazam), so Apple Music, vinyl and radio all work. It can also read Spotify or Last.fm directly.
- **No accounts needed to start:** A microphone is enough. Spotify, Last.fm and AI face swapping are optional.
- **Studio album resolution:** Songs recognized by the microphone or Last.fm show their original studio album instead of a "Best Of" cover.
- **Ambient display:** Fills a 16:9 screen with a blurred background and the sharp cover on top.
- **AI face swapping (optional):** Uses OpenAI image models to put people from your own photos onto album covers.
- **TV power management:** Turns the TV on when music starts and off when it stops, over HDMI-CEC.
- **Speaker-based activation:** With Spotify, can react only to the speakers you choose.

## Quick start

You need Python 3.11 or higher and a microphone.

```bash
git clone https://github.com/simons-shay/Music-TV.git
cd Music-TV
python -m venv .venv
source .venv/bin/activate        # on Windows: .venv\Scripts\activate
pip install -r requirements.txt
```

On a Raspberry Pi or other Linux machine, also install the image viewer, recorder and TV control:

```bash
sudo apt install feh alsa-utils cec-utils
```

Then play some music and run:

```bash
python art_tv_pipeline.py
```

If the microphone isn't found on Linux, run `arecord -l` and set `mic_device` as described below.

On Windows and macOS the artwork opens in your default image viewer and TV power control is off.

## Settings

Copy the two example files, then change only what you need:

```bash
cp settings.example.toml settings.toml
cp .env.example .env
```

`settings.toml` holds your preferences and `.env` holds your keys. Git ignores both.

### Spotify

1. Create an app in the [Spotify Developer Dashboard](https://developer.spotify.com/dashboard) and add `http://127.0.0.1:8080` as a redirect URI.
2. Put the app's client ID and secret in `.env`.
3. List who to check under `spotify_users` in `settings.toml`, and any speakers under `allowed_devices`.
4. Run `python auth_users.py` once for each person.

### Last.fm

Useful for any player that scrobbles to Last.fm. Get an [API key](https://www.last.fm/api/account/create), put it in `.env`, set `lastfm_user` and add `"lastfm"` to `sources`.

### AI face swapping

1. Put an [OpenAI API key](https://platform.openai.com/api-keys) in `.env`. Each new album cover uses your API credits.
2. Add portrait photos to a `real_faces/` folder, named after each person: `real_faces/Person1.jpg`. Only use photos of people who have agreed to appear.
3. In `settings.toml`, set `provider = "openai"` and list the names under `people`.

If a swap turns out badly, run `python trash_current.py` to go back to the plain cover.

## Adding a music service or AI model

- **Music source:** a class with a `get_track()` method that returns a `Track`, or `None` when nothing is playing. See `music_tv/sources/`.
- **Face-swap provider:** a class with a `swap(cover_path, track)` method that returns image bytes, or `None` to keep the plain cover. See `music_tv/face_swap/`.

Pull requests are welcome.

## Project structure

| Path | Purpose |
| --- | --- |
| `art_tv_pipeline.py` | Starts Music TV |
| `auth_users.py` | Signs in Spotify users |
| `trash_current.py` | Replaces a bad face swap with the plain cover |
| `music_tv/app.py` | Main loop |
| `music_tv/sources/` | Spotify, Last.fm and microphone |
| `music_tv/face_swap/` | AI face swapping |
| `music_tv/albums.py` | Studio album lookup |
| `music_tv/artwork.py` | Cover downloads and the TV frame |
| `music_tv/display.py` | Screen and TV power |
| `tests/` | Run with `pip install pytest` and `python -m pytest` |

## License

[MIT](LICENSE). The license covers the code, not the album artwork.
