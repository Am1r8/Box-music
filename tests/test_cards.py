from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from cards import CardFileError, Song, load_cards, save_card, song_from_link

TRACK = "58ge6dfP91o9oXMzq3XkIS"
OTHER_TRACK = "5GXeNbxOEbd7sKrbsVLVVx"


class SongLinks(unittest.TestCase):
    def test_accepts_every_way_spotify_writes_a_song_link(self):
        for link in (
            f"https://open.spotify.com/track/{TRACK}",
            f"https://open.spotify.com/track/{TRACK}?si=abc123",
            f"https://open.spotify.com/intl-fr/track/{TRACK}",
            f"  spotify:track:{TRACK}\n",
        ):
            with self.subTest(link):
                self.assertEqual(song_from_link(link), Song(TRACK))

    def test_rejects_anything_that_is_not_one_song(self):
        for link in (
            "",
            "505 by Arctic Monkeys",
            f"https://open.spotify.com/album/{TRACK}",
            f"https://open.spotify.com/track/{TRACK}extra",
            f"https://example.com/track/{TRACK}",
        ):
            with self.subTest(link):
                self.assertIsNone(song_from_link(link))


class CardFile(unittest.TestCase):
    def setUp(self):
        folder = tempfile.TemporaryDirectory()
        self.addCleanup(folder.cleanup)
        self.path = Path(folder.name) / "cards.txt"

    def test_saved_card_comes_back(self):
        song = Song(TRACK, "Café, the long version")
        save_card(self.path, "123456789012", song)
        self.assertEqual(load_cards(self.path), {"123456789012": song})

    def test_teaching_a_card_again_replaces_only_that_card(self):
        self.path.write_text(f"# my cards\n1 spotify:track:{TRACK} 505\n12 spotify:track:{TRACK} also 505\n")
        save_card(self.path, "1", Song(OTHER_TRACK, "Innerbloom"))
        self.assertEqual(load_cards(self.path), {"1": Song(OTHER_TRACK, "Innerbloom"), "12": Song(TRACK, "also 505")})
        self.assertTrue(self.path.read_text().startswith("# my cards\n"))

    def test_missing_file_means_no_cards(self):
        self.assertEqual(load_cards(self.path), {})

    def test_bad_line_is_named(self):
        self.path.write_text(f"1 spotify:track:{TRACK} fine\n2 not-a-link\n")
        with self.assertRaisesRegex(CardFileError, "line 2"):
            load_cards(self.path)

    def test_the_card_list_in_this_repo_loads(self):
        load_cards(Path(__file__).parents[1] / "cards.txt")
