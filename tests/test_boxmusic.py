from __future__ import annotations

import io
import subprocess
import sys
import tempfile
import unittest
from contextlib import redirect_stdout
from pathlib import Path
from unittest.mock import patch

from boxmusic import play_cards, teach_cards
from cards import Song, load_cards
from players import PlayerError

SONG = Song("58ge6dfP91o9oXMzq3XkIS", "505")


class CardPile:
    """Hands over its cards one by one, then stops the program like Ctrl+C would."""

    invitation = "Hold a card to the reader."

    def __init__(self, *cards):
        self._cards = iter(cards)

    def wait_for_card(self):
        try:
            return next(self._cards)
        except StopIteration:
            raise KeyboardInterrupt from None


class RecordingPlayer:
    def __init__(self, trouble=()):
        self.played = []
        self._trouble = iter(trouble)

    def play(self, song):
        problem = next(self._trouble, None)
        if problem:
            raise PlayerError(problem)
        self.played.append(song)


def run_until_stopped(program, *args) -> str:
    screen = io.StringIO()
    with redirect_stdout(screen):
        try:
            program(*args)
        except KeyboardInterrupt:
            pass
    return screen.getvalue()


class PlayingCards(unittest.TestCase):
    def test_unknown_card_gets_a_hint_and_the_next_card_still_plays(self):
        player = RecordingPlayer()
        screen = run_until_stopped(play_cards, CardPile("99", "5"), player, {"5": SONG})
        self.assertIn("I don't know card 99", screen)
        self.assertEqual(player.played, [SONG])

    def test_a_spotify_problem_does_not_stop_the_box(self):
        player = RecordingPlayer(trouble=["Open Spotify first"])
        screen = run_until_stopped(play_cards, CardPile("5", "5"), player, {"5": SONG})
        self.assertIn("Open Spotify first", screen)
        self.assertEqual(player.played, [SONG])


class TeachingCards(unittest.TestCase):
    def test_asks_until_the_link_is_a_song_then_remembers_it(self):
        with tempfile.TemporaryDirectory() as folder:
            cards_file = Path(folder) / "cards.txt"
            with patch("builtins.input", side_effect=["not a link", SONG.link + "?si=x", " 505 "]):
                run_until_stopped(teach_cards, CardPile("123456789012"), cards_file)
            self.assertEqual(load_cards(cards_file), {"123456789012": SONG})


class OldPython(unittest.TestCase):
    def test_says_which_python_it_needs_instead_of_crashing(self):
        pretend = "import runpy, sys; sys.version_info = (3, 9, 6); runpy.run_path(sys.argv[1], run_name='__main__')"
        program = Path(__file__).parents[1] / "boxmusic.py"
        result = subprocess.run([sys.executable, "-c", pretend, str(program)], capture_output=True, text=True)
        self.assertEqual(result.returncode, 1)
        self.assertIn("needs Python 3.10 or newer, and this is Python 3.9", result.stderr)
