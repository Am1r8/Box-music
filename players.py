"""Two ways to play a song: Spotify, or a line on the screen when there are no Spotify keys."""
from __future__ import annotations

import logging
import os
from pathlib import Path
from typing import Protocol

from cards import Song

LOGIN_FILE = Path.home() / ".config" / "box-music" / "spotify-login.json"
REQUIREMENTS_FILE = Path(__file__).with_name("requirements.txt")
REDIRECT_URI = "http://127.0.0.1:8888/callback"


class PlayerError(Exception):
    pass


class Player(Protocol):
    def play(self, song: Song) -> None: ...


class PretendPlayer:
    def play(self, song: Song) -> None:
        print(f"Pretending to play: {song}")
        if song.name:
            print(song.link)


class SpotifyPlayer:
    def __init__(self, client) -> None:
        self._client = client

    def play(self, song: Song) -> None:
        import requests
        from spotipy.exceptions import SpotifyException, SpotifyOauthError

        try:
            self._client.start_playback(uris=[song.uri])
        except SpotifyException as error:
            raise PlayerError(explain_refusal(error.http_status, error.reason)) from error
        except SpotifyOauthError as error:
            raise PlayerError(_login_failed(error)) from error
        except requests.RequestException as error:
            raise PlayerError("I can't reach Spotify. Is the wifi up?") from error
        print(f"Found the song. Now playing: {song}")


def explain_refusal(status: int, reason: str | None) -> str:
    if status == 404:
        return (
            "Spotify isn't active on any device, so there's nowhere to play this.\n"
            "Open Spotify on your phone or laptop, play anything for a second, then try the card again."
        )
    if status == 403:
        return (
            "Spotify said no. It only allows this with Premium, both for whoever is logged in\n"
            "and for whoever made the app. A friend's account also has to be added under\n"
            "User Management in the Spotify dashboard."
        )
    if status == 429:
        return "Spotify is busy or wants a break. Give it a minute, then try the card again."
    return f"Spotify answered with error {status} ({reason or 'no reason given'})."


def open_player() -> Player:
    keys = ("SPOTIPY_CLIENT_ID", "SPOTIPY_CLIENT_SECRET")
    missing = [key for key in keys if not os.environ.get(key)]
    if len(missing) == len(keys):
        print("No Spotify keys set, so I'll only pretend to play.")
        return PretendPlayer()
    if missing:
        raise PlayerError(f"{missing[0]} isn't set. Spotify needs both keys.")
    return _log_in()


def _log_in() -> SpotifyPlayer:
    try:
        import requests
        import spotipy
    except ModuleNotFoundError as error:
        raise PlayerError(
            f"Spotify keys are set, but spotipy is missing. Run: pip install -r {REQUIREMENTS_FILE}"
        ) from error

    # We print our own explanation, so spotipy's raw HTTP errors would only repeat it.
    logging.getLogger("spotipy").setLevel(logging.CRITICAL)
    LOGIN_FILE.parent.mkdir(parents=True, exist_ok=True)
    login = spotipy.SpotifyOAuth(
        redirect_uri=os.environ.get("SPOTIPY_REDIRECT_URI", REDIRECT_URI),
        scope="user-modify-playback-state",
        cache_handler=spotipy.CacheFileHandler(cache_path=str(LOGIN_FILE)),
        open_browser=False,
        requests_timeout=10,
    )
    if login.cache_handler.get_cached_token() is None:
        print("\nFirst time here, so Spotify wants you to log in. Open the link below and say yes.")
        print("The page it sends you to won't load. That's fine: copy its address and paste it here.\n")
    try:
        login.get_access_token(as_dict=False)
    except spotipy.SpotifyOauthError as error:
        raise PlayerError(_login_failed(error)) from error
    except requests.RequestException as error:
        raise PlayerError("I can't reach Spotify to log in. Is the wifi up?") from error

    # status_retries=0: otherwise spotipy silently sleeps for as long as Spotify asks.
    return SpotifyPlayer(spotipy.Spotify(auth_manager=login, requests_timeout=10, retries=1, status_retries=0))


def _login_failed(error: Exception) -> str:
    return (
        f"The Spotify login didn't work: {error}\n"
        "Check both keys and the redirect address in the Spotify dashboard.\n"
        f"To log in from scratch, delete {LOGIN_FILE}"
    )
