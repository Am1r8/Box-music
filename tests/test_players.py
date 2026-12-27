from __future__ import annotations

import importlib.util
import io
import json
import os
import unittest
from contextlib import redirect_stdout
from unittest.mock import patch

from cards import Song
from players import PlayerError, PretendPlayer, SpotifyPlayer, open_player

SONG = Song("58ge6dfP91o9oXMzq3XkIS", "505")
HAS_SPOTIPY = importlib.util.find_spec("spotipy") is not None


class ChoosingAPlayer(unittest.TestCase):
    def test_pretends_without_keys(self):
        with patch.dict(os.environ, clear=True), redirect_stdout(io.StringIO()):
            self.assertIsInstance(open_player(), PretendPlayer)

    def test_names_the_missing_key(self):
        with patch.dict(os.environ, {"SPOTIPY_CLIENT_ID": "pretend"}, clear=True):
            with self.assertRaisesRegex(PlayerError, "SPOTIPY_CLIENT_SECRET"):
                open_player()


@unittest.skipUnless(HAS_SPOTIPY, "needs: pip install -r requirements.txt")
class PlayingOnSpotify(unittest.TestCase):
    """The real spotipy, with its network connection swapped for canned answers."""

    def setUp(self):
        import requests
        import spotipy

        self.session = requests.Session()
        self.player = SpotifyPlayer(spotipy.Spotify(auth="pretend", requests_session=self.session))

    def answer(self, status, error=None):
        import requests

        response = requests.Response()
        response.status_code = status
        response.url = "https://api.spotify.com/v1/me/player/play"
        response._content = json.dumps({"error": error}).encode() if error else b""
        return patch.object(self.session, "request", return_value=response)

    def test_asks_spotify_for_the_song_on_the_card(self):
        with self.answer(204) as request, redirect_stdout(io.StringIO()):
            self.player.play(SONG)
        self.assertEqual(request.call_args.args, ("PUT", "https://api.spotify.com/v1/me/player/play"))
        self.assertEqual(json.loads(request.call_args.kwargs["data"]), {"uris": [SONG.uri]})

    def test_explains_what_went_wrong(self):
        for status, reason, hint in (
            (404, "NO_ACTIVE_DEVICE", "Open Spotify"),
            (403, "PREMIUM_REQUIRED", "Premium"),
            (429, None, "minute"),
            (500, None, "500"),
        ):
            with self.subTest(status), self.answer(status, {"message": "no", "reason": reason}):
                with self.assertLogs("spotipy"), self.assertRaisesRegex(PlayerError, hint):
                    self.player.play(SONG)

    def test_explains_a_dead_connection(self):
        import requests

        with patch.object(self.session, "request", side_effect=requests.ConnectionError):
            with self.assertRaisesRegex(PlayerError, "wifi"):
                self.player.play(SONG)
